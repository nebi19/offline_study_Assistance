"""Live class quiz: the teacher's board (staff) and the students' answer screens."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header

from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ..dependencies import current_learner, current_staff, services
from ..schemas import LiveAnswerIn, LiveJoinIn, LiveQuizIn, live_host_out, live_player_out

staff_router = APIRouter(prefix="/api/school/live-quizzes", tags=["live quiz"])
student_router = APIRouter(prefix="/api/live", tags=["live quiz"])


# ---------------------------------------------------------------- the board


@staff_router.post("", status_code=201)
def start(body: LiveQuizIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return live_host_out(s.live_quiz.start(staff, body.class_id, body.unit_id, body.count, body.seconds))


@staff_router.get("/{game_id}")
def board(game_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return live_host_out(s.live_quiz.host(staff, game_id))


@staff_router.post("/{game_id}/next")
def advance(game_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return live_host_out(s.live_quiz.advance(staff, game_id))


@staff_router.post("/{game_id}/end")
def end(game_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return live_host_out(s.live_quiz.end(staff, game_id))


# ------------------------------------------------------------- the students
# Polled about once a second by every student, so these read no database:
# only joining looks up who the learner is.


def player_token(x_player_token: str = Header(default="")) -> str:
    return x_player_token.strip()


@student_router.get("/current")
def current(learner: Learner | None = Depends(current_learner), s: SchoolServices = Depends(services)) -> dict:
    game = s.live_quiz.for_class(learner)
    return {"code": game.code if game else None, "unit_label": game.unit_label if game else None}


@student_router.post("/join")
def join(body: LiveJoinIn, learner: Learner | None = Depends(current_learner),
         s: SchoolServices = Depends(services)) -> dict:
    joined = s.live_quiz.join(body.code, body.name, learner)
    return {"token": joined.token, **live_player_out(joined.game, joined.player)}


@student_router.get("/{code}")
def screen(code: str, token: str = Depends(player_token), s: SchoolServices = Depends(services)) -> dict:
    return live_player_out(*s.live_quiz.play(code, token))


@student_router.post("/{code}/answer")
def answer(code: str, body: LiveAnswerIn, token: str = Depends(player_token),
           s: SchoolServices = Depends(services)) -> dict:
    return live_player_out(*s.live_quiz.answer(code, token, body.question, body.choice))
