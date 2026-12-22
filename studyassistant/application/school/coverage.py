"""Syllabus coverage: teachers mark the sections they taught, the school sees who is behind.

The plan and the "behind" rule are in domain/school/coverage.py. Units hidden
for a class are left out of its plan and its counts, as in the mastery grid.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from ...domain.errors import NotFound
from ...domain.school.coverage import (
    Progress,
    Status,
    SyllabusPlan,
    Taught,
    build_plan,
    check_finish_date,
    check_taught_date,
    school_days,
)
from ...domain.school.entities import AcademicYear, ClassSection, Staff, grade_order
from ...domain.school.learning import CatalogSection, CatalogUnit
from ...domain.school.roles import Permission
from .context import SchoolContext, require


@dataclass(frozen=True)
class SectionCoverage:
    section: CatalogSection
    due_on: date
    taught: Taught | None
    lesson_plan_id: str | None = None


@dataclass(frozen=True)
class UnitCoverage:
    unit: CatalogUnit
    sections: list[SectionCoverage]
    own_date: date | None               # set by a teacher; None: worked out

    @property
    def finish_on(self) -> date:
        return self.own_date or self.sections[-1].due_on


@dataclass(frozen=True)
class ClassCoverage:
    section: ClassSection
    units: list[UnitCoverage]
    hidden: list[CatalogUnit]           # left out, because hidden for this class
    progress: Progress
    today: date


@dataclass(frozen=True)
class ClassSummary:
    section: ClassSection
    progress: Progress
    last_marked_on: date | None


@dataclass(frozen=True)
class _Syllabus:
    """A class's units and plan, worked out once per request."""

    year: AcademicYear
    units: list[CatalogUnit]
    hidden: list[CatalogUnit]
    finish: dict[str, date]
    plan: SyllabusPlan

    def progress(self, taught: dict[str, Taught], today: date) -> Progress:
        done = sum(1 for u in self.units for s in u.sections if s.id in taught)
        return self.plan.progress(done, today)


class CoverageService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # --------------------------------------------------------------- reading

    def for_class(self, actor: Staff, class_id: str) -> ClassCoverage:
        section = self.ctx.require_class(actor, self._view_permission(actor), class_id)
        syllabus = self._syllabus(section)
        taught = self.ctx.coverage.taught(section.id)
        lesson_plans = {p.section_id: p.id for p in reversed(self.ctx.lesson_plans.list(class_ids={section.id}))}
        today = self.ctx.clock.today()
        units, position = [], 0
        for u in syllabus.units:
            rows = [SectionCoverage(s, syllabus.plan.due_on(position + n), taught.get(s.id), lesson_plans.get(s.id))
                    for n, s in enumerate(u.sections)]
            own_date = syllabus.finish[u.id] if u.id in syllabus.plan.dated_units else None
            units.append(UnitCoverage(u, rows, own_date))
            position += len(rows)
        return ClassCoverage(section, units, syllabus.hidden, syllabus.progress(taught, today), today)

    def overview(self, actor: Staff) -> list[ClassSummary]:
        """The classes the actor may see, most behind first and those with nothing marked last.

        Tutoring groups are listed for their own tutor only.
        """
        require(actor, self._view_permission(actor))
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        if year is None:
            return []
        mine = self.ctx.visible_class_ids(actor, year.id)
        classes = [c for c in self.ctx.classes.list(year.id) if mine is None or c.id in mine]
        classes += self.ctx.classes.groups(year.id, owner_staff_id=actor.id)
        rows = [r for c in classes if (r := self._summary(c)).progress.total]     # a grade without a textbook has no row
        return sorted(rows, key=lambda r: (r.progress.status == Status.NOT_STARTED, r.progress.weeks,
                                           grade_order(r.section.grade), r.section.label))

    def staff_names(self) -> dict[str, str]:
        """Who marked what, for showing it."""
        return {s.id: s.full_name for s in self.ctx.staff.list()}

    # --------------------------------------------------------------- marking

    def mark_section(self, actor: Staff, class_id: str, section_id: str, day: date | None = None) -> None:
        """Mark one section as taught: today, or on ``day``. With a day, a marked section is moved to it."""
        section, syllabus = self._editable(actor, class_id)
        if not any(s.id == section_id for u in syllabus.units for s in u.sections):
            raise NotFound("This section is not in the class's syllabus")
        if day is None and section_id in self.ctx.coverage.taught(section.id):
            return          # a second tap or a colleague's: the first date stands
        self._mark(actor, section, syllabus.year, [section_id], day)

    def mark_unit(self, actor: Staff, class_id: str, unit_id: str, day: date | None = None) -> None:
        """Mark the unit's remaining sections; those already marked keep their dates."""
        section, syllabus = self._editable(actor, class_id)
        taught = self.ctx.coverage.taught(section.id)
        remaining = [s.id for s in self._unit(syllabus, unit_id).sections if s.id not in taught]
        if remaining:
            self._mark(actor, section, syllabus.year, remaining, day)

    def unmark_section(self, actor: Staff, class_id: str, section_id: str) -> None:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        was = self.ctx.coverage.taught(section.id).get(section_id)
        if was is None:
            return
        with self.ctx.tx.transaction():
            self.ctx.coverage.unmark(section.id, section_id)
            self.ctx.log(actor, "coverage.unmarked", "class_section", section.id, class_section_id=section.id,
                         section=section_id, taught_on=was.taught_on.isoformat())

    def set_finish_date(self, actor: Staff, class_id: str, unit_id: str, day: date | None) -> None:
        """Plan when a unit is finished; None goes back to the even spread."""
        section, syllabus = self._editable(actor, class_id)
        unit = self._unit(syllabus, unit_id)
        if day is not None:
            in_use = {uid: d for uid, d in syllabus.finish.items() if uid in syllabus.plan.dated_units}
            check_finish_date(syllabus.units, syllabus.plan.days, in_use, unit, day)
        with self.ctx.tx.transaction():
            self.ctx.coverage.set_finish_date(section.id, unit.id, day)
            self.ctx.log(actor, "coverage.finish_date_set", "class_section", section.id, class_section_id=section.id,
                         unit=unit.id, finish_on=day.isoformat() if day else "")

    # --------------------------------------------------------------- helpers

    @staticmethod
    def _view_permission(actor: Staff) -> Permission:
        """Either permission opens these screens."""
        return Permission.INSIGHTS_VIEW if actor.can(Permission.INSIGHTS_VIEW) else Permission.UNITS_MANAGE

    def _editable(self, actor: Staff, class_id: str) -> tuple[ClassSection, _Syllabus]:
        section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        return section, self._syllabus(section)

    def _mark(self, actor: Staff, section: ClassSection, year: AcademicYear, section_ids: list[str], day: date | None) -> None:
        today = self.ctx.clock.today()
        day = day or min(today, year.ends_on)       # catching up after the year ended
        check_taught_date(day, today, year)
        with self.ctx.tx.transaction():
            self.ctx.coverage.mark(section.id, section_ids, Taught(day, actor.id, self.ctx.clock.now()))
            self.ctx.log(actor, "coverage.marked", "class_section", section.id, class_section_id=section.id,
                         sections=section_ids, taught_on=day.isoformat())

    def _syllabus(self, section: ClassSection) -> _Syllabus:
        year = self.ctx.years.get(section.academic_year_id)
        if year is None:
            raise NotFound("Academic year not found")
        hidden_school = self.ctx.learning.school_hidden_units()
        hidden_class = self.ctx.learning.class_visibility(section.id)
        units, hidden = [], []
        for u in sorted(self.ctx.catalog.units(), key=lambda u: (u.number, u.id)):
            if u.grade == section.grade and u.sections:
                (hidden if hidden_class.get(u.id, u.id in hidden_school) else units).append(u)
        finish = self.ctx.coverage.finish_dates(section.id)
        return _Syllabus(year, units, hidden, finish, build_plan(units, school_days(year), finish))

    def _summary(self, section: ClassSection) -> ClassSummary:
        taught = self.ctx.coverage.taught(section.id)
        last = max((t.marked_at for t in taught.values()), default=None)
        return ClassSummary(section, self._syllabus(section).progress(taught, self.ctx.clock.today()),
                            datetime.fromtimestamp(last).date() if last is not None else None)

    @staticmethod
    def _unit(syllabus: _Syllabus, unit_id: str) -> CatalogUnit:
        unit = next((u for u in syllabus.units if u.id == unit_id), None)
        if unit is None:
            raise NotFound("This unit is not in the class's syllabus")
        return unit
