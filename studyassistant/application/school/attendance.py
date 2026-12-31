"""The daily register: teachers take it per class, leaders see who misses school.

Any teacher of the class (or its homeroom teacher) can take or correct the
register; the school leadership can too. A day is "taken" once it is saved,
with a mark for every student in the class.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from ...domain.errors import NotFound, ValidationFailed
from ...domain.school.attendance import Entry, Mark, Summary, check_day
from ...domain.school.entities import AcademicYear, ClassSection, Staff, Term
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from ..tables import Sheet
from .context import SchoolContext, require


@dataclass(frozen=True)
class RegisterRow:
    entry: EnrolledStudent
    mark: Entry | None


@dataclass(frozen=True)
class Register:
    section: ClassSection
    day: date
    taken: bool
    rows: tuple[RegisterRow, ...]
    recent: tuple[date, ...]       # days taken in the last four weeks, for the calendar strip
    previous: date | None          # the school days either side (no Sundays, none in the future)
    following: date | None


@dataclass(frozen=True)
class StudentTotal:
    entry: EnrolledStudent
    summary: Summary


@dataclass(frozen=True)
class ClassAttendance:
    section: ClassSection
    low: date
    high: date
    days: int                       # days the register was taken
    rows: tuple[StudentTotal, ...]


class AttendanceService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def today(self) -> date:
        """The latest school day: today, or Saturday on a Sunday."""
        today = self.ctx.clock.today()
        return today - timedelta(days=1) if today.weekday() == 6 else today

    def register(self, actor: Staff, class_id: str, day: date) -> Register:
        section = self.ctx.require_class(actor, Permission.ATTENDANCE_TAKE, class_id)
        year = self._year(section)
        check_day(day, self.ctx.clock.today(), year.starts_on, year.ends_on)
        marks = self.ctx.attendance.day(section.id, day)
        rows = tuple(RegisterRow(e, marks.get(e.student.id)) for e in self.ctx.students.in_class(section.id))
        recent = self.ctx.attendance.days_taken(section.id, day - timedelta(days=27), day)
        return Register(section, day, bool(marks), rows, tuple(recent),
                        _step(day, -1, year.starts_on, self.ctx.clock.today()), _step(day, 1, year.starts_on, min(year.ends_on, self.ctx.clock.today())))

    def save(self, actor: Staff, class_id: str, day: date, marks: dict[str, tuple[str, str]]) -> Register:
        """``marks``: student id → (mark, note). Students left out are marked present."""
        section = self.ctx.require_class(actor, Permission.ATTENDANCE_TAKE, class_id)
        year = self._year(section)
        check_day(day, self.ctx.clock.today(), year.starts_on, year.ends_on)
        students = {e.student.id for e in self.ctx.students.in_class(section.id)}
        if not students:
            raise ValidationFailed("This class has no students yet")
        unknown = set(marks) - students
        if unknown:
            raise NotFound("Some students are not in this class", count=len(unknown))
        try:
            entries = {sid: Entry(*marks[sid]) if sid in marks else Entry(Mark.PRESENT) for sid in students}
        except ValueError as e:
            raise ValidationFailed("A mark must be present, absent, late or excused") from e
        before = self.ctx.attendance.day(section.id, day)
        self.ctx.attendance.save_day(section.id, day, entries, actor.id, self.ctx.clock.now())
        changed = sum(1 for sid, e in entries.items() if before.get(sid) != e)
        self.ctx.log(actor, "attendance.corrected" if before else "attendance.taken", "class_section", section.id,
                     day=day.isoformat(), absent=sum(e.mark == Mark.ABSENT for e in entries.values()),
                     **({"changed": changed} if before else {}))
        return self.register(actor, class_id, day)

    def totals(self, actor: Staff, class_id: str, term_id: str | None = None) -> ClassAttendance:
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        low, high = self.span(section, term_id)
        sums = self.ctx.attendance.summaries(section.id, low, high)
        days = len(self.ctx.attendance.days_taken(section.id, low, high))
        rows = tuple(StudentTotal(e, sums.get(e.student.id, Summary())) for e in self.ctx.students.in_class(section.id))
        return ClassAttendance(section, low, high, days, rows)

    def totals_sheet(self, actor: Staff, class_id: str, term_id: str | None = None) -> tuple[str, Sheet]:
        """The totals as a spreadsheet, e.g. for the woreda's attendance report."""
        require(actor, Permission.DATA_EXPORT)
        a = self.totals(actor, class_id, term_id)
        self.ctx.log(actor, "export.attendance", "class_section", class_id, days=a.days)
        rows = [[r.entry.enrollment.roster_no, r.entry.student.full_name, r.entry.student.sex.value, r.summary.days,
                 r.summary.absent, r.summary.excused, r.summary.late, r.summary.missed_percent] for r in a.rows]
        return f"{a.section.label} attendance", Sheet(f"{a.section.label} attendance",
                                                     ["No.", "Name", "Sex", "Days", "Absent", "Excused", "Late", "Missed %"], rows)

    def span(self, section: ClassSection, term_id: str | None) -> tuple[date, date]:
        """The term's days, or the year's so far."""
        year = self._year(section)
        if term_id:
            term = self._term(year, term_id)
            return term.starts_on, min(term.ends_on, self.ctx.clock.today())
        return year.starts_on, min(year.ends_on, self.ctx.clock.today())

    def _year(self, section: ClassSection) -> AcademicYear:
        year = self.ctx.years.get(section.academic_year_id)
        if year is None:
            raise NotFound("Academic year not found")
        return year

    @staticmethod
    def _term(year: AcademicYear, term_id: str) -> Term:
        term = next((t for t in year.terms if t.id == term_id), None)
        if term is None:
            raise NotFound("Term not found")
        return term


def _step(day: date, direction: int, low: date, high: date) -> date | None:
    d = day + timedelta(days=direction)
    if d.weekday() == 6:
        d += timedelta(days=direction)
    return d if low <= d <= high else None
