"""A student's own work: to do, overdue, done, and looking back at it."""

from __future__ import annotations

from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Response

from ...application.school.my_work import ExerciseReview, HistoryPage, QuizReview
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.calendar import MONTHS_AM, MONTHS_EN
from ...domain.errors import NotFound
from ...domain.school.learning import Assignment, CatalogUnit
from ...domain.school.my_work import NOT_ANSWERED, ExerciseResult, Kind, QuizAnswer, Score, WorkItem, period
from ..dependencies import learner_outside_exam, services
from ..schemas import ec_date, unit_brief

student_router = APIRouter(prefix="/api/student/my-work", tags=["my-work"])
NO_STORE = {"Cache-Control": "no-store"}


# ------------------------------------------------------------------ shapes

def link_of(i: WorkItem) -> str | None:
    """Where the student page opens the item; None when it cannot be opened now."""
    if i.set_by_teacher:
        return f"#work/{i.id}" if i.open else None
    if i.kind in (Kind.CONTEST, Kind.MOCK):
        return f"#contest/{i.id}" if i.open else None
    if i.kind == Kind.READING:
        return f"#unit/{quote(i.unit.id, safe='')}/lessons/{quote(i.id, safe='')}" if i.open and i.unit else None
    return f"#review/{i.kind}/{quote(i.id, safe='')}"


def score_out(s: Score | None) -> dict | None:
    return {"right": s.right, "total": s.total} if s else None


def item_out(i: WorkItem) -> dict:
    return {"kind": str(i.kind), "id": i.id, "title": i.title, "note": i.note, "due": ec_date(i.due) if i.due else None,
            "link": link_of(i), "status": str(i.status), "score": score_out(i.score), "at": i.at,
            "from_teacher": i.from_teacher, "unit": unit_brief(i.unit), "class_id": i.class_id, "tried": score_out(i.tried)}


def period_out(day: date, today: date) -> dict:
    key = period(day, today)
    if key in ("today", "week"):
        return {"key": key}
    year, month = map(int, key.split("-"))
    return {"key": key, "label_en": f"{MONTHS_EN[month - 1]} {year}", "label_am": f"{MONTHS_AM[month - 1]} {year}"}


def done_out(i: WorkItem, today: date | None = None) -> dict:
    day = date.fromtimestamp(i.at or 0.0)
    out = {**item_out(i), "day": ec_date(day)}
    return {**out, "period": period_out(day, today)} if today else out


def page_out(p: HistoryPage, skip: int = 0) -> dict:
    return {"done": [done_out(i, p.today) for i in p.items], "total": p.total, "more": skip + len(p.items) < p.total}


def again_out(work: Assignment | None, unit: CatalogUnit | None, is_open: bool, tab: str) -> str | None:
    """Where to do it again: the teacher's work while it is set, else the unit while the class sees it."""
    if work:
        return f"#work/{work.id}"
    return f"#unit/{quote(unit.id, safe='')}/{tab}" if unit and is_open else None


def quiz_answer_out(a: QuizAnswer) -> dict:
    return {"question": a.question, "options": list(a.options), "right": a.right, "correct": a.correct,
            "saved": a.chosen is not None, "chosen": None if a.chosen == NOT_ANSWERED else a.chosen,
            "explanation": a.explanation, "source": a.source}


def quiz_out(r: QuizReview) -> dict:
    return {**done_out(r.item), "questions": [quiz_answer_out(a) for a in r.answers],
            "again": again_out(r.again, r.item.unit, r.item.open, "quiz")}


def exercise_out(r: ExerciseResult) -> dict:
    e, t = r.exercise, r.shown
    return {
        "exercise": {"question": e.question, "label": e.label, "context": e.context, "type": e.type,
                     "options": list(e.options)} if e else None,
        "correct": r.correct, "tries": r.tries, "sure": t.checked_by in ("calculator", "teacher"), "checked_by": t.checked_by or None,
        "saved": t.saved, "answer": t.text, "choice": t.choice, "right_answer": t.right_text, "right": t.right_choice,
        "explanation": t.explanation,
    }


def exercises_out(r: ExerciseReview) -> dict:
    tab = f"lessons/{quote(r.section_id, safe='')}" if r.section_id else "lessons"
    return {**done_out(r.item), "exercises": [exercise_out(x) for x in r.results],
            "again": again_out(r.again, r.item.unit, r.item.open, tab)}


# ------------------------------------------------------------------- lists

@student_router.get("")
def my_work(response: Response, learner: Learner | None = Depends(learner_outside_exam),
            s: SchoolServices = Depends(services)) -> dict:
    """Everything to do and overdue, and the newest part of what was done."""
    response.headers.update(NO_STORE)
    o = s.my_work.overview(learner)
    return {"todo": [item_out(i) for i in o.todo], "overdue": [item_out(i) for i in o.overdue], **page_out(o.done),
            "counts": {"todo": len(o.todo), "overdue": len(o.overdue), "done": o.done.total}}


@student_router.get("/done")
def done(response: Response, only: str = "", skip: int = Query(default=0, ge=0),
         learner: Learner | None = Depends(learner_outside_exam), s: SchoolServices = Depends(services)) -> dict:
    """More of the history; ``only`` is one of the filters in domain/school/my_work.py."""
    response.headers.update(NO_STORE)
    return page_out(s.my_work.history(learner, only, skip), skip)


@student_router.get("/work/{assignment_id}")
def where_work_is(assignment_id: str, learner: Learner | None = Depends(learner_outside_exam),
                  s: SchoolServices = Depends(services)) -> dict:
    return {"class_id": s.my_work.class_of_work(learner, assignment_id)}


# ------------------------------------------------------------ looking back

@student_router.get("/quiz/{attempt_id}")
def quiz(attempt_id: int, response: Response, learner: Learner | None = Depends(learner_outside_exam),
         s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    return quiz_out(s.my_work.quiz(learner, attempt_id))


@student_router.get("/exercises/{day_and_place}")
def exercises(day_and_place: str, response: Response, learner: Learner | None = Depends(learner_outside_exam),
              s: SchoolServices = Depends(services)) -> dict:
    """``day_and_place`` is the id of the history entry: "2026-12-22~<section>"."""
    response.headers.update(NO_STORE)
    day, _, place = day_and_place.partition("~")
    try:
        when = date.fromisoformat(day)
    except ValueError:
        raise NotFound("Exercises not found") from None
    return exercises_out(s.my_work.exercises(learner, when, place))


@student_router.get("/daily/{problem_id}")
def daily(problem_id: str, response: Response, learner: Learner | None = Depends(learner_outside_exam),
          s: SchoolServices = Depends(services)) -> dict:
    """The problem with the options in the order this student saw them."""
    response.headers.update(NO_STORE)
    d, answer = s.my_work.daily(learner, problem_id)
    order = d.options_for(answer.student_id)
    return {"question": d.problem.question, "options": [d.problem.options[i] for i in order], "right": order.index(d.problem.answer_index),
            "chosen": order.index(answer.choice), "correct": answer.correct, "saved": True, "explanation": d.problem.explanation,
            "day": ec_date(d.day)}


@student_router.get("/question/{question_id}")
def question(question_id: str, response: Response, learner: Learner | None = Depends(learner_outside_exam),
             s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    r = s.my_work.question(learner, question_id)
    section = r.unit.section(r.question.section_id) if r.unit and r.question.section_id else None
    return {"text": r.question.text, "answer": r.question.answer.text, "whole_class": r.question.answer.whole_class,
            "unit": unit_brief(r.unit), "section": {"id": section.id, "number": section.number, "title": section.title} if section else None,
            "day": ec_date(date.fromtimestamp(r.question.answer.answered_at))}
