"""The daily register (SQLite)."""

from __future__ import annotations

from datetime import date

from ...domain.school.attendance import Entry, Mark, Summary
from ..db.engine import SQLiteEngine


class SqlAttendanceRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def day(self, class_id: str, day: date) -> dict[str, Entry]:
        rows = self.db.fetch_all("SELECT student_id, status, note FROM attendance WHERE class_section_id = ? AND day = ?",
                                 (class_id, day.isoformat()))
        return {r["student_id"]: Entry(Mark(r["status"]), r["note"]) for r in rows}

    def save_day(self, class_id: str, day: date, entries: dict[str, Entry], by: str, at: float) -> None:
        with self.db.transaction():
            self.db.execute("DELETE FROM attendance WHERE class_section_id = ? AND day = ?", (class_id, day.isoformat()))
            for student_id, e in entries.items():
                self.db.execute(
                    """INSERT INTO attendance (class_section_id, student_id, day, status, note, recorded_by, recorded_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""", (class_id, student_id, day.isoformat(), str(e.mark), e.note, by, at))

    def summaries(self, class_id: str, low: date, high: date) -> dict[str, Summary]:
        rows = self.db.fetch_all(
            """SELECT student_id, COUNT(*) AS days,
                      SUM(status = 'absent') AS absent, SUM(status = 'late') AS late, SUM(status = 'excused') AS excused
               FROM attendance WHERE class_section_id = ? AND day BETWEEN ? AND ? GROUP BY student_id""",
            (class_id, low.isoformat(), high.isoformat()))
        return {r["student_id"]: Summary(r["days"], r["absent"], r["late"], r["excused"]) for r in rows}

    def days_taken(self, class_id: str, low: date, high: date) -> list[date]:
        rows = self.db.fetch_all(
            "SELECT DISTINCT day FROM attendance WHERE class_section_id = ? AND day BETWEEN ? AND ? ORDER BY day",
            (class_id, low.isoformat(), high.isoformat()))
        return [date.fromisoformat(r["day"]) for r in rows]
