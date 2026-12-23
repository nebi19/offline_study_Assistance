"""Students' answers to a piece of class work, and the teacher's note on it."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.ports import WorkNote
from ...application.school.answers import MAX_NOTE, Answer
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ..dependencies import current_staff, learner_outside_exam, services
from ..schemas import class_out, ec_date, enrolled_out, work_assignment_out

router = APIRouter(prefix="/api/school/assignments", tags=["answers"])
student_router = APIRouter(prefix="/api/student/notes", tags=["answers"])


class NoteIn(BaseModel):
    text: str = Field(default="", max_length=MAX_NOTE)


def note_out(n: WorkNote | None) -> dict | None:
    return {"text": n.text, "day": ec_date(date.fromtimestamp(n.written_at))} if n else None


def answer_out(a: Answer) -> dict:
    return {"mark": str(a.mark), "given": a.given, "right": a.right, "tries": a.tries, "saved": a.saved}


@router.get("/{assignment_id}/answers")
def answers(assignment_id: str, response: Response, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    response.headers["Cache-Control"] = "no-store"
    b = s.answers.board(staff, assignment_id)
    return {"class": class_out(b.section), "assignment": work_assignment_out(b.assignment, s.learning.unit(b.assignment.unit_id)),
            "items": [i.__dict__ for i in b.items],
            "students": [{**enrolled_out(r.enrolled), "answers": {k: answer_out(a) for k, a in r.answers.items()},
                          "note": note_out(r.note)} for r in b.rows]}


@router.put("/{assignment_id}/notes/{student_id}")
def write_note(assignment_id: str, student_id: str, body: NoteIn, staff: Staff = Depends(current_staff),
               s: SchoolServices = Depends(services)) -> dict:
    return {"note": note_out(s.answers.write_note(staff, assignment_id, student_id, body.text))}


@student_router.get("")
def my_notes(response: Response, learner: Learner | None = Depends(learner_outside_exam), s: SchoolServices = Depends(services)) -> dict:
    response.headers["Cache-Control"] = "no-store"
    return {"notes": [{**note_out(n), "title": a.title, "teacher": teacher} for n, a, teacher in s.answers.notes_for(learner)]}
