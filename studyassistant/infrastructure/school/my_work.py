"""What one student did, for looking back at it (SQLite)."""

from __future__ import annotations

import json
import sqlite3

from ...domain.errors import ValidationFailed
from ...domain.school.class_questions import ClassQuestion
from ...domain.school.daily_problem import DailyAnswer, DailyProblem
from ...domain.school.learning import Exercise
from ...domain.school.my_work import ContestResult, ExerciseTry, QuizAnswer, QuizAttempt, Score
from ..db.engine import SQLiteEngine
from .class_questions import _question
from .daily_problem import _problem

_ATTEMPTS = """SELECT a.id, q.unit_id, a.submitted_at, a.score, a.total, a.assignment_id, a.class_section_id
               FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id WHERE a.student_id = ? AND a.total > 0"""


class SqlMyWorkRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def quiz_attempts(self, student_id: str) -> list[QuizAttempt]:
        return [_attempt(r) for r in self.db.fetch_all(_ATTEMPTS, (student_id,))]

    def quiz_attempt(self, student_id: str, attempt_id: int) -> QuizAttempt | None:
        row = self.db.fetch_one(f"{_ATTEMPTS} AND a.id = ?", (student_id, attempt_id))
        return _attempt(row) if row else None

    def quiz_answers(self, attempt_id: int) -> list[QuizAnswer]:
        row = self.db.fetch_one(
            "SELECT q.questions_json FROM quizzes q JOIN quiz_attempts a ON a.quiz_id = q.id WHERE a.id = ?", (attempt_id,))
        kept = {r["position"]: r for r in self.db.fetch_all(
            "SELECT position, correct, chosen FROM quiz_answers WHERE attempt_id = ?", (attempt_id,))}
        out = []
        for i, q in enumerate(json.loads(row["questions_json"]) if row else []):
            mine = kept.get(i)
            out.append(QuizAnswer(q["question"], tuple(q["options"]), q["answer_index"], q.get("explanation") or "",
                                  q.get("source") or {}, bool(mine["correct"]) if mine else None, mine["chosen"] if mine else None))
        return out

    def exercise_tries(self, student_id: str, low: float | None = None, high: float | None = None) -> list[ExerciseTry]:
        rows = self.db.fetch_all(
            """SELECT * FROM exercise_attempts WHERE student_id = :student
               AND (:low IS NULL OR checked_at >= :low) AND (:high IS NULL OR checked_at < :high) ORDER BY checked_at""",
            {"student": student_id, "low": low, "high": high})
        return [_try(r) for r in rows]

    def sections_read(self, student_id: str) -> list[tuple[str, str, float]]:
        rows = self.db.fetch_all("SELECT section_id, unit_id, completed_at FROM section_progress WHERE student_id = ?", (student_id,))
        return [(r[0], r[1], r[2]) for r in rows]

    def contest_entries(self, student_id: str) -> dict[str, ContestResult]:
        rows = self.db.fetch_all(
            """SELECT e.contest_id, e.entered_at, COUNT(a.problem_no) AS solved FROM contest_entries e
               LEFT JOIN contest_answers a ON a.contest_id = e.contest_id AND a.student_id = e.student_id
                                              AND a.practice = 0 AND a.correct = 1
               WHERE e.student_id = ? GROUP BY e.contest_id""", (student_id,))
        return {r["contest_id"]: ContestResult(r["contest_id"], r["entered_at"], r["solved"]) for r in rows}

    def daily_answers(self, student_id: str, problem_id: str | None = None) -> list[tuple[DailyProblem, DailyAnswer]]:
        rows = self.db.fetch_all(
            """SELECT p.*, a.student_id, a.choice, a.correct, a.answered_at FROM daily_answers a
               JOIN daily_problems p ON p.id = a.problem_id
               WHERE a.student_id = ? AND (? IS NULL OR p.id = ?)""", (student_id, problem_id, problem_id))
        return [(_problem(r), DailyAnswer(r["student_id"], r["choice"], bool(r["correct"]), r["answered_at"])) for r in rows]

    def answered_questions(self, student_id: str) -> list[ClassQuestion]:
        rows = self.db.fetch_all("SELECT * FROM class_questions WHERE student_id = ? AND answer_id IS NOT NULL", (student_id,))
        return [_question(r) for r in rows]

    def joined(self, student_id: str) -> dict[str, float]:
        rows = self.db.fetch_all(
            """SELECT class_section_id, created_at FROM enrollments WHERE student_id = ? AND status = 'active'
               UNION ALL SELECT group_id, joined_at FROM tutoring_members WHERE student_id = ?""", (student_id, student_id))
        return {r[0]: r[1] for r in rows}


def _attempt(r: sqlite3.Row) -> QuizAttempt:
    return QuizAttempt(r["id"], r["unit_id"], r["submitted_at"], Score(r["score"], r["total"]), r["assignment_id"],
                       r["class_section_id"])


def _try(r: sqlite3.Row) -> ExerciseTry:
    given = _loaded(r["given_json"])
    correct = None if r["correct"] is None else bool(r["correct"])
    base = (r["exercise_key"] or f"old-{r['id']}", r["unit_id"], r["section_id"], r["class_section_id"], r["checked_at"], correct)
    if not given:
        # exercise_json was only kept when the answer was surely wrong, so the verdict can be trusted too.
        kept = _exercise(_loaded(r["exercise_json"]))
        return ExerciseTry(*base, exercise=kept, checked_by="calculator" if kept else "")
    return ExerciseTry(*base, _exercise(given), True, given.get("answer") or "", given.get("choice"), given.get("right_text") or "",
                       given.get("right_choice"), given.get("explanation") or "", given.get("checked_by") or "")


def _loaded(text: str | None) -> dict:
    try:
        value = json.loads(text) if text else {}
    except ValueError:
        return {}                       # damaged: as if nothing had been saved
    return value if isinstance(value, dict) else {}


def _exercise(e: dict) -> Exercise | None:
    try:
        return Exercise(e["question"], e.get("label", ""), "", e.get("context", ""), e.get("type", "open"),
                        tuple(e.get("options", ())), e.get("page"))
    except (KeyError, TypeError, ValidationFailed):
        return None
