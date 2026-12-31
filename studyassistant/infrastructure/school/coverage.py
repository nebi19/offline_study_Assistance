"""Syllabus coverage in SQLite (migration 0019)."""

from __future__ import annotations

from datetime import date

from ...domain.school.coverage import Taught
from ..db.engine import SQLiteEngine


class SqlCoverageRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def taught(self, class_id: str) -> dict[str, Taught]:
        rows = self.db.fetch_all(
            "SELECT section_id, taught_on, marked_by, marked_at FROM coverage_taught WHERE class_section_id = ?", (class_id,))
        return {r["section_id"]: Taught(date.fromisoformat(r["taught_on"]), r["marked_by"], r["marked_at"]) for r in rows}

    def mark(self, class_id: str, section_ids: list[str], taught: Taught) -> None:
        self.db.executemany(
            """INSERT INTO coverage_taught (class_section_id, section_id, taught_on, marked_by, marked_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT (class_section_id, section_id) DO UPDATE SET
                   taught_on = excluded.taught_on, marked_by = excluded.marked_by, marked_at = excluded.marked_at""",
            [(class_id, s, taught.taught_on.isoformat(), taught.marked_by, taught.marked_at) for s in section_ids])

    def unmark(self, class_id: str, section_id: str) -> None:
        self.db.execute("DELETE FROM coverage_taught WHERE class_section_id = ? AND section_id = ?", (class_id, section_id))

    def finish_dates(self, class_id: str) -> dict[str, date]:
        rows = self.db.fetch_all("SELECT unit_id, finish_on FROM coverage_finish_dates WHERE class_section_id = ?", (class_id,))
        return {r["unit_id"]: date.fromisoformat(r["finish_on"]) for r in rows}

    def set_finish_date(self, class_id: str, unit_id: str, day: date | None) -> None:
        if day is None:
            self.db.execute("DELETE FROM coverage_finish_dates WHERE class_section_id = ? AND unit_id = ?", (class_id, unit_id))
            return
        self.db.execute(
            """INSERT INTO coverage_finish_dates (class_section_id, unit_id, finish_on) VALUES (?, ?, ?)
               ON CONFLICT (class_section_id, unit_id) DO UPDATE SET finish_on = excluded.finish_on""",
            (class_id, unit_id, day.isoformat()))
