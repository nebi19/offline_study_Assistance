"""Teachers' notes to students about class work (SQLite)."""

from __future__ import annotations

from ...application.ports import WorkNote
from ..db.engine import SQLiteEngine


class SqlWorkNoteRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def save(self, n: WorkNote) -> None:
        self.db.execute("INSERT OR REPLACE INTO work_notes (assignment_id, student_id, staff_id, text, written_at) VALUES (?, ?, ?, ?, ?)",
                        (n.assignment_id, n.student_id, n.staff_id, n.text, n.written_at))

    def remove(self, assignment_id: str, student_id: str) -> None:
        self.db.execute("DELETE FROM work_notes WHERE assignment_id = ? AND student_id = ?", (assignment_id, student_id))

    def for_assignment(self, assignment_id: str) -> list[WorkNote]:
        return self._list("assignment_id", assignment_id)

    def for_student(self, student_id: str) -> list[WorkNote]:
        return self._list("student_id", student_id)

    def _list(self, column: str, value: str) -> list[WorkNote]:
        rows = self.db.fetch_all(f"SELECT * FROM work_notes WHERE {column} = ? ORDER BY written_at DESC", (value,))
        return [WorkNote(r["assignment_id"], r["student_id"], r["staff_id"], r["text"], r["written_at"]) for r in rows]
