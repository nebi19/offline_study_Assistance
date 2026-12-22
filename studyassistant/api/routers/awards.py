"""Streaks and badges (student page, and per class for certificates); a student's exercises to try again."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ..dependencies import current_learner, current_staff, learner_outside_exam, services
from ..schemas import badge_out, class_out, streak_out

staff_router = APIRouter(prefix="/api/school", tags=["awards"])
student_router = APIRouter(prefix="/api/student", tags=["awards"])


@staff_router.get("/classes/{class_id}/awards")
def class_awards(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    a = s.awards.for_class(staff, class_id)
    return {"class": class_out(a.section), "streak": streak_out(a.streak), "signed_in": a.signed_in,
            "students": [{"id": r.enrolled.student.id, "roster_no": r.enrolled.enrollment.roster_no,
                          "full_name": r.enrolled.student.full_name, "streak": streak_out(r.streak),
                          "badges": [badge_out(b) for b in r.badges]} for r in a.students]}


@student_router.get("/awards")
def my_awards(learner: Learner | None = Depends(current_learner), s: SchoolServices = Depends(services)) -> dict:
    if learner is None:
        return {"class": None, "class_streak": None, "streak": None, "badges": []}
    a = s.awards.for_learner(learner)
    return {"class": class_out(a.section), "class_streak": streak_out(a.class_streak),
            "streak": streak_out(a.streak) if a.streak else None, "badges": [badge_out(b) for b in a.badges]}


@student_router.get("/mistakes")
def my_mistakes(learner: Learner | None = Depends(learner_outside_exam), s: SchoolServices = Depends(services)) -> dict:
    return {"mistakes": [{"key": m.key, "unit_id": m.unit_id, "section_id": m.section_id, "at": m.at,
                          "label": m.exercise.label, "question": m.exercise.question, "context": m.exercise.context,
                          "type": m.exercise.type, "options": list(m.exercise.options), "page": m.exercise.page}
                         for m in s.mistakes.for_learner(learner)]}
