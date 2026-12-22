"""Questions for the teacher in SQLite (migration 0020)."""

from __future__ import annotations

import sqlite3

from ...domain.school.class_questions import Answer, ClassQuestion
from ..db.engine import SQLiteEngine


class SqlClassQuestionRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, q: ClassQuestion) -> None:
        self.db.execute(
            """INSERT INTO class_questions (id, class_section_id, student_id, unit_id, section_id, text, asked_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (q.id, q.class_section_id, q.student_id, q.unit_id, q.section_id, q.text, q.asked_at))

    def get(self, question_id: str) -> ClassQuestion | None:
        row = self.db.fetch_one("SELECT * FROM class_questions WHERE id = ?", (question_id,))
        return _question(row) if row else None

    def list(self, class_section_id: str) -> list[ClassQuestion]:
        rows = self.db.fetch_all(
            "SELECT * FROM class_questions WHERE class_section_id = ? ORDER BY asked_at, id", (class_section_id,))
        return [_question(r) for r in rows]

    def waiting_counts(self, class_ids: list[str]) -> dict[str, int]:
        rows = self.db.fetch_all(
            f"""SELECT class_section_id, COUNT(*) FROM class_questions
                WHERE answer_id IS NULL AND class_section_id IN ({','.join('?' * len(class_ids))})
                GROUP BY class_section_id""", tuple(class_ids))
        return {r[0]: r[1] for r in rows}

    def give_answer(self, question_id: str, answer: Answer) -> None:
        self.db.execute(
            "UPDATE class_questions SET answer_id = ?, answer = ?, whole_class = ?, answered_by = ?, answered_at = ? WHERE id = ?",
            (answer.id, answer.text, int(answer.whole_class), answer.answered_by, answer.answered_at, question_id))

    def edit_answer(self, answer: Answer) -> None:
        self.db.execute("UPDATE class_questions SET answer = ?, whole_class = ? WHERE answer_id = ?",
                        (answer.text, int(answer.whole_class), answer.id))

    def delete(self, question_id: str) -> None:
        self.db.execute("DELETE FROM class_questions WHERE id = ?", (question_id,))


def _question(r: sqlite3.Row) -> ClassQuestion:
    answer = Answer(r["answer_id"], r["answer"], bool(r["whole_class"]), r["answered_by"], r["answered_at"]) if r["answer_id"] else None
    return ClassQuestion(r["id"], r["class_section_id"], r["student_id"], r["unit_id"], r["section_id"], r["text"],
                         r["asked_at"], answer)
