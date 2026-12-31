"""Learning activity: questions, quizzes, saved answers, answer keys, visibility.

Everything stays on the lab PC; students are not identified. The schema lives
in ``infrastructure/db/migrations``; this class only reads and writes rows.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from .infrastructure.db.engine import Result, SQLiteEngine


class Database:
    def __init__(self, path_or_engine: Path | str | SQLiteEngine):
        self.engine = path_or_engine if isinstance(path_or_engine, SQLiteEngine) else SQLiteEngine(path_or_engine)

    def _execute(self, sql: str, params: tuple = ()) -> Result:
        return self.engine.execute(sql, params)

    # ---------------------------------------------------------------- logging

    def log_question(
        self, unit_id: str, question: str, language: str, answered: bool,
        class_section_id: str | None = None, student_id: str | None = None, section_id: str | None = None,
    ) -> None:
        self._execute(
            """INSERT INTO questions (asked_at, unit_id, question, language, answered, class_section_id, student_id, section_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (time.time(), unit_id, question.strip(), language, int(answered), class_section_id, student_id, section_id),
        )

    def save_quiz(self, quiz_id: str, unit_id: str, language: str, questions: list[dict]) -> None:
        self._execute(
            "INSERT INTO quizzes (id, created_at, unit_id, language, questions_json) VALUES (?, ?, ?, ?, ?)",
            (quiz_id, time.time(), unit_id, language, json.dumps(questions, ensure_ascii=False)),
        )

    def get_quiz(self, quiz_id: str) -> dict | None:
        row = self._execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "unit_id": row["unit_id"],
            "language": row["language"],
            "questions": json.loads(row["questions_json"]),
        }

    def log_attempt(
        self, quiz_id: str, score: int, total: int,
        class_section_id: str | None = None, student_id: str | None = None, assignment_id: str | None = None,
        answers: list[tuple[str | None, bool]] | None = None, chosen: list[int | None] | None = None,
    ) -> None:
        """A submitted quiz; ``answers`` gives the section and result of each question, ``chosen`` the option picked."""
        with self.engine.transaction():
            attempt = self._execute(
                """INSERT INTO quiz_attempts (quiz_id, submitted_at, score, total, class_section_id, student_id, assignment_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (quiz_id, time.time(), score, total, class_section_id, student_id, assignment_id),
            ).lastrowid
            for i, (section_id, correct) in enumerate(answers or []):
                self._execute("INSERT INTO quiz_answers (attempt_id, position, section_id, correct, chosen) VALUES (?, ?, ?, ?, ?)",
                              (attempt, i, section_id, int(correct), chosen[i] if chosen else None))

    def log_exercise(
        self, unit_id: str, correct: bool | None, class_section_id: str | None = None, student_id: str | None = None,
        section_id: str | None = None, exercise_key: str | None = None, exercise_json: str | None = None,
        given_json: str | None = None, checked_by: str | None = None,
    ) -> None:
        """A textbook exercise checked by the app (``correct`` is None when it could not decide)."""
        self._execute(
            """INSERT INTO exercise_attempts (checked_at, unit_id, class_section_id, student_id, correct, section_id, exercise_key, exercise_json,
                                              given_json, checked_by)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (time.time(), unit_id, class_section_id, student_id, None if correct is None else int(correct), section_id, exercise_key,
             exercise_json, given_json, checked_by),
        )

    # ----------------------------------------------------------- saved answers

    def cached_answer(self, key: str) -> dict | None:
        """An answer the model already gave to this exact question."""
        row = self._execute("SELECT answer, sources_json FROM answer_cache WHERE key = ?", (key,)).fetchone()
        return None if row is None else {"answer": row["answer"], "sources": json.loads(row["sources_json"])}

    def cache_answer(self, key: str, answer: str, sources: list[dict]) -> None:
        self._execute(
            "INSERT OR REPLACE INTO answer_cache (key, created_at, answer, sources_json) VALUES (?, ?, ?, ?)",
            (key, time.time(), answer, json.dumps(sources, ensure_ascii=False)),
        )

    # ------------------------------------------------- teacher's answer keys

    def answer_key(self, key: str) -> dict | None:
        row = self._execute("SELECT * FROM answer_keys WHERE key = ?", (key,)).fetchone()
        return None if row is None else self._key_row(row)

    def answer_keys(self, unit_id: str) -> list[dict]:
        rows = self._execute("SELECT * FROM answer_keys WHERE unit_id = ? ORDER BY updated_at", (unit_id,)).fetchall()
        return [self._key_row(r) for r in rows]

    def set_answer_key(
        self, key: str, unit_id: str, question: str, options: list[str], answer_index: int | None, answer_text: str | None,
        set_by: str | None = None,
    ) -> None:
        self._execute(
            """INSERT OR REPLACE INTO answer_keys
               (key, unit_id, question, options_json, answer_index, answer_text, updated_at, set_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (key, unit_id, question, json.dumps(options, ensure_ascii=False), answer_index, answer_text, time.time(), set_by),
        )

    def delete_answer_key(self, key: str) -> None:
        self._execute("DELETE FROM answer_keys WHERE key = ?", (key,))

    @staticmethod
    def _key_row(row: sqlite3.Row) -> dict:
        return {
            "question": row["question"],
            "options": json.loads(row["options_json"]),
            "answer_index": row["answer_index"],
            "answer": row["answer_text"],
            "set_by": row["set_by"],
            "updated_at": row["updated_at"],
        }

    # ------------------------------------------------------------- visibility

    def hidden_units(self) -> set[str]:
        return {r["unit_id"] for r in self._execute("SELECT unit_id FROM hidden_units").fetchall()}

    def set_unit_hidden(self, unit_id: str, hidden: bool) -> None:
        if hidden:
            self._execute("INSERT OR IGNORE INTO hidden_units (unit_id) VALUES (?)", (unit_id,))
        else:
            self._execute("DELETE FROM hidden_units WHERE unit_id = ?", (unit_id,))

    # ------------------------------------------------------------ teacher view

    def unit_stats(self) -> dict[str, dict]:
        """Per unit: question counts, unanswered count, quiz attempts and average %."""
        stats: dict[str, dict] = {}
        for row in self._execute(
            """SELECT unit_id, COUNT(*) AS asked, SUM(1 - answered) AS unanswered
               FROM questions GROUP BY unit_id"""
        ).fetchall():
            stats.setdefault(row["unit_id"], {}).update(
                questions=row["asked"], unanswered=row["unanswered"] or 0
            )
        for row in self._execute(
            """SELECT q.unit_id, COUNT(a.id) AS attempts,
                      AVG(100.0 * a.score / a.total) AS avg_pct
               FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id
               WHERE a.total > 0 GROUP BY q.unit_id"""
        ).fetchall():
            stats.setdefault(row["unit_id"], {}).update(
                quiz_attempts=row["attempts"], quiz_average=round(row["avg_pct"], 1)
            )
        for value in stats.values():
            value.setdefault("questions", 0)
            value.setdefault("unanswered", 0)
            value.setdefault("quiz_attempts", 0)
            value.setdefault("quiz_average", None)
        return stats

    def top_questions(self, unit_id: str, limit: int = 5) -> list[dict]:
        """Most-asked questions in a unit (case and spacing ignored)."""
        rows = self._execute(
            """SELECT LOWER(TRIM(question)) AS q, COUNT(*) AS n,
                      MIN(answered) AS ever_unanswered_is_zero
               FROM questions WHERE unit_id = ?
               GROUP BY q ORDER BY n DESC, MAX(asked_at) DESC LIMIT ?""",
            (unit_id, limit),
        ).fetchall()
        return [
            {"question": r["q"], "count": r["n"], "answered": bool(r["ever_unanswered_is_zero"])}
            for r in rows
        ]
