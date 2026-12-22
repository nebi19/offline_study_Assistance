"""Learning activity for reports: counts per section, class, unit and teacher (SQLite)."""

from __future__ import annotations

import json
from datetime import date

from ...application.ports import AskedQuestion, ClassTotals
from ...domain.errors import ValidationFailed
from ...domain.school.insights import Tally
from ...domain.school.learning import Exercise, Mistake
from ..db.engine import SQLiteEngine

TOUCH_EVERY = 60  # seconds: "last seen" does not need a write per request
MAX_ASKED = 5000

# Every activity row as one shape, so sections and units are counted the same way.
# Quiz attempts from before answers were stored per section count under no section.
_EVENTS = """
    SELECT unit_id, section_id, class_section_id, student_id, asked_at AS at,
           1 AS questions, 1 - answered AS unanswered, 0 AS quiz_answers, 0 AS quiz_correct, 0 AS exercises, 0 AS exercises_correct
      FROM questions
    UNION ALL
    SELECT unit_id, section_id, class_section_id, student_id, checked_at, 0, 0, 0, 0, 1, correct
      FROM exercise_attempts WHERE correct IS NOT NULL
    UNION ALL
    SELECT z.unit_id, w.section_id, a.class_section_id, a.student_id, a.submitted_at, 0, 0, 1, w.correct, 0, 0
      FROM quiz_answers w JOIN quiz_attempts a ON a.id = w.attempt_id JOIN quizzes z ON z.id = a.quiz_id
    UNION ALL
    SELECT z.unit_id, NULL, a.class_section_id, a.student_id, a.submitted_at, 0, 0, a.total, a.score, 0, 0
      FROM quiz_attempts a JOIN quizzes z ON z.id = a.quiz_id
     WHERE NOT EXISTS (SELECT 1 FROM quiz_answers w WHERE w.attempt_id = a.id)
"""
_SUMS = ", ".join(f"SUM({c}) AS {c}" for c in Tally.__dataclass_fields__)


def _tally(row) -> Tally:
    return Tally(*(row[c] or 0 for c in Tally.__dataclass_fields__))


class SqlActivityRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def section_tallies(self, class_id, low, high, student_id=None) -> dict[tuple[str, str | None], Tally]:
        rows = self.db.fetch_all(
            f"""SELECT unit_id, section_id, {_SUMS} FROM ({_EVENTS})
                WHERE class_section_id = :cls AND at >= :low AND at < :high AND (:student IS NULL OR student_id = :student)
                GROUP BY unit_id, section_id""",
            {"cls": class_id, "low": low, "high": high, "student": student_id},
        )
        return {(r["unit_id"], r["section_id"]): _tally(r) for r in rows}

    def unit_tallies(self, low, high, class_ids) -> dict[str, Tally]:
        if not class_ids:
            return {}
        marks = ", ".join("?" for _ in class_ids)
        rows = self.db.fetch_all(
            f"""SELECT unit_id, {_SUMS} FROM ({_EVENTS})
                WHERE at >= ? AND at < ? AND class_section_id IN ({marks}) GROUP BY unit_id""",
            (low, high, *class_ids),
        )
        return {r["unit_id"]: _tally(r) for r in rows}

    def section_reads(self, class_id, low, high, student_id=None) -> dict[str, int]:
        # Students now in the class, wherever they were when they read it.
        rows = self.db.fetch_all(
            """SELECT p.section_id, COUNT(DISTINCT p.student_id) AS n FROM section_progress p
               JOIN enrollments e ON e.student_id = p.student_id AND e.status = 'active' AND e.class_section_id = :cls
               WHERE p.completed_at >= :low AND p.completed_at < :high AND (:student IS NULL OR p.student_id = :student)
               GROUP BY p.section_id""",
            {"cls": class_id, "low": low, "high": high, "student": student_id},
        )
        return {r["section_id"]: r["n"] for r in rows}

    def asked(self, class_id, low, high, student_id=None) -> list[AskedQuestion]:
        rows = self.db.fetch_all(
            """SELECT unit_id, section_id, question, answered FROM questions
               WHERE class_section_id = :cls AND asked_at >= :low AND asked_at < :high
                 AND (:student IS NULL OR student_id = :student)
               ORDER BY asked_at DESC LIMIT :max""",
            {"cls": class_id, "low": low, "high": high, "student": student_id, "max": MAX_ASKED},
        )
        return [AskedQuestion(r["unit_id"], r["section_id"], r["question"], bool(r["answered"])) for r in rows]

    def last_active(self, class_id) -> dict[str, float]:
        rows = self.db.fetch_all(
            f"""SELECT v.student_id, MAX(v.at) AS at FROM (
                    SELECT student_id, last_seen_at AS at FROM lab_visits
                    UNION ALL SELECT student_id, completed_at FROM section_progress
                    UNION ALL SELECT student_id, at FROM ({_EVENTS}) WHERE student_id IS NOT NULL
                ) v JOIN enrollments e ON e.student_id = v.student_id AND e.status = 'active' AND e.class_section_id = ?
                GROUP BY v.student_id""", (class_id,)
        )
        return {r["student_id"]: r["at"] for r in rows}

    def class_totals(self, low, high) -> dict[str, ClassTotals]:
        found: dict[str, dict] = {}

        def add(sql: str) -> None:
            for r in self.db.fetch_all(sql, (low, high)):
                if r["cls"]:
                    found.setdefault(r["cls"], {}).update({k: r[k] for k in r.keys() if k != "cls" and r[k] is not None})

        add(f"""SELECT class_section_id AS cls, SUM(questions) AS questions, SUM(unanswered) AS unanswered,
                       SUM(exercises) AS exercises
                FROM ({_EVENTS}) WHERE at >= ? AND at < ? GROUP BY class_section_id""")
        add("""SELECT class_section_id AS cls, COUNT(*) AS quizzes, ROUND(AVG(100.0 * score / total), 1) AS quiz_average
               FROM quiz_attempts WHERE submitted_at >= ? AND submitted_at < ? AND total > 0 GROUP BY class_section_id""")
        add("""SELECT class_section_id AS cls, COUNT(*) AS visits
               FROM lab_visits WHERE last_seen_at >= ? AND started_at < ? GROUP BY class_section_id""")
        # A class is in use when its students sign in or read, not only when they ask or answer.
        add(f"""SELECT cls, COUNT(DISTINCT student_id) AS active_students, MAX(at) AS last_activity FROM (
                    SELECT class_section_id AS cls, student_id, at FROM ({_EVENTS})
                    UNION ALL SELECT class_section_id, student_id, last_seen_at FROM lab_visits
                    UNION ALL SELECT class_section_id, student_id, completed_at FROM section_progress
                ) WHERE at >= ? AND at < ? GROUP BY cls""")
        return {cls: ClassTotals(**values) for cls, values in found.items()}

    def assignment_counts(self, low, high) -> dict[str, int]:
        rows = self.db.fetch_all(
            "SELECT class_section_id, COUNT(*) AS n FROM assignments WHERE created_at >= ? AND created_at < ? GROUP BY 1", (low, high))
        return {r[0]: r["n"] for r in rows}

    def staff_work(self, low, high) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for kind, sql in {
            "assignments": "SELECT created_by AS who, COUNT(*) AS n FROM assignments WHERE created_at >= ? AND created_at < ? GROUP BY 1",
            "questions_written": "SELECT created_by AS who, COUNT(*) AS n FROM question_bank WHERE created_at >= ? AND created_at < ? GROUP BY 1",
            "marks_entered": "SELECT entered_by AS who, COUNT(*) AS n FROM marks WHERE source = 'manual' AND updated_at >= ? AND updated_at < ? GROUP BY 1",
        }.items():
            for r in self.db.fetch_all(sql, (low, high)):
                if r["who"]:
                    out.setdefault(r["who"], {})[kind] = r["n"]
        return out

    def last_login(self, staff_id) -> float | None:
        row = self.db.fetch_one("SELECT last_login_at FROM staff WHERE id = ?", (staff_id,))
        return row[0] if row else None

    # ---------------------------------------------------------------- visits

    def start_visit(self, student_id, class_id, at) -> None:
        self.db.execute("INSERT INTO lab_visits (student_id, class_section_id, started_at, last_seen_at) VALUES (?, ?, ?, ?)",
                        (student_id, class_id, at, at))

    def touch_visit(self, student_id, at) -> None:
        row = self.db.fetch_one("SELECT id, last_seen_at FROM lab_visits WHERE student_id = ? ORDER BY id DESC LIMIT 1", (student_id,))
        if row and row["last_seen_at"] < at - TOUCH_EVERY:
            self.db.execute("UPDATE lab_visits SET last_seen_at = ? WHERE id = ?", (at, row["id"]))

    def visits_since(self, class_id, since) -> dict[str, tuple[float, float]]:
        rows = self.db.fetch_all(
            """SELECT student_id, MIN(started_at) AS first, MAX(last_seen_at) AS last FROM lab_visits
               WHERE class_section_id = ? AND last_seen_at >= ? GROUP BY student_id""", (class_id, since))
        return {r["student_id"]: (r["first"], r["last"]) for r in rows}

    _PRACTICE = (("quiz_attempts", "submitted_at"), ("exercise_attempts", "checked_at"), ("section_progress", "completed_at"))

    def _practice(self, low, high, class_id, student_id):
        union = " UNION ALL ".join(
            f"""SELECT student_id, date({at}, 'unixepoch', 'localtime') AS day FROM {table}
                WHERE {at} >= ? AND {at} < ? AND (? IS NULL OR class_section_id = ?) AND (? IS NULL OR student_id = ?)"""
            for table, at in self._PRACTICE)
        params = (low, high, class_id, class_id, student_id, student_id) * len(self._PRACTICE)
        return union, params

    def practice_days(self, low, high, class_id=None, student_id=None) -> dict[date, int]:
        union, params = self._practice(low, high, class_id, student_id)
        rows = self.db.fetch_all(f"SELECT day, COUNT(*) AS n FROM ({union}) GROUP BY day", params)
        return {date.fromisoformat(r["day"]): r["n"] for r in rows}

    def practice_days_by_student(self, low, high, class_id) -> dict[str, dict[date, int]]:
        union, params = self._practice(low, high, class_id, None)
        out: dict[str, dict[date, int]] = {}
        for r in self.db.fetch_all(
            f"SELECT student_id, day, COUNT(*) AS n FROM ({union}) WHERE student_id IS NOT NULL GROUP BY student_id, day", params
        ):
            out.setdefault(r["student_id"], {})[date.fromisoformat(r["day"])] = r["n"]
        return out

    def visit_count(self, student_id, low, high) -> int:
        return self.db.fetch_one(
            "SELECT COUNT(*) FROM lab_visits WHERE student_id = ? AND last_seen_at >= ? AND started_at < ?", (student_id, low, high))[0]

    def mistakes(self, student_id: str, limit: int) -> list[Mistake]:
        rows = self.db.fetch_all(
            """SELECT a.exercise_key, a.unit_id, a.section_id, a.exercise_json, MAX(a.checked_at) AS at
               FROM exercise_attempts a
               WHERE a.student_id = ? AND a.correct = 0 AND a.exercise_json IS NOT NULL
                 AND NOT EXISTS (SELECT 1 FROM exercise_attempts b WHERE b.student_id = a.student_id
                                 AND b.exercise_key = a.exercise_key AND b.correct = 1 AND b.checked_at > a.checked_at)
               GROUP BY a.exercise_key ORDER BY at DESC LIMIT ?""", (student_id, limit))
        found = []
        for r in rows:
            try:
                e = json.loads(r["exercise_json"])
                exercise = Exercise(e["question"], e.get("label", ""), "", e.get("context", ""), e.get("type", "open"),
                                    tuple(e.get("options", ())), e.get("page"))
            except (ValueError, KeyError, TypeError, ValidationFailed):
                continue  # written by an older version, or damaged: leave it out
            found.append(Mistake(r["exercise_key"], r["unit_id"], r["section_id"], exercise, r["at"]))
        return found
