"""What one student sees about themselves, and when they last looked (migration 0024)."""

from __future__ import annotations

from datetime import date

from ...domain.school.attendance import Mark
from ...domain.school.gradebook import SheetStatus
from ...domain.school.my_progress import Visit
from ..db.engine import SQLiteEngine


class SqlMyProgressRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def last_visit(self, student_id: str, class_id: str) -> Visit | None:
        row = self.db.fetch_one(
            "SELECT news_since, opened_at FROM student_last_seen WHERE student_id = ? AND class_section_id = ?",
            (student_id, class_id))
        return Visit(row["news_since"], row["opened_at"]) if row else None

    def save_visit(self, student_id: str, class_id: str, visit: Visit) -> None:
        self.db.execute(
            """INSERT INTO student_last_seen (student_id, class_section_id, news_since, opened_at) VALUES (?, ?, ?, ?)
               ON CONFLICT (student_id, class_section_id) DO UPDATE SET news_since = excluded.news_since,
                   opened_at = excluded.opened_at""",
            (student_id, class_id, visit.news_since, visit.opened_at))

    def scores(self, student_id: str, component_ids: list[str]) -> dict[str, float]:
        marks = ",".join("?" * len(component_ids))
        rows = self.db.fetch_all(
            f"SELECT component_id, score FROM marks WHERE student_id = ? AND component_id IN ({marks})",
            (student_id, *component_ids))
        return {r["component_id"]: r["score"] for r in rows}

    def locked_sheets(self, class_id: str) -> list[tuple[str, str, float]]:
        rows = self.db.fetch_all(
            "SELECT subject_id, term_id, changed_at FROM mark_sheets WHERE class_section_id = ? AND status = ?",
            (class_id, str(SheetStatus.LOCKED)))
        return [(r["subject_id"], r["term_id"], r["changed_at"]) for r in rows]

    def attendance(self, student_id: str, low: date, high: date) -> list[tuple[date, Mark]]:
        rows = self.db.fetch_all(
            """SELECT a.day, a.status FROM attendance a JOIN class_sections c ON c.id = a.class_section_id
               WHERE a.student_id = ? AND a.day BETWEEN ? AND ? AND c.kind = 'class' ORDER BY a.day""",
            (student_id, low.isoformat(), high.isoformat()))
        return [(date.fromisoformat(r["day"]), Mark(r["status"])) for r in rows]

    def work_set_at(self, class_id: str) -> dict[str, float]:
        rows = self.db.fetch_all(
            "SELECT id, created_at FROM assignments WHERE class_section_id = ? AND archived = 0", (class_id,))
        return {r["id"]: r["created_at"] for r in rows}
