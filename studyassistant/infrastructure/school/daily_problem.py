"""Daily problem and class league in SQLite."""

from __future__ import annotations

import json
import sqlite3
from datetime import date

from ...domain.school.contests import Problem
from ...domain.school.daily_problem import DailyAnswer, DailyProblem, Tally
from ..db.engine import SQLiteEngine


class SqlDailyProblemRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    # -------------------------------------------------------------- problems

    def add(self, d: DailyProblem) -> None:
        p = d.problem
        problem = {"unit_id": p.unit_id, "question": p.question, "options": list(p.options),
                   "answer_index": p.answer_index, "explanation": p.explanation}
        self.db.execute(
            "INSERT INTO daily_problems (id, grade, day, question_id, problem_json, picked_at) VALUES (?, ?, ?, ?, ?, ?)",
            (d.id, d.grade, d.day.isoformat(), p.question_id, json.dumps(problem, ensure_ascii=False), d.picked_at))

    def on_day(self, grade: str, day: date) -> DailyProblem | None:
        found = self.between(grade, day, day)
        return found[0] if found else None

    def between(self, grade: str, low: date, high: date) -> list[DailyProblem]:
        rows = self.db.fetch_all(
            """SELECT * FROM daily_problems WHERE grade = ? AND day BETWEEN ? AND ? AND replaced_at IS NULL
               ORDER BY day DESC""", (grade, low.isoformat(), high.isoformat()))
        return [_problem(r) for r in rows]

    def last_used(self, grade: str) -> dict[str, float]:
        rows = self.db.fetch_all(
            "SELECT question_id, MAX(picked_at) FROM daily_problems WHERE grade = ? GROUP BY question_id", (grade,))
        return {r[0]: r[1] for r in rows}

    def withdraw(self, problem_id: str, at: float) -> bool:
        return self.db.execute(
            """UPDATE daily_problems SET replaced_at = ? WHERE id = ? AND replaced_at IS NULL
               AND NOT EXISTS (SELECT 1 FROM daily_answers WHERE problem_id = daily_problems.id)""",
            (at, problem_id)).rowcount == 1

    # --------------------------------------------------------------- answers

    def answer(self, problem_id: str, a: DailyAnswer) -> bool:
        return self.db.execute(
            "INSERT OR IGNORE INTO daily_answers (problem_id, student_id, choice, correct, answered_at) VALUES (?, ?, ?, ?, ?)",
            (problem_id, a.student_id, a.choice, int(a.correct), a.at)).rowcount == 1

    def answer_of(self, problem_id: str, student_id: str) -> DailyAnswer | None:
        r = self.db.fetch_one("SELECT * FROM daily_answers WHERE problem_id = ? AND student_id = ?", (problem_id, student_id))
        return DailyAnswer(r["student_id"], r["choice"], bool(r["correct"]), r["answered_at"]) if r else None

    def has_answers(self, problem_id: str) -> bool:
        return self.db.fetch_one("SELECT 1 FROM daily_answers WHERE problem_id = ? LIMIT 1", (problem_id,)) is not None

    def days_answered(self, student_id: str | None = None) -> set[date]:
        rows = self.db.fetch_all(
            """SELECT DISTINCT p.day FROM daily_problems p JOIN daily_answers a ON a.problem_id = p.id
               WHERE ? IS NULL OR a.student_id = ?""", (student_id, student_id))
        return {date.fromisoformat(r[0]) for r in rows}

    def tallies(self, grade: str, class_ids: list[str], low: date, high: date) -> dict[str, Tally]:
        if not class_ids:
            return {}
        marks = ",".join("?" * len(class_ids))
        rows = self.db.fetch_all(
            f"""SELECT e.class_section_id, COUNT(*), SUM(a.correct), COUNT(DISTINCT a.student_id)
                FROM daily_problems p
                JOIN daily_answers a ON a.problem_id = p.id
                JOIN enrollments e ON e.student_id = a.student_id AND e.status = 'active'
                WHERE p.grade = ? AND p.day BETWEEN ? AND ? AND e.class_section_id IN ({marks})
                GROUP BY e.class_section_id""", (grade, low.isoformat(), high.isoformat(), *class_ids))
        return {r[0]: Tally(r[1], r[2], r[3]) for r in rows}


def _problem(r: sqlite3.Row) -> DailyProblem:
    p = json.loads(r["problem_json"])
    problem = Problem(r["question_id"], p["unit_id"], p["question"], tuple(p["options"]), p["answer_index"], p["explanation"])
    return DailyProblem(r["id"], r["grade"], date.fromisoformat(r["day"]), problem, r["picked_at"])
