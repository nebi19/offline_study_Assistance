"""Lesson plans in SQLite (migration 0017)."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from datetime import date

from ...domain.school.lesson_plans import LessonPlan, Step
from ..db.engine import SQLiteEngine


class SqlLessonPlanRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def save(self, p: LessonPlan) -> None:
        self.db.execute(
            """INSERT INTO lesson_plans (id, class_section_id, unit_id, section_id, title, created_by, period_minutes, lesson_on,
                   objectives_json, materials_json, steps_json, assessment_json, homework, notes, state, message, written_by_ai,
                   created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (id) DO UPDATE SET
                   title = excluded.title, period_minutes = excluded.period_minutes, lesson_on = excluded.lesson_on,
                   objectives_json = excluded.objectives_json, materials_json = excluded.materials_json,
                   steps_json = excluded.steps_json, assessment_json = excluded.assessment_json,
                   homework = excluded.homework, notes = excluded.notes, state = excluded.state,
                   message = excluded.message, written_by_ai = excluded.written_by_ai, updated_at = excluded.updated_at""",
            (p.id, p.class_section_id, p.unit_id, p.section_id, p.title, p.created_by, p.period_minutes,
             p.lesson_on.isoformat() if p.lesson_on else None,
             _json(p.objectives), _json(p.materials), _json([asdict(s) for s in p.steps]), _json(p.assessment),
             p.homework, p.notes, str(p.state), p.message, int(p.written_by_ai), p.created_at, p.updated_at))

    def get(self, plan_id: str) -> LessonPlan | None:
        row = self.db.fetch_one("SELECT * FROM lesson_plans WHERE id = ?", (plan_id,))
        return _plan(row) if row else None

    def list(self, *, class_ids: set[str] | None = None, created_by: str | None = None) -> list[LessonPlan]:
        """Newest lesson first. ``class_ids`` None: every class."""
        sql, args = "SELECT * FROM lesson_plans WHERE 1 = 1", []
        if class_ids is not None:
            if not class_ids:
                return []
            sql += f" AND class_section_id IN ({','.join('?' * len(class_ids))})"
            args += sorted(class_ids)
        if created_by is not None:
            sql += " AND created_by = ?"
            args.append(created_by)
        rows = self.db.fetch_all(sql + " ORDER BY COALESCE(lesson_on, '') DESC, created_at DESC", tuple(args))
        return [_plan(r) for r in rows]

    def delete(self, plan_id: str) -> None:
        self.db.execute("DELETE FROM lesson_plans WHERE id = ?", (plan_id,))


def _json(value: object) -> str:
    return json.dumps(list(value), ensure_ascii=False)


def _plan(r: sqlite3.Row) -> LessonPlan:
    return LessonPlan(
        r["id"], r["class_section_id"], r["unit_id"], r["section_id"], r["title"], r["created_by"], r["period_minutes"],
        date.fromisoformat(r["lesson_on"]) if r["lesson_on"] else None,
        tuple(json.loads(r["objectives_json"])), tuple(json.loads(r["materials_json"])),
        tuple(Step(**s) for s in json.loads(r["steps_json"])), tuple(json.loads(r["assessment_json"])),
        r["homework"], r["notes"], r["state"], r["message"], bool(r["written_by_ai"]), r["created_at"], r["updated_at"])
