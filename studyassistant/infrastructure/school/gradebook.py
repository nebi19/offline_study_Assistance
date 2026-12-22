"""Gradebook storage (SQLite)."""

from __future__ import annotations

from ...domain.school.gradebook import Cell, Component, MarkSource, SheetStatus
from ...domain.school.report_cards import Remark
from ..db.engine import SQLiteEngine


def _marks(ids: list[str]) -> str:
    return ", ".join("?" for _ in ids)


class SqlGradebookRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def components(self, subject_id: str, grade: str, term_id: str) -> list[Component]:
        rows = self.db.fetch_all(
            "SELECT * FROM assessment_components WHERE subject_id = ? AND grade = ? AND term_id = ? ORDER BY position",
            (subject_id, grade, term_id))
        return [Component(r["id"], r["name"], r["weight"], r["max_mark"]) for r in rows]

    def save_components(self, subject_id: str, grade: str, term_id: str, components: list[Component]) -> None:
        with self.db.transaction():
            keep = [c.id for c in components]
            self.db.execute(
                f"DELETE FROM assessment_components WHERE subject_id = ? AND grade = ? AND term_id = ? AND id NOT IN ({_marks(keep)})",
                (subject_id, grade, term_id, *keep))
            for i, c in enumerate(components):
                self.db.execute(
                    """INSERT INTO assessment_components (id, subject_id, grade, term_id, position, name, weight, max_mark)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT (id) DO UPDATE SET position = excluded.position, name = excluded.name,
                           weight = excluded.weight, max_mark = excluded.max_mark""",
                    (c.id, subject_id, grade, term_id, i, c.name, c.weight, c.max_mark))

    def highest_marks(self, component_ids: list[str]) -> dict[str, float]:
        rows = self.db.fetch_all(
            f"SELECT component_id, MAX(score) AS top FROM marks WHERE component_id IN ({_marks(component_ids)}) GROUP BY component_id",
            tuple(component_ids))
        return {r["component_id"]: r["top"] for r in rows}

    def marks(self, component_ids: list[str]) -> dict[tuple[str, str], Cell]:
        rows = self.db.fetch_all(f"SELECT * FROM marks WHERE component_id IN ({_marks(component_ids)})", tuple(component_ids))
        return {(r["component_id"], r["student_id"]): Cell(r["score"], MarkSource(r["source"])) for r in rows}

    def set_mark(self, component_id: str, student_id: str, score: float | None, source: MarkSource, by: str, at: float) -> None:
        if score is None:
            self.db.execute("DELETE FROM marks WHERE component_id = ? AND student_id = ?", (component_id, student_id))
            return
        self.db.execute(
            """INSERT INTO marks (component_id, student_id, score, source, entered_by, updated_at) VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT (component_id, student_id) DO UPDATE SET score = excluded.score, source = excluded.source,
                   entered_by = excluded.entered_by, updated_at = excluded.updated_at""",
            (component_id, student_id, score, str(source), by, at))

    def quiz_links(self, component_ids: list[str]) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for r in self.db.fetch_all(
            f"SELECT * FROM component_quizzes WHERE component_id IN ({_marks(component_ids)}) ORDER BY rowid", tuple(component_ids)
        ):
            out.setdefault(r["component_id"], []).append(r["assignment_id"])
        return out

    def set_quiz_links(self, component_id: str, *, remove: list[str], add: list[str]) -> None:
        with self.db.transaction():
            self.db.execute(f"DELETE FROM component_quizzes WHERE component_id = ? AND assignment_id IN ({_marks(remove)})",
                            (component_id, *remove))
            for a in add:
                self.db.execute("INSERT INTO component_quizzes (component_id, assignment_id) VALUES (?, ?)", (component_id, a))

    def sheet_status(self, class_id: str, subject_id: str, term_id: str) -> SheetStatus:
        row = self.db.fetch_one(
            "SELECT status FROM mark_sheets WHERE class_section_id = ? AND subject_id = ? AND term_id = ?",
            (class_id, subject_id, term_id))
        return SheetStatus(row["status"]) if row else SheetStatus.OPEN

    def set_sheet_status(self, class_id: str, subject_id: str, term_id: str, status: SheetStatus, by: str, at: float) -> None:
        self.db.execute(
            """INSERT INTO mark_sheets (class_section_id, subject_id, term_id, status, changed_by, changed_at) VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT (class_section_id, subject_id, term_id) DO UPDATE SET status = excluded.status,
                   changed_by = excluded.changed_by, changed_at = excluded.changed_at""",
            (class_id, subject_id, term_id, str(status), by, at))

    # ------------------------------------------------------- report cards

    def remarks(self, class_id: str) -> dict[tuple[str, str], Remark]:
        rows = self.db.fetch_all("SELECT * FROM report_remarks WHERE class_section_id = ?", (class_id,))
        return {(r["student_id"], r["term_id"]): Remark(r["conduct"], r["remark"]) for r in rows}

    def set_remark(self, class_id: str, student_id: str, term_id: str, remark: Remark, by: str, at: float) -> None:
        if remark.empty:
            self.db.execute("DELETE FROM report_remarks WHERE class_section_id = ? AND student_id = ? AND term_id = ?",
                            (class_id, student_id, term_id))
            return
        self.db.execute(
            """INSERT INTO report_remarks (class_section_id, student_id, term_id, conduct, remark, updated_by, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (class_section_id, student_id, term_id) DO UPDATE SET conduct = excluded.conduct,
                   remark = excluded.remark, updated_by = excluded.updated_by, updated_at = excluded.updated_at""",
            (class_id, student_id, term_id, remark.conduct, remark.remark, by, at))
