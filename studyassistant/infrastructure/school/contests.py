"""Class contests (SQLite)."""

from __future__ import annotations

import json
import sqlite3

from ...domain.school.contests import Contest, Entry, Problem, Submission
from ..db.engine import SQLiteEngine


class SqlContestRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, c: Contest) -> None:
        problems = [{"question_id": p.question_id, "unit_id": p.unit_id, "question": p.question, "options": list(p.options),
                     "answer_index": p.answer_index, "explanation": p.explanation} for p in c.problems]
        with self.db.transaction():
            self.db.execute(
                """INSERT INTO contests (id, title, created_by, starts_at, duration_minutes, exam_mode, problems_json, created_at, kind)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (c.id, c.title, c.created_by, c.starts_at, c.duration_minutes, int(c.exam_mode),
                 json.dumps(problems, ensure_ascii=False), c.created_at, c.kind))
            for class_id in c.class_ids:
                self.db.execute("INSERT INTO contest_classes (contest_id, class_section_id) VALUES (?, ?)", (c.id, class_id))

    def get(self, contest_id: str) -> Contest | None:
        row = self.db.fetch_one("SELECT * FROM contests WHERE id = ?", (contest_id,))
        return self._contest(row) if row else None

    def list(self, class_ids: set[str] | None = None) -> list[Contest]:
        if class_ids is None:
            rows = self.db.fetch_all("SELECT * FROM contests ORDER BY starts_at DESC")
        elif not class_ids:
            return []
        else:
            marks = ",".join("?" * len(class_ids))
            rows = self.db.fetch_all(
                f"""SELECT * FROM contests WHERE id IN (
                        SELECT contest_id FROM contest_classes WHERE class_section_id IN ({marks}))
                    ORDER BY starts_at DESC""", tuple(class_ids))
        return [self._contest(r) for r in rows]

    def end_early(self, contest_id: str, at: float) -> None:
        self.db.execute("UPDATE contests SET ended_early_at = ? WHERE id = ?", (at, contest_id))

    def delete(self, contest_id: str) -> None:
        self.db.execute("DELETE FROM contests WHERE id = ?", (contest_id,))

    def enter(self, contest_id: str, student_id: str, class_section_id: str, at: float) -> None:
        self.db.execute(
            "INSERT OR IGNORE INTO contest_entries (contest_id, student_id, class_section_id, entered_at) VALUES (?, ?, ?, ?)",
            (contest_id, student_id, class_section_id, at))

    def entries(self, contest_id: str) -> list[Entry]:
        rows = self.db.fetch_all("SELECT * FROM contest_entries WHERE contest_id = ? ORDER BY entered_at", (contest_id,))
        return [_entry(r) for r in rows]

    def entered_by(self, student_id: str) -> dict[str, Entry]:
        rows = self.db.fetch_all("SELECT * FROM contest_entries WHERE student_id = ?", (student_id,))
        return {r["contest_id"]: _entry(r) for r in rows}

    def set_finished(self, contest_id: str, student_id: str, at: float | None) -> None:
        self.db.execute("UPDATE contest_entries SET finished_at = ? WHERE contest_id = ? AND student_id = ?",
                        (at, contest_id, student_id))

    def answer(self, contest_id: str, s: Submission) -> None:
        """The newest choice counts. The same choice again changes nothing, so its time stays."""
        self.db.execute(
            """INSERT INTO contest_answers (contest_id, student_id, problem_no, practice, choice, correct, answered_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (contest_id, student_id, problem_no, practice) DO UPDATE
               SET choice = excluded.choice, correct = excluded.correct, answered_at = excluded.answered_at
               WHERE choice != excluded.choice""",
            (contest_id, s.student_id, s.problem_no, int(s.practice), s.choice, int(s.correct), s.at))

    def submissions(self, contest_id: str, student_id: str | None = None) -> list[Submission]:
        sql = "SELECT * FROM contest_answers WHERE contest_id = ?"
        args: tuple = (contest_id,)
        if student_id is not None:
            sql, args = sql + " AND student_id = ?", (contest_id, student_id)
        rows = self.db.fetch_all(sql + " ORDER BY answered_at", args)
        return [Submission(r["student_id"], r["problem_no"], r["choice"], bool(r["correct"]), r["answered_at"],
                           bool(r["practice"])) for r in rows]

    def _contest(self, row: sqlite3.Row) -> Contest:
        classes = [r[0] for r in self.db.fetch_all(
            "SELECT class_section_id FROM contest_classes WHERE contest_id = ?", (row["id"],))]
        problems = tuple(Problem(p["question_id"], p["unit_id"], p["question"], tuple(p["options"]), p["answer_index"],
                                 p.get("explanation", "")) for p in json.loads(row["problems_json"]))
        return Contest(row["id"], row["title"], row["created_by"] or "", row["starts_at"], row["duration_minutes"],
                       bool(row["exam_mode"]), problems, tuple(classes), row["created_at"], row["ended_early_at"], row["kind"])

    def official_answers(self, student_ids: list[str]) -> list[tuple[str, str, int, bool]]:
        """(contest_id, student_id, problem_no, correct) of these students' official answers, in any contest."""
        if not student_ids:
            return []
        marks = ",".join("?" * len(student_ids))
        rows = self.db.fetch_all(
            f"""SELECT contest_id, student_id, problem_no, correct FROM contest_answers
                WHERE practice = 0 AND student_id IN ({marks})""", tuple(student_ids))
        return [(r[0], r[1], r[2], bool(r[3])) for r in rows]


def _entry(row: sqlite3.Row) -> Entry:
    return Entry(row["student_id"], row["class_section_id"], row["finished_at"])
