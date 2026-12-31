"""Students at risk: per class for its teachers, school-wide for the leadership."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ...domain.errors import NotFound
from ...domain.school.early_warning import (
    FAIL_BELOW,
    QUIET_DAYS,
    Level,
    Reason,
    attendance_reason,
    marks_reason,
    marks_so_far,
    practice_reason,
)
from ...domain.school.entities import AcademicYear, ClassSection, Staff, StudentMode, Term, grade_order
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from .context import SchoolContext, require
from .gradebook import GradebookService


@dataclass(frozen=True)
class AtRisk:
    section: ClassSection
    entry: EnrolledStudent
    reasons: tuple[Reason, ...]

    @property
    def high(self) -> int:
        return sum(1 for r in self.reasons if r.level == Level.HIGH)


@dataclass(frozen=True)
class RiskList:
    term: Term | None
    classes: tuple[ClassSection, ...]
    students: int                    # in those classes
    at_risk: tuple[AtRisk, ...]      # most serious first
    practice_checked: bool           # students sign in, so app practice could be judged


class EarlyWarningService:
    def __init__(self, ctx: SchoolContext, gradebook: GradebookService) -> None:
        self.ctx = ctx
        self.gradebook = gradebook

    def students_at_risk(self, actor: Staff, class_id: str | None = None) -> RiskList:
        if class_id:
            sections = [self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)]
            year = self.ctx.years.get(sections[0].academic_year_id)
        else:
            require(actor, Permission.OVERVIEW_VIEW)
            year = next((y for y in self.ctx.years.list() if y.is_current), None)
            sections = sorted(self.ctx.classes.list(year.id), key=lambda c: (grade_order(c.grade), c.name)) if year else []
        if year is None:
            raise NotFound("There is no current academic year")
        today, now = self.ctx.clock.today(), self.ctx.clock.now()
        term = current_term(year, today)
        school = self.ctx.schools.get()
        signed_in = bool(school and school.student_mode == StudentMode.SIGNED_IN)
        found: list[AtRisk] = []
        students = 0
        for section in sections:
            roster = self.ctx.students.in_class(section.id)
            students += len(roster)
            days = self.ctx.attendance.summaries(section.id, year.starts_on, min(today, year.ends_on))
            low_marks: dict[str, dict[str, float]] = {}
            for m in self.gradebook.class_mark_lists(section, term) if term else []:
                for row in m.rows:
                    pct = marks_so_far(m.components, {k: v.score for k, v in row.cells.items()})
                    if pct is not None and pct < FAIL_BELOW:
                        low_marks.setdefault(row.entry.student.id, {})[m.subject.name_en] = pct
            practised = self.ctx.activity.practice_days_by_student(now - QUIET_DAYS * 86400, now + 1, section.id) if signed_in else {}
            class_practises = any(practised.values())
            for e in roster:
                sid = e.student.id
                reasons = [r for r in (
                    attendance_reason(days[sid]) if sid in days else None,
                    marks_reason(low_marks.get(sid, {})),
                    practice_reason() if signed_in and class_practises and not practised.get(sid) else None,
                ) if r is not None]
                # Not practising alone is not a reason to call a family.
                if reasons and not all(r.sign == "practice" for r in reasons):
                    found.append(AtRisk(section, e, tuple(reasons)))
        found.sort(key=lambda a: (-a.high, -len(a.reasons), grade_order(a.section.grade), a.section.name, a.entry.enrollment.roster_no))
        return RiskList(term, tuple(sections), students, tuple(found), signed_in)


def current_term(year: AcademicYear, today: date) -> Term | None:
    """The term running today, or the last one that has started."""
    terms = sorted(year.terms, key=lambda t: t.sequence)
    running = next((t for t in terms if t.starts_on <= today <= t.ends_on), None)
    return running or next((t for t in reversed(terms) if t.starts_on <= today), terms[0] if terms else None)
