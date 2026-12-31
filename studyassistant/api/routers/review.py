"""Smart review: the questions a student missed, back after some days."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.school.review import ReviewItem
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.school.review import CardKind
from ..dependencies import learner_outside_exam, services
from ..schemas import unit_brief

student_router = APIRouter(prefix="/api/student/review", tags=["smart review"])


class ReviewAnswerIn(BaseModel):
    choice: int = Field(ge=0, le=9)


def item_out(i: ReviewItem) -> dict:
    c = i.card.content
    out = {"id": i.card.id, "kind": str(i.card.kind), "unit": unit_brief(i.unit), "section_id": i.card.section_id,
           "question": c["question"]}
    if i.card.kind == CardKind.QUESTION:
        return {**out, "options": [c["options"][n] for n in i.order]}      # without the answer
    return {**out, "label": c.get("label") or "", "context": c.get("context") or "", "type": c.get("type") or "open",
            "options": c.get("options") or [], "page": c.get("page")}


@student_router.get("")
def today(response: Response, learner: Learner | None = Depends(learner_outside_exam), s: SchoolServices = Depends(services)) -> dict:
    response.headers["Cache-Control"] = "no-store"
    r = s.review.today(learner)
    return {"items": [item_out(i) for i in r.items], "due": r.due, "later": r.later, "learned": r.learned}


@student_router.post("/{card_id}")
def answer(card_id: str, body: ReviewAnswerIn, learner: Learner | None = Depends(learner_outside_exam),
           s: SchoolServices = Depends(services)) -> dict:
    r = s.review.answer(learner, card_id, body.choice)
    return {"correct": r.correct, "right": r.right, "explanation": r.explanation, "learned": r.card.learned}
