"""Learning insights: class, student, live class and the director's overview."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response

from ...application.school.academic import ec_date as parse_ec_date
from ...application.school.insights import SectionInsight, UnitInsight
from ...container import SchoolServices
from ...domain.school.entities import Staff
from ...domain.school.insights import INACTIVE_DAYS, Period, Tally
from ..dependencies import current_staff, services
from ..downloads import excel
from ..schemas import class_out, unit_brief

router = APIRouter(prefix="/api/school", tags=["insights"])


def period(term_id: str | None = Query(default=None), start: str | None = Query(default=None, alias="from"),
           end: str | None = Query(default=None, alias="to"), s: SchoolServices = Depends(services)) -> Period:
    """A term, or a range of days in the Ethiopian calendar (YYYY-MM-DD)."""
    return s.insights.period(term_id or None, parse_ec_date(start) if start else None, parse_ec_date(end) if end else None)


def tally_out(t: Tally) -> dict:
    return {"questions": t.questions, "unanswered": t.unanswered, "quiz_answers": t.quiz_answers, "quiz_percent": t.quiz_percent,
            "exercises": t.exercises, "exercise_percent": t.exercise_percent, "score": t.score}


def _section(s: SectionInsight) -> dict:
    return {"id": s.section.id if s.section else None, "title": f"{s.section.number} {s.section.title}" if s.section else None,
            "read_by": s.read_by, "weak": s.weak, **tally_out(s.tally),
            "asked": [{"question": g.question, "count": g.count, "answered": g.answered} for g in s.asked]}


def _unit(u: UnitInsight) -> dict:
    return {**unit_brief(u.unit), **tally_out(u.tally), "sections": [_section(s) for s in u.sections]}  # type: ignore[dict-item]


def _totals(t) -> dict:
    return {"questions": t.questions, "unanswered": t.unanswered, "quizzes": t.quizzes, "quiz_average": t.quiz_average,
            "exercises": t.exercises, "active_students": t.active_students, "visits": t.visits, "last_activity": t.last_activity}


@router.get("/classes/{class_id}/insights")
def class_insights(class_id: str, inactive_days: int = INACTIVE_DAYS, when: Period = Depends(period),
                   staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    d = s.insights.class_insights(staff, class_id, when, inactive_days)
    return {"class": class_out(d.section), "signed_in": d.signed_in, "shows_questions": d.shows_questions,
            "students": d.students, "units": [_unit(u) for u in d.units],
            "inactive": [{"id": e.student.id, "roster_no": e.enrollment.roster_no, "full_name": e.student.full_name, "last_seen": seen}
                         for e, seen in d.inactive]}


@router.get("/classes/{class_id}/insights.xlsx")
def export_insights(class_id: str, when: Period = Depends(period), staff: Staff = Depends(current_staff),
                    s: SchoolServices = Depends(services)) -> Response:
    label, sheets = s.insights.class_insights_sheets(staff, class_id, when)
    return excel(f"{label} insights", sheets)


@router.get("/classes/{class_id}/live")
def live_class(class_id: str, staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    section, signed_in, students, totals = s.insights.live(staff, class_id)
    return {"class": class_out(section), "signed_in": signed_in, "today": _totals(totals),
            "students": [{"id": r.entry.student.id, "roster_no": r.entry.enrollment.roster_no,
                          "full_name": r.entry.student.full_name, "here_now": r.here_now, "since": r.since} for r in students]}


@router.get("/students/{student_id}/report")
def student_report(student_id: str, when: Period = Depends(period), staff: Staff = Depends(current_staff),
                   s: SchoolServices = Depends(services)) -> dict:
    r = s.insights.student_report(staff, student_id, when)
    return {"class": class_out(r.section), "roster_no": r.entry.enrollment.roster_no, "full_name": r.entry.student.full_name,
            "visits": r.visits, "last_active": r.last_active, "shows_questions": r.shows_questions,
            "units": [_unit(u) for u in r.units],
            "quizzes": [{"unit": unit_brief(u), "score": q.score, "total": q.total, "at": q.submitted_at} for u, q in r.quizzes]}


@router.get("/overview")
def overview(when: Period = Depends(period), staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    d = s.insights.school_overview(staff, when)
    return {"classes": [{**class_out(c.section), "students": c.students, "assignments": c.assignments, **_totals(c.totals)} for c in d.classes],
            "units": [{**unit_brief(u), **tally_out(t)} for u, t in d.units],  # type: ignore[dict-item]
            "staff": [{"id": p.id, "full_name": p.full_name, "last_login": seen,
                       **{k: work.get(k, 0) for k in ("assignments", "questions_written", "marks_entered")}} for p, work, seen in d.staff]}


@router.get("/students/counts")
def student_counts(staff: Staff = Depends(current_staff), s: SchoolServices = Depends(services)) -> dict:
    return {"by_class": s.insights.student_counts(staff)}
