"""Gradebook: assessment plans, mark lists, results, Excel in and out."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from ...application.school.gradebook import ComponentInput, MarkInput, MarkList
from ...container import SchoolServices
from ...domain.errors import ValidationFailed
from ...domain.school.entities import Staff
from ...domain.school.gradebook import Component
from ...infrastructure.xlsx import read_xlsx
from ..dependencies import current_staff, services
from ..downloads import excel
from ..schemas import class_out, subject_out, term_out

router = APIRouter(prefix="/api/school", tags=["gradebook"])
MAX_FILE = 5_000_000


class ComponentIn(BaseModel):
    id: str | None = None
    name: str = Field(max_length=80)
    weight: float
    max_mark: float


class PlanIn(BaseModel):
    subject_id: str
    grade: str
    term_id: str
    components: list[ComponentIn] = Field(max_length=20)


class MarkIn(BaseModel):
    student_id: str
    component_id: str
    value: str = Field(default="", max_length=12)


class MarksIn(BaseModel):
    marks: list[MarkIn] = Field(max_length=2000)


class QuizzesIn(BaseModel):
    component_id: str
    assignment_ids: list[str] = Field(max_length=100)


class StatusIn(BaseModel):
    status: Literal["open", "submitted", "locked"]


def _component(c: Component) -> dict:
    return {"id": c.id, "name": c.name, "weight": c.weight, "max_mark": c.max_mark}


def _list(m: MarkList) -> dict:
    return {
        "class": class_out(m.section), "subject": subject_out(m.subject), "term": term_out(m.term),
        "components": [{**_component(c), "quizzes": m.quizzes.get(c.id, [])} for c in m.components],
        "class_quizzes": [{"id": a.id, "title": a.title} for a in m.class_quizzes],
        "status": str(m.status), "can_edit": m.can_edit, "can_lock": m.can_lock, "missing": m.missing,
        "rows": [{"student_id": r.entry.student.id, "roster_no": r.entry.enrollment.roster_no, "full_name": r.entry.student.full_name,
                  "cells": {k: {"score": c.score, "source": str(c.source)} for k, c in r.cells.items()},
                  "quizzes_done": r.quizzes_done, "total": r.total, "missing": r.missing} for r in m.rows],
    }


@router.get("/gradebook/plan")
def get_plan(subject_id: str, grade: str, term_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"components": [_component(c) for c in s.gradebook.plan(staff, subject_id, grade, term_id)]}


@router.put("/gradebook/plan")
def set_plan(body: PlanIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    inputs = [ComponentInput(c.name, c.weight, c.max_mark, c.id) for c in body.components]
    return {"components": [_component(c) for c in s.gradebook.set_plan(staff, body.subject_id, body.grade, body.term_id, inputs)]}


@router.get("/classes/{class_id}/gradebook")
def subjects(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"subjects": [{**subject_out(a.subject), "can_edit": a.can_edit} for a in s.gradebook.subjects(staff, class_id)]}


LIST = "/classes/{class_id}/marks/{subject_id}/{term_id}"


@router.get(LIST)
def mark_list(class_id: str, subject_id: str, term_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return _list(s.gradebook.mark_list(staff, class_id, subject_id, term_id))


@router.put(LIST)
def save_marks(class_id: str, subject_id: str, term_id: str, body: MarksIn, staff: Staff = Depends(current_staff),
               s: SchoolServices = Depends(services)) -> dict:
    marks = [MarkInput(m.student_id, m.component_id, m.value) for m in body.marks]
    return _list(s.gradebook.save_marks(staff, class_id, subject_id, term_id, marks))


@router.put(LIST + "/quizzes")
def set_quizzes(class_id: str, subject_id: str, term_id: str, body: QuizzesIn, staff: Staff = Depends(current_staff),
                s: SchoolServices = Depends(services)) -> dict:
    return _list(s.gradebook.set_quizzes(staff, class_id, subject_id, term_id, body.component_id, body.assignment_ids))


@router.post(LIST + "/status")
def set_status(class_id: str, subject_id: str, term_id: str, body: StatusIn, staff: Staff = Depends(current_staff),
               s: SchoolServices = Depends(services)) -> dict:
    return _list(s.gradebook.set_status(staff, class_id, subject_id, term_id, body.status))


@router.get(LIST + "/export.xlsx")
def export_marks(class_id: str, subject_id: str, term_id: str, staff: Staff = Depends(current_staff),
                 s: SchoolServices = Depends(services)) -> Response:
    name, sheet = s.gradebook.mark_list_sheet(staff, class_id, subject_id, term_id)
    return excel(f"{name} marks", [sheet])


@router.post(LIST + "/import")
async def import_marks(request: Request, class_id: str, subject_id: str, term_id: str, commit: bool = False,
                       staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    """The Excel file as the request body. Without ``commit`` nothing is saved (preview)."""
    data = await request.body()
    if len(data) > MAX_FILE:
        raise ValidationFailed("The Excel file is too large")
    r = s.gradebook.import_marks(staff, class_id, subject_id, term_id, read_xlsx(data), commit=commit)
    return {"ok": r.ok, "committed": r.committed, "changes": r.changes, "columns": r.columns,
            "rows": [{"line": x.line, "roster_no": x.roster_no, "full_name": x.full_name, "changes": x.changes, "errors": x.errors} for x in r.rows]}


@router.get("/classes/{class_id}/results/{term_id}")
def results(class_id: str, term_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    section, term, subjects_, rows = s.gradebook.results(staff, class_id, term_id)
    return {"class": class_out(section), "term": term_out(term), "subjects": [subject_out(x) for x in subjects_],
            "rows": [{"student_id": r.entry.student.id, "roster_no": r.entry.enrollment.roster_no, "full_name": r.entry.student.full_name,
                      "totals": r.totals, "average": r.average} for r in rows]}


@router.get("/classes/{class_id}/results/{term_id}/export.xlsx")
def export_results(class_id: str, term_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    name, sheet = s.gradebook.result_sheet(staff, class_id, term_id)
    return excel(name, [sheet])


# ------------------------------------------------------------- report cards


class RemarkIn(BaseModel):
    conduct: str = Field(default="", max_length=2)
    remark: str = Field(default="", max_length=400)


@router.get("/classes/{class_id}/report-cards")
def report_cards(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    r = s.report_cards.for_class(staff, class_id)
    return {
        "class": class_out(r.section), "year": {"id": r.year.id, "label": r.year.label},
        "terms": [term_out(t) for t in r.terms], "subjects": [subject_out(x) for x in r.subjects],
        "homeroom": r.homeroom.full_name if r.homeroom else None, "ranked": r.ranked,
        "cards": [{
            "student_id": c.entry.student.id, "roster_no": c.entry.enrollment.roster_no,
            "full_name": c.entry.student.full_name, "sex": str(c.entry.student.sex),
            "terms": [{"term_id": t.term.id, "totals": t.totals, "average": t.average, "rank": t.rank,
                       "conduct": t.remark.conduct, "remark": t.remark.remark,
                       "days": t.attendance.days, "absent": t.attendance.missed, "late": t.attendance.late} for t in c.terms],
            "subject_averages": c.subject_averages, "average": c.average, "rank": c.rank, "below_pass": c.below_pass,
        } for c in r.cards],
    }


@router.put("/classes/{class_id}/report-cards/{student_id}/{term_id}")
def set_remark(class_id: str, student_id: str, term_id: str, body: RemarkIn, staff: Staff = Depends(current_staff),
               s: SchoolServices = Depends(services)) -> dict:
    r = s.report_cards.set_remark(staff, class_id, student_id, term_id, body.conduct, body.remark)
    return {"conduct": r.conduct, "remark": r.remark}
