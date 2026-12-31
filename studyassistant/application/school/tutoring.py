"""Tutoring groups: a teacher's own groups next to the classes the school gives them.

A group is a class section of kind ``tutoring`` owned by one teacher. Class
work, quizzes, live quizzes and student sign-in work for it unchanged; marks,
report cards, attendance totals and the school's lists leave it out.

Members are either students of this school, who sign in with their own ID
and then join with the group's code, or *guest learners* the tutor adds (they get an ID and a temporary password), who are not
the school's students and are never shown with them. Only the tutor sees
inside a group; the director sees that it exists and how many are in it.

See docs/requirements/teacher_and_tutoring.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent, Student
from .context import SchoolContext, require
from .students import IssuedCard, StudentAuthService, issue_temporary_password

MAX_GROUPS_PER_TUTOR = 20
MAX_MEMBERS = 60
CODE_DIGITS = 6


@dataclass(frozen=True)
class Member:
    entry: EnrolledStudent
    guest: bool              # a guest learner, not a student of this school
    school_class: str = ""   # a school student's class, e.g. "8A"


@dataclass(frozen=True)
class GroupSummary:
    group: ClassSection
    tutor: str
    members: int
    guests: int


class TutoringService:
    def __init__(self, ctx: SchoolContext, auth: StudentAuthService) -> None:
        self.ctx = ctx
        self.auth = auth

    # ---------------------------------------------------------------- tutor

    def my_groups(self, actor: Staff) -> list[ClassSection]:
        year = self._year()
        if year is None or not actor.can(Permission.UNITS_MANAGE):
            return []
        return sorted(self.ctx.classes.groups(year, owner_staff_id=actor.id), key=lambda g: g.title.lower())

    def size(self, group: ClassSection) -> int:
        return self.ctx.students.count_in_class(group.id)

    def create(self, actor: Staff, title: str, grade: str) -> ClassSection:
        require(actor, Permission.UNITS_MANAGE)
        self._allowed()
        year = self._year()
        if year is None:
            raise ValidationFailed("The school has no current academic year yet")
        if len(self.ctx.classes.groups(year, owner_staff_id=actor.id)) >= MAX_GROUPS_PER_TUTOR:
            raise Conflict(f"You can have at most {MAX_GROUPS_PER_TUTOR} groups")
        taken = self.ctx.classes.group_names(year)
        name = next(f"G{n}" for n in range(1, 1000) if f"G{n}" not in taken)
        group = ClassSection(self.ctx.ids.new_id(), year, grade, name, kind="tutoring",
                             owner_staff_id=actor.id, title=title, join_code=self._new_code())
        with self.ctx.tx.transaction():
            self.ctx.classes.add(group)
            self.ctx.log(actor, "tutoring.group_created", "class_section", group.id, title=group.title)
        return group

    def rename(self, actor: Staff, group_id: str, title: str) -> ClassSection:
        group = self._own(actor, group_id)
        renamed = ClassSection(group.id, group.academic_year_id, group.grade, group.name, kind=group.kind,
                               owner_staff_id=group.owner_staff_id, title=title, join_code=group.join_code)
        self.ctx.classes.save(renamed)
        return renamed

    def new_code(self, actor: Staff, group_id: str) -> ClassSection:
        """A fresh join code: the old one stops working. Members stay."""
        group = self._own(actor, group_id)
        changed = ClassSection(group.id, group.academic_year_id, group.grade, group.name, kind=group.kind,
                               owner_staff_id=group.owner_staff_id, title=group.title, join_code=self._new_code())
        with self.ctx.tx.transaction():
            self.ctx.classes.save(changed)
            self.ctx.log(actor, "tutoring.code_changed", "class_section", group.id)
        return changed

    def delete(self, actor: Staff, group_id: str) -> None:
        group = self._own(actor, group_id)
        members = self.ctx.students.in_class(group.id)
        with self.ctx.tx.transaction():
            self.ctx.classes.remove(group.id)
            for m in members:
                self.ctx.students.remove_guest_if_alone(m.student.id)
            self.ctx.log(actor, "tutoring.group_deleted", "class_section", group.id, title=group.title)

    def members(self, actor: Staff, group_id: str) -> tuple[ClassSection, list[Member]]:
        group = self._own(actor, group_id)
        return group, [self._member(e, group) for e in self.ctx.students.in_class(group.id)]

    def add_guest(self, actor: Staff, group_id: str, full_name: str, guardian_phone: str = "") -> IssuedCard:
        """A learner from outside the school. Their ID and temporary password are shown once, for the tutor to hand over."""
        group = self._own(actor, group_id)
        self._room_for_one_more(group)
        student = Student(self.ctx.ids.new_id(), full_name, guardian_phone=guardian_phone)
        with self.ctx.tx.transaction():
            self.ctx.students.add_guest(student, actor.id)
            password = issue_temporary_password(self.ctx, student.id)
            self.ctx.students.add_member(group.id, student.id, self.ctx.clock.now())
            self.ctx.log(actor, "tutoring.guest_added", "class_section", group.id, student_id=student.id)
        entry = self._entry(group, student.id)
        return IssuedCard(entry.student, entry.enrollment.roster_no, password)

    def new_guest_password(self, actor: Staff, group_id: str, student_id: str) -> IssuedCard:
        """A new temporary password for a student from outside. School students get theirs from the school."""
        group = self._own(actor, group_id)
        entry = self._entry(group, student_id)
        if self.ctx.students.guest_of(student_id) != actor.id:
            raise PermissionDenied("This student signs in with their school card. Ask their homeroom teacher for a new one.")
        with self.ctx.tx.transaction():
            password = issue_temporary_password(self.ctx, student_id)
            self.ctx.log(actor, "tutoring.guest_password", "class_section", group.id, student_id=student_id)
        return IssuedCard(entry.student, entry.enrollment.roster_no, password)

    def remove_member(self, actor: Staff, group_id: str, student_id: str) -> None:
        group = self._own(actor, group_id)
        self._entry(group, student_id)
        with self.ctx.tx.transaction():
            self.ctx.students.remove_member(group.id, student_id)
            self.ctx.students.remove_guest_if_alone(student_id)
            self.ctx.log(actor, "tutoring.member_removed", "class_section", group.id, student_id=student_id)

    # ------------------------------------------------------------- director

    def all_groups(self, actor: Staff) -> list[GroupSummary]:
        """Every group with its tutor and size: that they exist, not what happens in them."""
        require(actor, Permission.SCHOOL_MANAGE)
        year = self._year()
        if year is None:
            return []
        names = {s.id: s.full_name for s in self.ctx.staff.list()}
        out = []
        for g in self.ctx.classes.groups(year):
            entries = self.ctx.students.in_class(g.id)
            guests = sum(1 for e in entries if self.ctx.students.guest_of(e.student.id))
            out.append(GroupSummary(g, names.get(g.owner_staff_id or "", ""), len(entries), guests))
        return sorted(out, key=lambda s: (s.tutor.lower(), s.group.title.lower()))

    # -------------------------------------------------------------- student

    def find(self, code: str) -> tuple[ClassSection, str]:
        """The group a join code belongs to, and its tutor's name."""
        self._allowed()
        group = self.ctx.classes.by_code((code or "").strip())
        if group is None or group.academic_year_id != self._year():
            raise NotFound("No group has this code. Check it with your tutor.")
        tutor = self.ctx.staff.get(group.owner_staff_id or "")
        return group, tutor.full_name if tutor else ""

    def join(self, token: str, code: str) -> tuple[str, Student, ClassSection]:
        """A signed-in student joins a group with its code. The session moves into the group."""
        student, _ = self.auth.authenticate(token)
        if self.auth.must_change_password(student.id):
            raise PermissionDenied("Choose your own password first")
        group, _ = self.find(code)
        already = any(e.student.id == student.id for e in self.ctx.students.in_class(group.id))
        if not already:
            enrollment = self.ctx.students.active_enrollment(student.id, group.academic_year_id)
            school_class = self.ctx.classes.get(enrollment.class_section_id) if enrollment else None
            if school_class is not None and not self._may_join(group, school_class):
                raise PermissionDenied("Your own teacher's group is for other students. Ask your teacher.")
            self._room_for_one_more(group)
            with self.ctx.tx.transaction():
                self.ctx.students.add_member(group.id, student.id, self.ctx.clock.now())
                self.ctx.log(None, "tutoring.joined", "class_section", group.id, student_id=student.id)
        new_token = self.auth.start_session(student.id, group)
        self.auth.logout(token)
        return new_token, student, group

    # --------------------------------------------------------------- helpers

    def _may_join(self, group: ClassSection, school_class: ClassSection) -> bool:
        """Unless the school allows it, a teacher's group is not for students they already teach."""
        school = self.ctx.schools.get()
        if school is not None and school.tutoring_own_students:
            return True
        tutor = group.owner_staff_id
        teaches = bool(self.ctx.teaching.list(staff_id=tutor, class_section_id=school_class.id))
        return not (teaches or school_class.homeroom_staff_id == tutor)

    def _member(self, entry: EnrolledStudent, group: ClassSection) -> Member:
        if self.ctx.students.guest_of(entry.student.id):
            return Member(entry, guest=True)
        enrollment = self.ctx.students.active_enrollment(entry.student.id, group.academic_year_id)
        section = self.ctx.classes.get(enrollment.class_section_id) if enrollment else None
        return Member(entry, guest=False, school_class=section.label if section else "")

    def _entry(self, group: ClassSection, student_id: str) -> EnrolledStudent:
        entry = next((e for e in self.ctx.students.in_class(group.id) if e.student.id == student_id), None)
        if entry is None:
            raise NotFound("This student is not in the group")
        return entry

    def _room_for_one_more(self, group: ClassSection) -> None:
        if self.ctx.students.count_in_class(group.id) >= MAX_MEMBERS:
            raise Conflict(f"A group can have at most {MAX_MEMBERS} students")

    def _own(self, actor: Staff, group_id: str) -> ClassSection:
        group = self.ctx.require_class(actor, Permission.UNITS_MANAGE, group_id)
        if not group.is_group:
            raise NotFound("Tutoring group not found")
        return group

    def _allowed(self) -> None:
        school = self.ctx.schools.get()
        if school is None or not school.tutoring_allowed:
            raise Conflict("Tutoring groups are turned off at this school")

    def _year(self) -> str | None:
        return next((y.id for y in self.ctx.years.list() if y.is_current), None)

    def _new_code(self) -> str:
        for _ in range(50):
            code = self.ctx.tokens.new_pin(CODE_DIGITS)
            if code[0] != "0" and self.ctx.classes.by_code(code) is None:
                return code
        raise Conflict("Could not make a join code. Please try again.")
