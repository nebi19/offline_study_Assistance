"""The question bank: generate, review and write quiz questions ahead of time."""

from __future__ import annotations

import json
from datetime import date

from fastapi import APIRouter, Depends, Query, Request, Response

from ...application.school.question_bank import QuestionInput
from ...container import SchoolServices
from ...domain.errors import ValidationFailed
from ...domain.school.entities import Staff
from ..downloads import json_file
from ..dependencies import current_staff, services
from ..schemas import BankQuestionIn, GenerateIn, WriteAheadIn, ReviewIn, bank_question_out, bank_unit_out, job_out, unit_brief

router = APIRouter(prefix="/api/school/question-bank", tags=["question bank"])


def _input(body: BankQuestionIn) -> QuestionInput:
    return QuestionInput(body.question, body.options, body.answer_index, body.explanation, body.section_id)


@router.get("/units")
def units(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"units": [bank_unit_out(b) for b in s.question_bank.units(staff)], "write_ahead": s.question_bank.writes_ahead()}


@router.put("/write-ahead")
def set_write_ahead(body: WriteAheadIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    s.question_bank.set_write_ahead(staff, body.on)
    return {"write_ahead": body.on}


MAX_PACK_BYTES = 10 * 1024 * 1024


@router.get("/export")
def export_pack(unit_id: str | None = None, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    pack = s.question_bank.export_pack(staff, unit_id)
    name = f"question-pack-{unit_id.replace(':', '-') if unit_id else 'all'}-{date.today().isoformat()}"
    return json_file(name, pack)


@router.post("/import")
async def import_pack(request: Request, approve: bool = Query(default=False), staff: Staff = Depends(current_staff),
                      s: SchoolServices = Depends(services)) -> dict:
    """Send the pack file as the request body."""
    data = await request.body()
    if len(data) > MAX_PACK_BYTES:
        raise ValidationFailed("The file is too large (10 MB at most)")
    try:
        pack = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValidationFailed("This is not a question pack file") from None
    r = s.question_bank.import_pack(staff, pack, approve)
    return {"added": r.added, "duplicates": r.duplicates, "unknown_units": r.unknown_units, "unusable": r.unusable,
            "approved": r.approved}


@router.get("/units/{unit_id}/questions")
def questions(unit_id: str, status: str | None = None, staff: Staff = Depends(current_staff),
              s: SchoolServices = Depends(services)) -> dict:
    unit, items = s.question_bank.questions(staff, unit_id, status)
    return {"unit": {**unit_brief(unit), "sections": [{"id": x.id, "number": x.number, "title": x.title}
                                                      for x in unit.sections]},
            "questions": [bank_question_out(q) for q in items]}


@router.post("/units/{unit_id}/questions", status_code=201)
def add_question(unit_id: str, body: BankQuestionIn, staff: Staff = Depends(current_staff),
                 s: SchoolServices = Depends(services)) -> dict:
    return bank_question_out(s.question_bank.add(staff, unit_id, _input(body)))


@router.post("/units/{unit_id}/generate", status_code=202)
def generate(unit_id: str, body: GenerateIn, staff: Staff = Depends(current_staff),
             s: SchoolServices = Depends(services)) -> dict:
    return job_out(s.question_bank.generate(staff, unit_id, body.count))


@router.get("/jobs")
def jobs(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"jobs": [job_out(j) for j in s.question_bank.jobs(staff)]}


@router.put("/questions/{question_id}")
def edit_question(question_id: str, body: BankQuestionIn, staff: Staff = Depends(current_staff),
                  s: SchoolServices = Depends(services)) -> dict:
    return bank_question_out(s.question_bank.edit(staff, question_id, _input(body)))


@router.post("/questions/{question_id}/review")
def review(question_id: str, body: ReviewIn, staff: Staff = Depends(current_staff),
           s: SchoolServices = Depends(services)) -> dict:
    return bank_question_out(s.question_bank.review(staff, question_id, body.approve))
