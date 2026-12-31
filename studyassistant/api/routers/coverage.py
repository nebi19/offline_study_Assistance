"""Syllabus coverage: sections taught per class, the plan, and the overview of classes."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ...application.school.academic import ec_date as parse_ec
from ...application.school.coverage import UnitCoverage
from ...container import SchoolServices
from ...domain.school.coverage import Progress, Taught
from ...domain.school.entities import Staff
from ..dependencies import current_staff, services
from ..schemas import class_out, ec_date

router = APIRouter(prefix="/api/school/coverage", tags=["coverage"])


class DateIn(BaseModel):
    date: str | None = Field(default=None, max_length=10)     # Ethiopian calendar YYYY-MM-DD

    def day(self) -> date | None:
        text = (self.date or "").strip()
        return parse_ec(text) if text else None


def progress_out(p: Progress) -> dict:
    return {"status": p.status, "total": p.total, "taught": p.taught, "expected": p.expected,
            "percent": p.percent, "expected_percent": p.expected_percent, "weeks": round(abs(p.weeks))}


def taught_out(t: Taught, names: dict[str, str]) -> dict:
    return {"on": ec_date(t.taught_on), "by": names.get(t.marked_by, "")}


def unit_out(u: UnitCoverage, names: dict[str, str]) -> dict:
    return {
        "id": u.unit.id, "number": u.unit.number, "title": u.unit.title,
        "finish_on": ec_date(u.finish_on), "own_date": u.own_date is not None,
        "sections": [{"id": s.section.id, "number": s.section.number, "title": s.section.title, "due_on": ec_date(s.due_on),
                      "taught": taught_out(s.taught, names) if s.taught else None, "lesson_plan_id": s.lesson_plan_id}
                     for s in u.sections],
    }


@router.get("")
def overview(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"classes": [{"class": class_out(r.section), **progress_out(r.progress),
                         "last_marked_on": ec_date(r.last_marked_on) if r.last_marked_on else None}
                        for r in s.coverage.overview(staff)]}


@router.get("/classes/{class_id}")
def class_coverage(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    c = s.coverage.for_class(staff, class_id)
    names = s.coverage.staff_names()
    return {"class": class_out(c.section), "progress": progress_out(c.progress), "today": ec_date(c.today),
            "units": [unit_out(u, names) for u in c.units],
            "hidden_units": [{"number": u.number, "title": u.title} for u in c.hidden]}


# Every change answers with the class page, so the screen can show it at once.

@router.put("/classes/{class_id}/sections/{section_id}")
def mark_section(class_id: str, section_id: str, body: DateIn, staff: Staff = Depends(current_staff),
                 s: SchoolServices = Depends(services)) -> dict:
    s.coverage.mark_section(staff, class_id, section_id, body.day())
    return class_coverage(class_id, staff, s)


@router.delete("/classes/{class_id}/sections/{section_id}")
def unmark_section(class_id: str, section_id: str, staff: Staff = Depends(current_staff),
                   s: SchoolServices = Depends(services)) -> dict:
    s.coverage.unmark_section(staff, class_id, section_id)
    return class_coverage(class_id, staff, s)


@router.put("/classes/{class_id}/units/{unit_id}/taught")
def mark_unit(class_id: str, unit_id: str, body: DateIn, staff: Staff = Depends(current_staff),
              s: SchoolServices = Depends(services)) -> dict:
    s.coverage.mark_unit(staff, class_id, unit_id, body.day())
    return class_coverage(class_id, staff, s)


@router.put("/classes/{class_id}/units/{unit_id}/finish-date")
def set_finish_date(class_id: str, unit_id: str, body: DateIn, staff: Staff = Depends(current_staff),
                    s: SchoolServices = Depends(services)) -> dict:
    """An empty date goes back to the worked-out one."""
    s.coverage.set_finish_date(staff, class_id, unit_id, body.day())
    return class_coverage(class_id, staff, s)
