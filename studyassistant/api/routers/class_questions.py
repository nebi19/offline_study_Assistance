"""Questions for the teacher: the class inbox for staff, asking and reading for students."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.school.class_questions import Lesson
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.class_questions import (
    ANSWER_LENGTH,
    MAX_TOGETHER,
    MAX_WAITING,
    QUESTION_LENGTH,
    AnsweredTogether,
    ClassQuestion,
)
from ...domain.school.entities import Staff
from ..dependencies import current_staff, learner_outside_exam, services
from ..schemas import class_out, ec_date

router = APIRouter(prefix="/api/school/questions", tags=["questions"])
student_router = APIRouter(prefix="/api/student/questions", tags=["questions"])


class AnswerText(BaseModel):
    answer: str = Field(min_length=ANSWER_LENGTH[0], max_length=ANSWER_LENGTH[1])
    whole_class: bool = True


class AnswerIn(AnswerText):
    question_ids: list[str] = Field(min_length=1, max_length=MAX_TOGETHER)


class QuestionIn(BaseModel):
    unit_id: str = Field(max_length=80)
    section_id: str | None = Field(default=None, max_length=80)
    text: str = Field(min_length=QUESTION_LENGTH[0], max_length=QUESTION_LENGTH[1])


def day_out(at: float) -> dict:
    return ec_date(date.fromtimestamp(at))


def lesson_out(x: Lesson) -> dict:
    return {
        "unit": {"id": x.unit.id, "grade": x.unit.grade, "number": x.unit.number, "title": x.unit.title} if x.unit else None,
        "section": {"id": x.section.id, "number": x.section.number, "title": x.section.title} if x.section else None,
    }


# ----------------------------------------------------------------- staff

def asked_out(q: ClassQuestion, names: dict[str, str]) -> dict:
    return {"id": q.id, "text": q.text, "student": names.get(q.student_id or ""), "asked": day_out(q.asked_at)}


@router.get("/waiting")
def waiting(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"classes": [{**class_out(c), "waiting": n} for c, n in s.class_questions.waiting(staff)]}


@router.get("/classes/{class_id}")
def inbox(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    box = s.class_questions.inbox(staff, class_id)

    def lesson(q: ClassQuestion) -> dict:
        return lesson_out(s.class_questions.lesson(q.unit_id, q.section_id))

    return {
        "class": class_out(box.section), "answer_length": ANSWER_LENGTH[1],
        "waiting": [{**lesson(group[0]), "questions": [asked_out(q, box.names) for q in group]} for group in box.waiting],
        "answered": [{
            **lesson(a.questions[0]), "answer": a.answer.text, "whole_class": a.answer.whole_class,
            "teacher": box.teachers.get(a.answer.answered_by or ""), "answered": day_out(a.answer.answered_at),
            "questions": [asked_out(q, box.names) for q in a.questions],
        } for a in box.answered],
    }


@router.post("/answers", status_code=204)
def answer(body: AnswerIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    """One answer for one or several waiting questions of a class."""
    s.class_questions.answer(staff, body.question_ids, body.answer, body.whole_class)
    return Response(status_code=204)


@router.put("/{question_id}/answer", status_code=204)
def edit_answer(question_id: str, body: AnswerText, staff: Staff = Depends(current_staff),
                s: SchoolServices = Depends(services)) -> Response:
    s.class_questions.edit_answer(staff, question_id, body.answer, body.whole_class)
    return Response(status_code=204)


@router.delete("/{question_id}", status_code=204)
def remove(question_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> Response:
    s.class_questions.remove(staff, question_id)
    return Response(status_code=204)


# ----------------------------------------------------------------- students
# Classmates' questions go out as text only: no name, and no id that could be followed.

def readable_out(a: AnsweredTogether, s: SchoolServices, texts: list[str] | None = None) -> dict:
    q = a.questions[0]
    return {**lesson_out(s.class_questions.lesson(q.unit_id, q.section_id)), "questions": texts or a.texts,
            "answer": a.answer.text, "whole_class": a.answer.whole_class, "answered": day_out(a.answer.answered_at)}


def waiting_out(q: ClassQuestion, s: SchoolServices) -> dict:
    return {**lesson_out(s.class_questions.lesson(q.unit_id, q.section_id)), "id": q.id, "text": q.text,
            "asked": day_out(q.asked_at)}


@student_router.get("")
def my_questions(response: Response, learner: Learner | None = Depends(learner_outside_exam),
                 s: SchoolServices = Depends(services)) -> dict:
    """The home card: my waiting questions, answers to mine, and new answers for the class."""
    response.headers["Cache-Control"] = "no-store"
    mine = s.class_questions.mine(learner)
    my_id = learner.student_id if learner else None
    return {
        "waiting": [waiting_out(q, s) for q in mine.waiting],
        "answered": [readable_out(a, s, [q.text for q in a.questions if q.student_id == my_id]) for a in mine.answered],
        "from_class": [readable_out(a, s) for a in mine.from_class],
    }


@student_router.get("/about/{unit_id}")
def answered_about(unit_id: str, response: Response, section_id: str | None = None,
                   learner: Learner | None = Depends(learner_outside_exam), s: SchoolServices = Depends(services)) -> dict:
    """Answers to read before asking, and how much may be written and be waiting."""
    response.headers["Cache-Control"] = "no-store"
    return {"answered": [readable_out(a, s) for a in s.class_questions.answered_about(learner, unit_id, section_id)],
            "length": list(QUESTION_LENGTH), "max_waiting": MAX_WAITING}


@student_router.post("", status_code=201)
def ask(body: QuestionIn, learner: Learner | None = Depends(learner_outside_exam), s: SchoolServices = Depends(services)) -> dict:
    return waiting_out(s.class_questions.ask(learner, body.unit_id, body.section_id, body.text), s)


@student_router.delete("/{question_id}", status_code=204)
def take_back(question_id: str, learner: Learner | None = Depends(learner_outside_exam),
              s: SchoolServices = Depends(services)) -> Response:
    s.class_questions.take_back(learner, question_id)
    return Response(status_code=204)
