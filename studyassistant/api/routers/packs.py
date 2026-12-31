"""Sharing packs: save one, look inside one, import from one."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ...application.school.packs import PackChoice, PackPreview, PackRequest
from ...container import SchoolServices
from ...domain.errors import ValidationFailed
from ...domain.school import packs as rules
from ...domain.school.entities import Staff
from ...domain.school.lesson_plans import ITEM_LIMIT, MAX_ITEMS, TEXT_LIMIT, Step
from ...domain.school.packs import Pack, PackPlan, PackQuestion, PackUnit
from ...domain.school.roles import Permission
from ..dependencies import requires, services
from ..downloads import pack_file
from ..schemas import unit_brief

router = APIRouter(prefix="/api/school/packs", tags=["packs"])

TEACHER = Depends(requires(Permission.UNITS_MANAGE))

Id = Annotated[str, Field(min_length=1, max_length=100)]


# ------------------------------------------------------------------ the file


class _FileModel(BaseModel):
    """Part of an uploaded pack: right types only, nothing unexpected."""

    model_config = ConfigDict(strict=True, extra="forbid")


class FileUnit(_FileModel):
    id: Id
    grade: str = Field(max_length=10)
    number: int = Field(ge=0, le=1000)
    title: str = Field(max_length=300)


class FileQuestion(_FileModel):
    unit_id: Id
    section_id: Id | None
    question: str = Field(max_length=600)
    options: list[Annotated[str, Field(max_length=200)]] = Field(min_length=4, max_length=4)
    answer_index: int = Field(ge=0, le=3)
    explanation: str = Field(max_length=1000)
    page: int | None = Field(ge=1, le=5000)


class FileStep(_FileModel):
    stage: str = Field(max_length=20)
    minutes: int = Field(ge=0, le=120)
    teacher: str = Field(max_length=TEXT_LIMIT)
    students: str = Field(max_length=TEXT_LIMIT)


Items = Annotated[list[Annotated[str, Field(max_length=ITEM_LIMIT)]], Field(max_length=MAX_ITEMS)]


class FilePlan(_FileModel):
    unit_id: Id
    section_id: Id
    title: str = Field(max_length=160)
    period_minutes: int = Field(ge=30, le=120)
    objectives: Items
    materials: Items
    steps: list[FileStep] = Field(max_length=4)
    assessment: Items
    homework: str = Field(max_length=TEXT_LIMIT)
    written_by_ai: bool

    def to_domain(self) -> PackPlan:
        steps = tuple(Step(s.stage, s.minutes, s.teacher, s.students) for s in self.steps)
        return PackPlan(self.unit_id, self.section_id, self.title, self.period_minutes, tuple(self.objectives),
                        tuple(self.materials), steps, tuple(self.assessment), self.homework, self.written_by_ai)


class FileContent(_FileModel):
    name: str = Field(max_length=rules.NAME_LENGTH[1])
    note: str = Field(max_length=rules.NOTE_LIMIT)
    author: str = Field(max_length=200)
    school: str = Field(max_length=200)
    units: list[FileUnit] = Field(max_length=rules.MAX_UNITS)
    questions: list[FileQuestion] = Field(max_length=rules.MAX_QUESTIONS)
    plans: list[FilePlan] = Field(max_length=rules.MAX_PLANS)

    def to_domain(self) -> Pack:
        return Pack(
            self.name, self.note, self.author, self.school,
            tuple(PackUnit(u.id, u.grade, u.number, u.title) for u in self.units),
            tuple(PackQuestion(q.unit_id, q.section_id, q.question, tuple(q.options), q.answer_index, q.explanation, q.page)
                  for q in self.questions),
            tuple(p.to_domain() for p in self.plans))


async def _body(request: Request, _: Staff = TEACHER) -> bytes:
    """The uploaded file, refused as soon as it is too large."""
    raw = bytearray()
    async for part in request.stream():
        raw += part
        if len(raw) > rules.MAX_BYTES:
            raise ValidationFailed("The file is too large to be a sharing pack (5 MB at most)")
    return bytes(raw)


def uploaded_pack(raw: bytes = Depends(_body)) -> Pack:
    content = rules.read_content(raw)
    try:
        return FileContent.model_validate(content).to_domain()
    except ValidationError:
        raise ValidationFailed("This pack holds something this app cannot read. Ask the other teacher to make it again.") from None


# -------------------------------------------------------------------- routes


class UnitChoiceIn(BaseModel):
    unit_id: Id
    question_ids: list[Id] | None = Field(default=None, max_length=rules.MAX_QUESTIONS,
                                          description="None: every approved question")


class PackIn(BaseModel):
    name: str = Field(max_length=200)
    note: str = Field(default="", max_length=rules.NOTE_LIMIT)
    units: list[UnitChoiceIn] = Field(default_factory=list, max_length=rules.MAX_UNITS)
    plan_ids: list[Id] = Field(default_factory=list, max_length=rules.MAX_PLANS)
    show_author: bool = False
    show_school: bool = False


@router.post("")
def make(body: PackIn, staff: Staff = TEACHER, s: SchoolServices = Depends(services)) -> Response:
    """The pack as a file to save."""
    name, raw = s.packs.make(staff, PackRequest(
        body.name, body.note, {u.unit_id: u.question_ids for u in body.units}, body.plan_ids,
        body.show_author, body.show_school))
    return pack_file(name, raw)


@router.post("/preview")
def preview(pack: Pack = Depends(uploaded_pack), staff: Staff = TEACHER, s: SchoolServices = Depends(services)) -> dict:
    """Send the file as the request body. Nothing is saved."""
    return _preview_out(s.packs.preview(staff, pack))


@router.post("/import")
def import_pack(
    unit_id: list[str] = Query(default=[], max_length=rules.MAX_UNITS),
    plan: list[int] = Query(default=[], max_length=rules.MAX_PLANS, description="Plan numbers from the preview"),
    class_id: list[str] = Query(default=[], max_length=10, description="Where the plans go: one class for each grade"),
    pack: Pack = Depends(uploaded_pack),
    staff: Staff = TEACHER,
    s: SchoolServices = Depends(services),
) -> dict:
    """Send the same file again as the request body, with what to take from it."""
    r = s.packs.import_(staff, pack, PackChoice(unit_id, plan, class_id))
    return {"questions": r.questions, "plans": r.plans, "duplicates": r.duplicates, "unusable": r.unusable}


def _preview_out(p: PackPreview) -> dict:
    return {
        "name": p.pack.name, "note": p.pack.note, "author": p.pack.author, "school": p.pack.school,
        "units": [{**unit_brief(u.unit), "new": u.new, "already_here": u.already_here, "unusable": u.unusable,
                   "samples": [{"question": q.question, "options": list(q.options), "answer_index": q.answer_index,
                                "explanation": q.explanation} for q in u.samples]} for u in p.units],
        "plans": [{"number": x.number, "title": x.plan.title, "period_minutes": x.plan.period_minutes,
                   "objectives": list(x.plan.objectives), "unit": unit_brief(x.unit) if x.unit else None,
                   "usable": x.usable, "already_mine": x.already_mine} for x in p.plans],
        "unknown_units": [{"label": label, "questions": n} for label, n in p.unknown_units],
        "different_titles": [{"grade": here.grade, "here": here.label, "in_pack": there.label}
                             for here, there in p.different_titles],
    }
