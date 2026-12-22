"""This week at the school, compared with last week (Overview card and printed page)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends

from ...application.school.highlights import Week
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ..dependencies import current_staff, services
from ..schemas import class_out, ec_date, streak_out, unit_brief

router = APIRouter(prefix="/api/school", tags=["highlights"])


def _week(w: Week) -> dict:
    return {"active_students": w.active_students, "quizzes": w.quizzes, "quiz_average": w.quiz_average,
            "exercises": w.exercises, "questions": w.questions}


@router.get("/highlights")
def highlights(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    h = s.highlights.this_week(staff)
    starts: date = datetime.fromtimestamp(h.starts).date()
    return {
        "starts": ec_date(starts),
        "this_week": _week(h.this_week),
        "last_week": _week(h.last_week),
        "live_quizzes": h.live_quizzes,
        "live_players": h.live_players,
        "hardest": None if h.hardest is None else {**unit_brief(h.hardest[0]), "score": h.hardest[1].score,
                                                   "answers": h.hardest[1].checked},
        "classes": [{"class": class_out(c.section), "active_students": c.this_week.active_students,
                     "quizzes": c.this_week.quizzes, "quiz_average": c.this_week.quiz_average,
                     "exercises": c.this_week.exercises, "questions": c.this_week.questions,
                     "streak": streak_out(c.streak), "badges": c.badges} for c in h.classes],
    }
