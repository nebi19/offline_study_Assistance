"""The daily register (per class and day, totals per student) and the students-at-risk list."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.school.academic import ec_date as parse_ec_date
from ...application.school.attendance import Register
from ...container import SchoolServices
from ...domain.school.attendance import Summary
from ...domain.school.entities import Staff
from ...domain.school.roles import Permission
from ..dependencies import current_staff, services
from ..downloads import excel
from ..schemas import class_out, ec_date, term_out

router = APIRouter(prefix="/api/school", tags=["attendance"])


class MarkIn(BaseModel):
    student_id: str
    mark: Literal["present", "absent", "late", "excused"]
    note: str = Field(default="", max_length=200)


class RegisterIn(BaseModel):
    marks: list[MarkIn] = Field(default_factory=list, max_length=200)


def _day(s: SchoolServices, text: str) -> date:
    return s.attendance.today() if text == "today" else parse_ec_date(text)


def summary_out(s: Summary) -> dict:
    return {"days": s.days, "absent": s.absent, "late": s.late, "excused": s.excused, "missed": s.missed,
            "missed_percent": s.missed_percent, "risk": s.risk}


def register_out(r: Register) -> dict:
    return {"class": class_out(r.section), "day": ec_date(r.day), "taken": r.taken,
            "recent": [ec_date(d) for d in r.recent], "weekday": r.day.strftime("%A"),
            "previous": ec_date(r.previous) if r.previous else None, "next": ec_date(r.following) if r.following else None,
            "rows": [{"student_id": x.entry.student.id, "roster_no": x.entry.enrollment.roster_no,
                      "full_name": x.entry.student.full_name, "sex": str(x.entry.student.sex),
                      "mark": x.mark.mark if x.mark else None, "note": x.mark.note if x.mark else ""} for x in r.rows]}


@router.get("/classes/{class_id}/attendance/{day}")
def get_register(class_id: str, day: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    """``day`` is an Ethiopian date, YYYY-MM-DD, or "today"."""
    return register_out(s.attendance.register(staff, class_id, _day(s, day)))


@router.put("/classes/{class_id}/attendance/{day}")
def save_register(class_id: str, day: str, body: RegisterIn, staff: Staff = Depends(current_staff),
                  s: SchoolServices = Depends(services)) -> dict:
    marks = {m.student_id: (m.mark, m.note) for m in body.marks}
    return register_out(s.attendance.save(staff, class_id, _day(s, day), marks))


@router.get("/classes/{class_id}/attendance")
def class_totals(class_id: str, term_id: str = "", staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    a = s.attendance.totals(staff, class_id, term_id or None)
    return {"class": class_out(a.section), "from": ec_date(a.low), "to": ec_date(a.high), "days": a.days,
            "rows": [{"student_id": r.entry.student.id, "roster_no": r.entry.enrollment.roster_no,
                      "full_name": r.entry.student.full_name, **summary_out(r.summary)} for r in a.rows]}


@router.get("/classes/{class_id}/attendance.xlsx")
def export_totals(class_id: str, term_id: str = "", staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    name, sheet = s.attendance.totals_sheet(staff, class_id, term_id or None)
    return excel(name, [sheet])


@router.get("/at-risk")
def at_risk(class_id: str = "", staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    """Students who need someone to step in: one class, or (for the leadership) the whole school."""
    r = s.early_warning.students_at_risk(staff, class_id or None)
    contact = staff.can(Permission.STUDENTS_MANAGE) or staff.can(Permission.OVERVIEW_VIEW)  # guardians' phones are personal data
    return {"term": term_out(r.term) if r.term else None, "classes": len(r.classes), "students": r.students,
            "practice_checked": r.practice_checked,
            "at_risk": [{"class": class_out(a.section), "student_id": a.entry.student.id, "roster_no": a.entry.enrollment.roster_no,
                         "full_name": a.entry.student.full_name, "guardian_name": a.entry.student.guardian_name if contact else None,
                         "guardian_phone": a.entry.student.guardian_phone if contact else None,
                         "reasons": [{"sign": x.sign, "level": x.level, "text": x.text} for x in a.reasons]} for a in r.at_risk]}
