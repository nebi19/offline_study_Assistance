"""Daily problem and class league."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.school.daily_problem import DailyBoard, GradeBoard, Leagues, StudentDaily
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.daily_problem import RIGHT_POINTS, TRY_POINTS, LeagueRow, points
from ...domain.school.entities import Staff
from ...domain.school.learning import CatalogUnit
from ..dependencies import current_staff, learner_outside_exam, services
from ..schemas import ec_date

router = APIRouter(prefix="/api/school/league", tags=["league"])
student_router = APIRouter(prefix="/api/student/league", tags=["league"])


class SwitchIn(BaseModel):
    on: bool


class ReplaceIn(BaseModel):
    problem_id: str = Field(max_length=64)


class AnswerIn(BaseModel):
    problem_id: str = Field(max_length=64)     # the problem that was on the student's screen
    choice: int = Field(ge=0, le=9)            # the option's place as shown


def unit_out(u: CatalogUnit | None) -> dict | None:
    return {"id": u.id, "number": u.number, "title": u.title} if u else None


def row_out(r: LeagueRow) -> dict:
    e = r.entry
    return {"rank": r.rank, "class_id": e.class_id, "label": e.label, "average": e.average,
            "students": e.students, "took_part": e.tally.took_part}


def leagues_out(x: Leagues) -> dict:
    return {"week": [row_out(r) for r in x.week], "term": [row_out(r) for r in x.term]}


def grade_out(g: GradeBoard) -> dict:
    today = None
    if g.today:
        p = g.today.problem
        today = {"id": g.today.id, "unit": unit_out(g.unit), "question": p.question, "options": list(p.options),
                 "right": p.answer_index, "explanation": p.explanation, "replaceable": g.replaceable,
                 "answered": g.mine.answered, "answered_right": g.mine.right}
    return {"grade": g.grade, "available": g.available, "today": today, "students": g.students,
            "league": leagues_out(g.leagues),
            "recent": [{"day": ec_date(d.daily.day), "question": d.daily.problem.question,
                        "answer": d.daily.problem.options[d.daily.problem.answer_index],
                        "answered": d.mine.answered, "answered_right": d.mine.right} for d in g.recent]}


def board_out(b: DailyBoard) -> dict:
    return {"on": b.on, "signed_in": b.signed_in, "points": {"right": RIGHT_POINTS, "try": TRY_POINTS},
            "grades": [grade_out(g) for g in b.grades]}


def student_out(d: StudentDaily) -> dict:
    """The right answer and the explanation are sent only once the student has answered."""
    p, order = d.daily.problem, d.daily.options_for(d.student_id)
    result = None
    if d.answer:
        result = {"choice": order.index(d.answer.choice), "correct": d.answer.correct, "right": order.index(p.answer_index),
                  "explanation": p.explanation, "points": points(d.answer.correct)}
    return {"id": d.daily.id, "unit": unit_out(d.unit), "question": p.question, "options": [p.options[i] for i in order],
            "result": result, "streak": d.streak, "class_id": d.class_id, "league": leagues_out(d.leagues)}


# ----------------------------------------------------------------- staff

@router.get("")
def board(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return board_out(s.daily_problem.board(staff))


@router.put("/switch")
def switch(body: SwitchIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    s.daily_problem.set_on(staff, body.on)
    return board_out(s.daily_problem.board(staff))


@router.post("/replace")
def replace_today(body: ReplaceIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    s.daily_problem.replace_today(staff, body.problem_id)
    return board_out(s.daily_problem.board(staff))


# ----------------------------------------------------------------- students

@student_router.get("")
def my_daily_problem(response: Response, learner: Learner | None = Depends(learner_outside_exam),
                     s: SchoolServices = Depends(services)) -> dict:
    """Today's problem for a signed-in student; {"problem": null} when there is none for them."""
    response.headers["Cache-Control"] = "no-store"
    mine = s.daily_problem.for_learner(learner)
    return {"problem": student_out(mine) if mine else None}


@student_router.post("/answer")
def answer(body: AnswerIn, learner: Learner | None = Depends(learner_outside_exam),
           s: SchoolServices = Depends(services)) -> dict:
    return {"problem": student_out(s.daily_problem.answer(learner, body.problem_id, body.choice))}
