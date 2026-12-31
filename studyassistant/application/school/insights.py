"""Learning insights: per class and section, per student, and for the whole school."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from ...domain.errors import NotFound
from ...domain.school.entities import ClassSection, Staff, StudentMode, grade_order
from ...domain.school.insights import (
    INACTIVE_DAYS,
    AskedGroup,
    Period,
    Tally,
    group_questions,
    weakest,
)
from ...domain.school.learning import CatalogSection, CatalogUnit
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from ..ports import ClassTotals, QuizResult
from ..tables import Sheet
from .context import SchoolContext, require

DAY = 86400
LIVE_MINUTES = 5


@dataclass(frozen=True)
class SectionInsight:
    section: CatalogSection | None  # None: activity not tied to one section
    tally: Tally
    read_by: int = 0
    weak: bool = False
    asked: list[AskedGroup] = field(default_factory=list)


@dataclass(frozen=True)
class UnitInsight:
    unit: CatalogUnit
    tally: Tally
    sections: list[SectionInsight]


@dataclass(frozen=True)
class ClassInsights:
    section: ClassSection
    signed_in: bool
    shows_questions: bool
    students: int
    units: list[UnitInsight]
    inactive: list[tuple[EnrolledStudent, float | None]]  # with the time last seen


@dataclass(frozen=True)
class StudentReport:
    section: ClassSection
    entry: EnrolledStudent
    units: list[UnitInsight]
    quizzes: list[tuple[CatalogUnit | None, QuizResult]]
    visits: int
    last_active: float | None
    shows_questions: bool


@dataclass(frozen=True)
class ClassOverview:
    section: ClassSection
    students: int
    totals: ClassTotals
    assignments: int


@dataclass(frozen=True)
class SchoolOverview:
    classes: list[ClassOverview]
    units: list[tuple[CatalogUnit, Tally]]
    staff: list[tuple[Staff, dict[str, int], float | None]]  # counts of work done, last sign-in


@dataclass(frozen=True)
class LiveStudent:
    entry: EnrolledStudent
    here_now: bool
    since: float | None


class InsightsService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ---------------------------------------------------------------- period

    def period(self, term_id: str | None = None, start: date | None = None, end: date | None = None) -> Period:
        if term_id:
            for year in self.ctx.years.list():
                for term in year.terms:
                    if term.id == term_id:
                        return Period(term.starts_on, term.ends_on)
            raise NotFound("Term not found")
        return Period(start, end)

    # ----------------------------------------------------------------- class

    def class_insights(self, actor: Staff, class_id: str, period: Period = Period(),
                       inactive_days: int = INACTIVE_DAYS) -> ClassInsights:
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        signed_in = self._signed_in()
        students = self.ctx.students.in_class(section.id)
        shows = self._shows_questions(actor)
        units = self._units(section, period, shows)
        inactive = []
        if signed_in:
            seen = self.ctx.activity.last_active(section.id)
            limit = self.ctx.clock.now() - max(1, min(inactive_days, 365)) * DAY
            inactive = [(e, seen.get(e.student.id)) for e in students if (seen.get(e.student.id) or 0) < limit]
        return ClassInsights(section, signed_in, shows, len(students), units, inactive)

    def _units(self, section: ClassSection, period: Period, shows: bool, student_id: str | None = None) -> list[UnitInsight]:
        bounds = period.bounds()
        tallies = self.ctx.activity.section_tallies(section.id, *bounds, student_id)
        reads = self.ctx.activity.section_reads(section.id, *bounds, student_id)
        asked: dict[tuple[str, str | None], list[tuple[str, bool]]] = {}
        if shows:
            for q in self.ctx.activity.asked(section.id, *bounds, student_id):
                asked.setdefault((q.unit_id, q.section_id), []).append((q.question, q.answered))
        weak = weakest({f"{u}|{s}": t for (u, s), t in tallies.items() if s}) if student_id is None else set()
        out = []
        touched = {u for u, _ in tallies}
        units = [u for u in self.ctx.catalog.units() if u.grade == section.grade or u.id in touched]
        for unit in sorted(units, key=lambda u: (u.grade != section.grade, u.grade, u.number, u.id)):
            rows = [
                SectionInsight(s, tallies.get((unit.id, s.id), Tally()), reads.get(s.id, 0), f"{unit.id}|{s.id}" in weak,
                               group_questions(asked.get((unit.id, s.id), [])))
                for s in unit.sections
            ]
            known = {s.id for s in unit.sections}
            rest = [k for k in tallies if k[0] == unit.id and k[1] not in known]
            if rest:
                loose = [q for k in rest for q in asked.get(k, [])]
                rows.append(SectionInsight(None, sum((tallies[k] for k in rest), Tally()), asked=group_questions(loose)))
            out.append(UnitInsight(unit, sum((r.tally for r in rows), Tally()), rows))
        return out

    # --------------------------------------------------------------- student

    def student_report(self, actor: Staff, student_id: str, period: Period = Period()) -> StudentReport:
        """One student's progress, for the teachers of their class."""
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        enrollment = self.ctx.students.active_enrollment(student_id, year.id) if year else None
        student = self.ctx.students.get(student_id)
        if enrollment is None or student is None:
            raise NotFound("Student not found in the current year")
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, enrollment.class_section_id)
        shows = self._shows_questions(actor)
        low, high = period.bounds()
        results = [r for r in self.ctx.learning.quiz_results(section.id, student_id) if low <= r.submitted_at < high]
        results.sort(key=lambda r: r.submitted_at, reverse=True)
        return StudentReport(
            section, EnrolledStudent(student, enrollment), self._units(section, period, shows, student_id),
            [(self.ctx.catalog.unit(r.unit_id), r) for r in results],
            self.ctx.activity.visit_count(student_id, low, high),
            self.ctx.activity.last_active(section.id).get(student_id), shows,
        )

    # ------------------------------------------------------------ live class

    def live(self, actor: Staff, class_id: str) -> tuple[ClassSection, bool, list[LiveStudent], ClassTotals]:
        """The class right now: who is signed in, and what happened today."""
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        now, today = self.ctx.clock.now(), self.ctx.clock.today()
        low, high = Period(today, today).bounds()
        totals = self.ctx.activity.class_totals(low, high).get(section.id, ClassTotals())
        if not self._signed_in():
            return section, False, [], totals
        visits = self.ctx.activity.visits_since(section.id, low)
        rows = [
            LiveStudent(e, e.student.id in visits and visits[e.student.id][1] > now - LIVE_MINUTES * 60,
                        visits[e.student.id][0] if e.student.id in visits else None)
            for e in self.ctx.students.in_class(section.id)
        ]
        return section, True, rows, totals

    # ---------------------------------------------------------------- school

    def school_overview(self, actor: Staff, period: Period = Period()) -> SchoolOverview:
        require(actor, Permission.OVERVIEW_VIEW)
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        bounds = period.bounds()
        totals = self.ctx.activity.class_totals(*bounds)
        work = self.ctx.activity.staff_work(*bounds)
        classes = sorted(self.ctx.classes.list(year.id), key=lambda c: (grade_order(c.grade), c.name)) if year else []
        set_work = self.ctx.activity.assignment_counts(*bounds)
        tallies = self.ctx.activity.unit_tallies(*bounds, [c.id for c in classes])
        return SchoolOverview(
            [ClassOverview(c, self.ctx.students.count_in_class(c.id), totals.get(c.id, ClassTotals()), set_work.get(c.id, 0))
             for c in classes],
            [(u, tallies[u.id]) for u in sorted(self.ctx.catalog.units(), key=lambda u: (u.grade, u.number, u.id)) if u.id in tallies],
            [(s, work.get(s.id, {}), self.ctx.activity.last_login(s.id))
             for s in sorted(self.ctx.staff.list(), key=lambda s: s.full_name)
             if s.active and s.can(Permission.UNITS_MANAGE)],
        )

    def student_counts(self, actor: Staff) -> dict[str, int]:
        """Students per class of the current year (setup checklist)."""
        require(actor, Permission.SCHOOL_MANAGE)
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        return {c.id: self.ctx.students.count_in_class(c.id) for c in self.ctx.classes.list(year.id)} if year else {}

    # ---------------------------------------------------------------- export

    def class_insights_sheets(self, actor: Staff, class_id: str, period: Period = Period()) -> tuple[str, list[Sheet]]:
        require(actor, Permission.DATA_EXPORT)
        data = self.class_insights(actor, class_id, period)
        rows: list[list[object]] = []
        asked: list[list[object]] = []
        for u in data.units:
            for s in u.sections:
                name = f"{s.section.number} {s.section.title}" if s.section else "Whole unit"
                t = s.tally
                rows.append([u.unit.label, name, s.read_by if data.signed_in else None, t.questions, t.unanswered,
                             t.quiz_answers, t.quiz_percent, t.exercises, t.exercise_percent, "Weak" if s.weak else None])
                asked += [[u.unit.label, name, g.question, g.count, "Yes" if g.answered else "No"] for g in s.asked]
        sheets = [Sheet("Sections", ["Unit", "Section", "Students who read it", "Questions asked", "Not in the textbook",
                                     "Quiz answers", "Quiz % right", "Exercises checked", "Exercises % right", "Note"], rows)]
        if data.shows_questions:
            sheets.append(Sheet("Questions", ["Unit", "Section", "Question", "Times asked", "Answered from textbook"], asked))
        if data.signed_in:
            sheets.append(Sheet("Not active", ["No.", "Name", "Days since last seen"], [
                [e.enrollment.roster_no, e.student.full_name, int((self.ctx.clock.now() - seen) // DAY) if seen else "Never"]
                for e, seen in data.inactive]))
        self.ctx.log(actor, "export.insights", "class_section", class_id)
        return data.section.label, sheets

    # --------------------------------------------------------------- helpers

    def _signed_in(self) -> bool:
        school = self.ctx.schools.get()
        return school is not None and school.student_mode == StudentMode.SIGNED_IN

    def _shows_questions(self, actor: Staff) -> bool:
        school = self.ctx.schools.get()
        return bool(school and school.show_question_text and actor.can(Permission.QUESTION_TEXT_READ))
