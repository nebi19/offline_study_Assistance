"""Grade 8 exam readiness: the exam date, mock exams, and each student's readiness."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ...application.school.readiness import ExamDate, MockInput
from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.calendar import EthiopianDate
from ...domain.school.contests import MOCK_PROBLEM_COUNT
from ...domain.school.entities import Staff
from ...domain.school.learning import CatalogUnit
from ...domain.school.readiness import Readiness
from ..dependencies import current_learner, current_staff, services
from ..schemas import class_out
from .contests import contest_out, starts_at

router = APIRouter(prefix="/api/school/readiness", tags=["readiness"])
student_router = APIRouter(prefix="/api/student/readiness", tags=["readiness"])


class ExamDateIn(BaseModel):
    date: str | None = Field(default=None, max_length=10)     # Ethiopian calendar YYYY-MM-DD; empty clears it


class MockIn(BaseModel):
    title: str = Field(min_length=3, max_length=80)
    class_ids: list[str] = Field(min_length=1, max_length=12)
    count: int = Field(ge=MOCK_PROBLEM_COUNT[0], le=MOCK_PROBLEM_COUNT[1])
    duration_minutes: int = Field(ge=5, le=180)
    starts_in_minutes: int | None = Field(default=None, ge=0, le=60 * 24 * 14)
    start_day: int = Field(default=0, ge=0, le=14)
    start_time: str = Field(default="", max_length=5)


def exam_out(e: ExamDate | None) -> dict | None:
    if e is None:
        return None
    day = EthiopianDate.parse(e.ec)
    return {"date": e.ec, "days_left": e.days_left, "label_en": day.label("en"), "label_am": day.label("am")}


def unit_out(u: CatalogUnit) -> dict:
    return {"id": u.id, "grade": u.grade, "number": u.number, "title": u.title}


def readiness_out(r: Readiness) -> dict:
    score = r.score
    mock = r.latest_mock
    return {
        "verdict": r.verdict, "score": round(100 * score) if score is not None else None,
        "coverage": round(100 * r.coverage), "units_counted": len(r.counted), "units": len(r.units),
        "to_work_on": r.to_work_on(),
        "unit_levels": {u.unit_id: {"level": u.evidence.level, "right": u.evidence.right,
                                    "answered": u.evidence.answered} for u in r.units},
        "latest_mock": {"id": mock.contest_id, "title": mock.title, "right": mock.right, "total": mock.total,
                        "percent": mock.percent} if mock else None,
        "mocks": len(r.mocks),
    }


# ----------------------------------------------------------------- staff

@router.get("")
def readiness_settings(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    """The exam date, the exam units, and how many approved questions each has for mock exams."""
    available = s.readiness.questions_available()
    return {"exam": exam_out(s.readiness.exam_date()),
            "units": [{**unit_out(u), "questions": available.get(u.id, 0)} for u in s.readiness.exam_units()],
            "questions": sum(available.values()), "mock_count": list(MOCK_PROBLEM_COUNT)}


@router.put("/exam-date")
def set_exam_date(body: ExamDateIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"exam": exam_out(s.readiness.set_exam_date(staff, (body.date or "").strip() or None))}


@router.post("/mocks", status_code=201)
def create_mock(body: MockIn, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    now = s.contests.now()
    c = s.readiness.create_mock(staff, MockInput(body.title.strip(), body.class_ids, body.count,
                                                 starts_at(body, now), body.duration_minutes))
    return contest_out(c, c.phase(now), now)


@router.get("/classes/{class_id}")
def class_readiness(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    r = s.readiness.for_class(staff, class_id)
    now = s.contests.now()
    return {
        "class": class_out(r.section),
        "exam": exam_out(r.exam),
        "units": [unit_out(u) for u in r.units],
        "students": [{"id": e.student.id, "roster_no": e.enrollment.roster_no, "full_name": e.student.full_name,
                      **readiness_out(x)} for e, x in r.rows],
        "mocks": [contest_out(c, c.phase(now), now) for c in r.mocks],
    }


# ----------------------------------------------------------------- students

@student_router.get("")
def my_readiness(response: Response, learner: Learner | None = Depends(current_learner),
                 s: SchoolServices = Depends(services)) -> dict:
    """A signed-in Grade 8 student's readiness and countdown; {"readiness": null} for anyone else."""
    response.headers["Cache-Control"] = "no-store"
    mine = s.readiness.for_learner(learner)
    if mine is None:
        return {"readiness": None}
    units = mine.units
    return {"readiness": readiness_out(mine.readiness), "exam": exam_out(mine.exam),
            "work_on": [unit_out(units[uid]) for uid in mine.readiness.to_work_on() if uid in units]}
