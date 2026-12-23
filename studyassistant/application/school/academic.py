"""School profile and academic structure: years, terms, subjects, class sections."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from ...domain.calendar import EthiopianDate
from ...domain.errors import Conflict, NotFound, ValidationFailed
from ...domain.school.entities import (
    AcademicYear,
    ClassSection,
    School,
    Staff,
    StudentMode,
    Subject,
    Term,
    grade_order,
)
from ...domain.school.roles import Permission, Role
from .context import SchoolContext, require

_PROFILE_FIELDS = {"name_en", "name_am", "national_id", "school_type", "region", "zone", "woreda", "phone"}
_SETTING_FIELDS = {"student_mode", "show_question_text", "retention_years", "tutoring_allowed", "tutoring_own_students",
                   "teachers_approve_questions"}


@dataclass(frozen=True)
class TermInput:
    name: str
    starts_on: date
    ends_on: date


class AcademicService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ---------------------------------------------------------------- school

    def school(self) -> School:
        school = self.ctx.schools.get()
        if school is None:
            raise NotFound("The school is not set up yet")
        return school

    def update_school(self, actor: Staff, changes: dict, *, guardian_consent_confirmed: bool = False) -> School:
        require(actor, Permission.SCHOOL_MANAGE)
        unknown = set(changes) - _PROFILE_FIELDS - _SETTING_FIELDS
        if unknown:
            raise ValidationFailed(f"Unknown fields: {', '.join(sorted(unknown))}")
        with self.ctx.tx.transaction():
            current = self.school()
            enabling = changes.get("student_mode") == StudentMode.SIGNED_IN and current.student_mode != StudentMode.SIGNED_IN
            if enabling and not guardian_consent_confirmed:
                # Named student data on minors needs guardian consent (Proclamation 1321/2024).
                raise ValidationFailed("Confirm that the school has guardians' consent before students sign in by name")
            school = current.updated(**changes)
            self.ctx.schools.save(school)
            changed = sorted(k for k in changes if getattr(school, k) != getattr(current, k))
            self.ctx.log(actor, "school.updated", "school", school.id, fields=changed)
            if enabling:
                self.ctx.log(actor, "school.signed_in_mode_enabled", "school", school.id, guardian_consent_confirmed=True)
        return school

    # ----------------------------------------------------------------- years

    def create_year(
        self,
        actor: Staff,
        ec_year: int,
        starts_on: date,
        ends_on: date,
        terms: list[TermInput] | None = None,
        make_current: bool = False,
    ) -> AcademicYear:
        require(actor, Permission.SCHOOL_MANAGE)
        ctx = self.ctx
        year_id = ctx.ids.new_id()
        inputs = terms if terms else default_semesters(starts_on, ends_on)
        year = AcademicYear(
            id=year_id,
            ec_year=ec_year,
            starts_on=starts_on,
            ends_on=ends_on,
            terms=tuple(
                Term(ctx.ids.new_id(), year_id, n, t.name, t.starts_on, t.ends_on) for n, t in enumerate(inputs, 1)
            ),
        )
        with ctx.tx.transaction():
            if ctx.years.by_ec_year(ec_year):
                raise Conflict(f"Academic year {year.label} already exists")
            ctx.years.add(year)
            if make_current or not any(y.is_current for y in ctx.years.list()):
                ctx.years.set_current(year.id)
            ctx.log(actor, "year.created", "academic_year", year.id, ec_year=ec_year, terms=len(year.terms))
        return ctx.years.get(year.id)  # type: ignore[return-value]

    def years(self) -> list[AcademicYear]:
        return sorted(self.ctx.years.list(), key=lambda y: y.ec_year, reverse=True)

    def current_year(self) -> AcademicYear | None:
        return next((y for y in self.ctx.years.list() if y.is_current), None)

    def set_current_year(self, actor: Staff, year_id: str) -> AcademicYear:
        require(actor, Permission.SCHOOL_MANAGE)
        with self.ctx.tx.transaction():
            year = self._year(year_id)
            self.ctx.years.set_current(year.id)
            self.ctx.log(actor, "year.set_current", "academic_year", year.id)
        return self._year(year_id)

    def _year(self, year_id: str) -> AcademicYear:
        year = self.ctx.years.get(year_id)
        if year is None:
            raise NotFound("Academic year not found")
        return year

    # -------------------------------------------------------------- subjects

    def create_subject(
        self, actor: Staff, code: str, name_en: str, name_am: str = "", book_ids: tuple[str, ...] = ()
    ) -> Subject:
        require(actor, Permission.SCHOOL_MANAGE)
        subject = Subject(self.ctx.ids.new_id(), code, name_en, name_am, tuple(book_ids))
        with self.ctx.tx.transaction():
            if self.ctx.subjects.by_code(subject.code):
                raise Conflict(f"A subject with code {subject.code} already exists")
            self.ctx.subjects.add(subject)
            self.ctx.log(actor, "subject.created", "subject", subject.id, code=subject.code)
        return subject

    def subjects(self) -> list[Subject]:
        return sorted(self.ctx.subjects.list(), key=lambda s: s.name_en)

    # --------------------------------------------------------------- classes

    def create_class(
        self, actor: Staff, year_id: str, grade: str, name: str, homeroom_staff_id: str | None = None
    ) -> ClassSection:
        require(actor, Permission.SCHOOL_MANAGE)
        section = ClassSection(self.ctx.ids.new_id(), year_id, grade, name, homeroom_staff_id)
        with self.ctx.tx.transaction():
            self._year(year_id)
            if homeroom_staff_id:
                self._active_staff(homeroom_staff_id)
            if self.ctx.classes.find(year_id, section.grade, section.name):
                raise Conflict(f"Class {section.label} already exists in this year")
            self.ctx.classes.add(section)
            self.ctx.log(actor, "class.created", "class_section", section.id, label=section.label)
        return section

    def set_homeroom(self, actor: Staff, class_id: str, staff_id: str | None) -> ClassSection:
        require(actor, Permission.SCHOOL_MANAGE)
        with self.ctx.tx.transaction():
            section = self.class_section(class_id)
            if staff_id:
                self._active_staff(staff_id)
            updated = ClassSection(section.id, section.academic_year_id, section.grade, section.name, staff_id)
            self.ctx.classes.save(updated)
            self.ctx.log(actor, "class.homeroom_set", "class_section", class_id, staff_id=staff_id)
        return updated

    def classes(self, year_id: str) -> list[ClassSection]:
        return sorted(self.ctx.classes.list(year_id), key=lambda c: (grade_order(c.grade), c.name))

    def my_classes(self, actor: Staff, year_id: str) -> list[ClassSection]:
        """The classes this staff member works with (all of them for admins, academic leads,
        and the lab coordinator, who prints sign-in cards for every class)."""
        mine = None if Role.LAB_COORDINATOR in actor.roles else self.ctx.visible_class_ids(actor, year_id)
        return [c for c in self.classes(year_id) if mine is None or c.id in mine]

    def class_section(self, class_id: str) -> ClassSection:
        section = self.ctx.classes.get(class_id)
        if section is None or section.is_group:  # groups are managed by their tutor (tutoring.py)
            raise NotFound("Class not found")
        return section

    def _active_staff(self, staff_id: str) -> Staff:
        staff = self.ctx.staff.get(staff_id)
        if staff is None or not staff.active:
            raise NotFound("Staff member not found")
        return staff


def default_semesters(starts_on: date, ends_on: date) -> list[TermInput]:
    """Two semesters splitting the year in half, the usual Ethiopian pattern."""
    middle = starts_on + timedelta(days=(ends_on - starts_on).days // 2)
    return [
        TermInput("Semester 1", starts_on, middle),
        TermInput("Semester 2", middle + timedelta(days=1), ends_on),
    ]


def ec_date(text: str) -> date:
    """An Ethiopian-calendar ``YYYY-MM-DD`` as a stored (Gregorian) date."""
    return EthiopianDate.parse(text).to_gregorian()
