"""A student's own progress: released marks, attendance, topics, and what is new."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Response

from ...application.school.students import Learner
from ...container import SchoolServices
from ...domain.calendar import EthiopianDate
from ...domain.school.attendance import Mark
from ...domain.school.my_progress import MyAttendance, News, SubjectMarks
from ..dependencies import learner_outside_exam, services
from .readiness import exam_out, unit_out

student_router = APIRouter(prefix="/api/student/my-progress", tags=["my-progress"])


def day_out(day: date) -> dict:
    ec = EthiopianDate.from_gregorian(day)
    return {"date": ec.iso(), "label_en": ec.label("en"), "label_am": ec.label("am")}


def subject_out(m: SubjectMarks) -> dict:
    """Without "tests", and so without any number, until the mark sheet is locked."""
    out = {"name_en": m.subject.name_en, "name_am": m.subject.name_am, "finished": m.tests is not None}
    if m.tests is not None:
        out["tests"] = [{"name": x.name, "score": x.score, "max": x.max_mark} for x in m.tests]
        out["total"] = m.total
    return out


def attendance_out(a: MyAttendance) -> dict:
    return {"term": a.term.name, "days": len(a.marks), "present": a.count(Mark.PRESENT), "late": a.count(Mark.LATE),
            "absent": len(a.missed), "absent_days": [{**day_out(day), "excused": excused} for day, excused in a.missed]}


def news_out(n: News) -> dict:
    return {"kind": n.kind, "title": n.title, "title_am": n.title_am or n.title, "count": n.count, "link": n.link}


@student_router.get("")
def my_progress(response: Response, learner: Learner | None = Depends(learner_outside_exam),
                s: SchoolServices = Depends(services)) -> dict:
    response.headers["Cache-Control"] = "no-store"
    p = s.my_progress.mine(learner)
    return {"marks": [{"term": m.term.name, "subjects": [subject_out(x) for x in m.subjects]} for m in p.marks],
            "attendance": attendance_out(p.attendance) if p.attendance else None,
            "topics": [{**unit_out(t.unit), "standing": t.standing} for t in p.topics]}


@student_router.post("/visit")
def open_home(response: Response, learner: Learner | None = Depends(learner_outside_exam),
              s: SchoolServices = Depends(services)) -> dict:
    """The student opened the home page. A POST because it remembers the visit."""
    response.headers["Cache-Control"] = "no-store"
    w = s.my_progress.open_home(learner)
    return {"news": [news_out(n) for n in w.news], "strong": w.strong, "units": w.units, "exam": exam_out(w.exam)}
