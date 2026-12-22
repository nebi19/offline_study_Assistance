"""Daily lesson plans: list, create (the AI writes a draft), edit, print, delete."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.school.academic import ec_date as parse_ec_date
from ...application.school.lesson_plans import PlanEdit, PlanInput
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ...domain.school.lesson_plans import STAGES, LessonPlan, Step
from ..dependencies import current_staff, services
from ..schemas import ec_date

router = APIRouter(prefix="/api/school/lesson-plans", tags=["lesson plans"])


class PlanIn(BaseModel):
    class_id: str
    section_id: str
    period_minutes: int = Field(default=40, ge=30, le=120)
    lesson_on: str | None = Field(default=None, description="Ethiopian date, YYYY-MM-DD")
    use_ai: bool = True


class StepIn(BaseModel):
    stage: str = Field(pattern="^(" + "|".join(STAGES) + ")$")
    minutes: int = Field(ge=0, le=120)
    teacher: str = Field(default="", max_length=2000)
    students: str = Field(default="", max_length=2000)


class PlanEditIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    period_minutes: int = Field(ge=30, le=120)
    lesson_on: str | None = None
    objectives: list[str] = Field(default_factory=list, max_length=10)
    materials: list[str] = Field(default_factory=list, max_length=10)
    steps: list[StepIn] = Field(min_length=4, max_length=4)
    assessment: list[str] = Field(default_factory=list, max_length=10)
    homework: str = Field(default="", max_length=2000)
    notes: str = Field(default="", max_length=2000)


def plan_out(p: LessonPlan, s: SchoolServices) -> dict:
    unit = s.learning.unit(p.unit_id)
    section = unit.section(p.section_id) if unit else None
    klass, author = s.lesson_plans.about(p)
    return {
        "id": p.id, "title": p.title, "state": p.state, "message": p.message, "written_by_ai": p.written_by_ai,
        "class": {"id": p.class_section_id, "label": klass.label if klass else "", "grade": klass.grade if klass else ""},
        "unit": {"id": p.unit_id, "number": unit.number if unit else None, "title": unit.title if unit else ""},
        "section": {"id": p.section_id, "number": section.number if section else "", "title": section.title if section else ""},
        "author": {"id": p.created_by, "full_name": author.full_name if author else ""},
        "period_minutes": p.period_minutes, "lesson_on": ec_date(p.lesson_on) if p.lesson_on else None,
        "objectives": list(p.objectives), "materials": list(p.materials),
        "steps": [{"stage": x.stage, "minutes": x.minutes, "teacher": x.teacher, "students": x.students} for x in p.steps],
        "assessment": list(p.assessment), "homework": p.homework, "notes": p.notes,
        "planned_minutes": p.planned_minutes, "created_at": p.created_at, "updated_at": p.updated_at,
    }


@router.get("")
def list_plans(response: Response, class_id: str | None = None, mine: bool = False,
               staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return {"plans": [plan_out(p, s) for p in s.lesson_plans.list(staff, class_id, mine)]}


@router.post("", status_code=201)
def create_plan(body: PlanIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    plan = s.lesson_plans.create(staff, body.class_id, PlanInput(
        body.section_id, body.period_minutes, parse_ec_date(body.lesson_on) if body.lesson_on else None, body.use_ai))
    return plan_out(plan, s)


@router.get("/{plan_id}")
def get_plan(plan_id: str, response: Response, staff: Staff = Depends(current_staff),
             s: SchoolServices = Depends(services)) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return plan_out(s.lesson_plans.get(staff, plan_id), s)


@router.put("/{plan_id}")
def edit_plan(plan_id: str, body: PlanEditIn, staff: Staff = Depends(current_staff),
              s: SchoolServices = Depends(services)) -> dict:
    plan = s.lesson_plans.update(staff, plan_id, PlanEdit(
        body.title, body.period_minutes, parse_ec_date(body.lesson_on) if body.lesson_on else None,
        body.objectives, body.materials, [Step(x.stage, x.minutes, x.teacher, x.students) for x in body.steps],
        body.assessment, body.homework, body.notes))
    return plan_out(plan, s)


@router.post("/{plan_id}/rewrite")
def rewrite_plan(plan_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return plan_out(s.lesson_plans.rewrite(staff, plan_id), s)


@router.delete("/{plan_id}", status_code=204)
def delete_plan(plan_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> None:
    s.lesson_plans.delete(staff, plan_id)
