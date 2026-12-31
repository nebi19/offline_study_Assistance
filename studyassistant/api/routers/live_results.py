"""Finished live class quizzes: a student's own answers, and a teacher's per-question report."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Response

from ...application.school.live_results import GameReport, StudentReview
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ...domain.school.live_quiz import GameResult, PlayerResult
from ..dependencies import current_staff, learner_outside_exam, services
from ..schemas import ec_date

router = APIRouter(prefix="/api/school/live-results", tags=["live quiz"])
student_router = APIRouter(prefix="/api/student/live-results", tags=["live quiz"])

NO_STORE = {"Cache-Control": "no-store"}


def _when(at: float) -> dict:
    return {"finished_at": at, "finished_on": ec_date(date.fromtimestamp(at))}


def _podium(g: GameResult) -> list[dict]:
    return [{"rank": p.rank, "name": p.name, "points": p.points, "correct": p.correct} for p in g.podium()]


def review_out(r: StudentReview) -> dict:
    g, me = r.game, r.me
    questions = []
    for no, q in enumerate(g.questions):
        mine = me.answer(no)
        questions.append({"no": no, "text": q.question, "options": list(q.options), "answer_index": q.answer_index,
                          "explanation": q.explanation, "my_choice": mine.choice if mine else None,
                          "correct": bool(mine and mine.correct), "points": mine.points if mine else 0,
                          "seconds": mine.seconds if mine else None})
    return {"type": "live", "id": g.id, "title": g.unit_label, "class_label": g.class_label, **_when(g.finished_at),
            "ended_early": g.ended_early, "name": me.name, "points": me.points, "rank": me.rank,
            "correct": me.correct, "asked": g.asked, "players": len(g.players), "podium": _podium(g),
            "questions": questions}


def _player_out(p: PlayerResult) -> dict:
    return {"name": p.name, "signed_in": p.student_id is not None, "points": p.points, "rank": p.rank,
            "correct": p.correct}


def game_out(g: GameResult) -> dict:
    return {"id": g.id, "title": g.unit_label, "unit_id": g.unit_id, "class_label": g.class_label, **_when(g.finished_at),
            "started_at": g.started_at, "ended_early": g.ended_early, "asked": g.asked, "players": len(g.players),
            "average_percent": g.average_percent(), "hard": sum(g.hard(no) for no in range(g.asked))}


def report_out(r: GameReport) -> dict:
    g = r.game
    return {**game_out(g),
            "questions": [{"no": q.no, "text": g.questions[q.no].question, "options": list(g.questions[q.no].options),
                           "answer_index": g.questions[q.no].answer_index, "percent_correct": q.percent_correct,
                           "answered": q.answered, "hard": q.hard} for q in r.questions],
            "standings": [_player_out(p) for p in g.players]}


# ---------------------------------------------------------------- the teacher


@router.get("")
def class_games(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"games": [game_out(g) for g in s.live_results.for_class(staff, class_id)]}


@router.get("/{game_id}")
def game_report(game_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return report_out(s.live_results.report(staff, game_id))


# ---------------------------------------------------------------- the student


@student_router.get("/{game_id}")
def my_game(game_id: str, response: Response, learner: Learner | None = Depends(learner_outside_exam),
            s: SchoolServices = Depends(services)) -> dict:
    response.headers.update(NO_STORE)
    return review_out(s.live_results.review(learner, game_id))
