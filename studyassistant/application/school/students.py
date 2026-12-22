"""Students: roster import, class lists, transfers, sign-in cards and student sign-in.

Import works in two steps that run the same checks: a *preview* that writes
nothing and marks every problem, then a *commit* that saves all rows or none.
Re-importing the same list is safe: a row whose class and roster number
already exist updates that student instead of adding a duplicate.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ...domain.errors import AuthenticationFailed, Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.entities import ClassSection, Staff, grade_order
from ...domain.school.roles import Permission, Role
from ...domain.school.students import (
    TEMPORARY_PASSWORD_LENGTH,
    EnrolledStudent,
    Enrollment,
    EnrollmentStatus,
    Student,
    is_student_id,
    validate_student_password,
)
from .context import SchoolContext, require

MAX_IMPORT_ROWS = 3000
MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 5 * 60
STUDENT_SESSION_SECONDS = 6 * 60 * 60  # a school day in the lab

# Roles that act on every class for the given permission.
_ALL_CLASSES = {Role.ADMIN, Role.ACADEMIC_LEAD}
_CARD_ROLES = _ALL_CLASSES | {Role.LAB_COORDINATOR}


@dataclass(frozen=True)
class RosterRow:
    """One line of an imported class list, as text (validated by the import)."""

    line: int
    roster_no: str
    full_name: str
    sex: str = ""
    class_label: str = ""
    guardian_name: str = ""
    guardian_phone: str = ""


@dataclass
class RowResult:
    line: int
    action: str = ""                      # "create" | "update"
    class_label: str = ""
    roster_no: int | None = None
    full_name: str = ""
    errors: list[str] = field(default_factory=list)


@dataclass
class ImportReport:
    rows: list[RowResult]
    committed: bool = False

    @property
    def ok(self) -> bool:
        return all(not r.errors for r in self.rows)

    @property
    def created(self) -> int:
        return sum(r.action == "create" for r in self.rows if not r.errors)

    @property
    def updated(self) -> int:
        return sum(r.action == "update" for r in self.rows if not r.errors)


@dataclass(frozen=True)
class IssuedCard:
    """A sign-in card: the student's ID and a temporary password, shown once."""

    student: Student
    roster_no: int
    password: str

    @property
    def login_id(self) -> str:
        return self.student.login_id


@dataclass(frozen=True)
class Learner:
    """Who is learning: a class, and the student when they signed in."""

    class_section_id: str
    student_id: str | None = None


class StudentService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ---------------------------------------------------------------- import

    def import_roster(
        self, actor: Staff, rows: list[RosterRow], *, class_id: str | None = None, commit: bool = False
    ) -> ImportReport:
        """Check (and with ``commit``, save) a class list.

        With ``class_id`` every row goes into that class; otherwise each row
        names its class (e.g. "8B") in the current academic year.
        """
        require(actor, Permission.STUDENTS_MANAGE)
        if not rows:
            raise ValidationFailed("The file has no students")
        if len(rows) > MAX_IMPORT_ROWS:
            raise ValidationFailed(f"Import at most {MAX_IMPORT_ROWS} students at a time")
        fixed_class = self.ctx.require_class(actor, Permission.STUDENTS_MANAGE, class_id) if class_id else None
        classes = self._classes_by_label() if fixed_class is None else {}
        allowed: dict[str, bool] = {}

        report = ImportReport([])
        seen: dict[tuple[str, int], int] = {}
        planned: list[tuple[RowResult, Student, ClassSection, EnrolledStudent | None]] = []
        for row in rows:
            result = RowResult(line=row.line)
            report.rows.append(result)
            section = fixed_class or classes.get(_label_key(row.class_label))
            if section is None:
                result.errors.append(
                    f"Unknown class {row.class_label!r}" if row.class_label.strip() else "The class is missing"
                )
            else:
                result.class_label = section.label
                if section.id not in allowed:
                    allowed[section.id] = self._may_manage(actor, section)
                if not allowed[section.id]:
                    result.errors.append(f"You cannot manage students in {section.label}")
            try:
                result.roster_no = int(str(row.roster_no).strip())
                if not 1 <= result.roster_no <= 999:
                    raise ValueError
            except ValueError:
                result.errors.append("The roster number must be a whole number from 1 to 999")
                result.roster_no = None
            try:
                student = Student("", row.full_name, row.sex, row.guardian_name, row.guardian_phone)
                result.full_name = student.full_name
            except ValidationFailed as exc:
                result.errors.append(exc.message)
                student = None
            if section and result.roster_no is not None:
                key = (section.id, result.roster_no)
                if key in seen:
                    result.errors.append(f"Roster number {result.roster_no} is used twice in {section.label} (line {seen[key]})")
                seen.setdefault(key, row.line)
            if result.errors or section is None or student is None:
                continue
            existing = self.ctx.students.by_roster_no(section.id, result.roster_no)
            result.action = "update" if existing else "create"
            planned.append((result, student, section, existing))

        if commit and report.ok:
            with self.ctx.tx.transaction():
                for result, student, section, existing in planned:
                    if existing:
                        self.ctx.students.save(_with_id(student, existing.student.id))
                    else:
                        new = _with_id(student, self.ctx.ids.new_id())
                        self.ctx.students.add(new)
                        self.ctx.students.enroll(Enrollment(
                            self.ctx.ids.new_id(), new.id, section.id, section.academic_year_id, result.roster_no
                        ))
                self.ctx.log(actor, "students.imported", "class_section", class_id or "",
                             created=report.created, updated=report.updated)
            report.committed = True
        return report

    # ----------------------------------------------------------------- lists

    def class_list(self, actor: Staff, class_id: str) -> tuple[ClassSection, list[EnrolledStudent]]:
        """The class's students. Staff who only print cards get names and roster numbers, no guardian details."""
        if actor.can(Permission.INSIGHTS_VIEW) or actor.can(Permission.STUDENTS_MANAGE):
            section = self._class_for(actor, class_id, Permission.INSIGHTS_VIEW, Permission.STUDENTS_MANAGE)
            return section, self.ctx.students.in_class(section.id)
        section = self._class_for(actor, class_id, Permission.STUDENT_CARDS_PRINT, roles=_CARD_ROLES)
        return section, [_without_guardian(e) for e in self.ctx.students.in_class(section.id)]

    def update(self, actor: Staff, student_id: str, changes: dict) -> Student:
        unknown = set(changes) - {"full_name", "sex", "guardian_name", "guardian_phone"}
        if unknown:
            raise ValidationFailed(f"Unknown fields: {', '.join(sorted(unknown))}")
        with self.ctx.tx.transaction():
            student, enrollment = self._current(student_id)
            self.ctx.require_class(actor, Permission.STUDENTS_MANAGE, enrollment.class_section_id)
            values = {**student.__dict__, **changes}
            updated = Student(**values)
            self.ctx.students.save(updated)
            changed = sorted(k for k in changes if getattr(updated, k) != getattr(student, k))
            self.ctx.log(actor, "student.updated", "student", student_id, fields=changed)
        return updated

    def transfer(self, actor: Staff, student_id: str, to_class_id: str) -> Enrollment:
        """Move a student to another class of the same year, keeping their history."""
        with self.ctx.tx.transaction():
            _, current = self._current(student_id)
            self.ctx.require_class(actor, Permission.STUDENTS_MANAGE, current.class_section_id)
            target = self.ctx.require_class(actor, Permission.STUDENTS_MANAGE, to_class_id)
            if target.id == current.class_section_id:
                raise ValidationFailed("The student is already in this class")
            if target.academic_year_id != current.academic_year_id:
                raise ValidationFailed("Transfers stay within one academic year; promotion is a separate step")
            self.ctx.students.end_enrollment(current.id, EnrollmentStatus.TRANSFERRED, self.ctx.clock.now())
            taken = {e.enrollment.roster_no for e in self.ctx.students.in_class(target.id)}
            roster_no = next(n for n in range(1, 1000) if n not in taken)
            moved = Enrollment(self.ctx.ids.new_id(), student_id, target.id, target.academic_year_id, roster_no)
            self.ctx.students.enroll(moved)
            self.ctx.student_sessions.remove_for_student(student_id)
            self.ctx.log(actor, "student.transferred", "student", student_id,
                         from_class=current.class_section_id, to_class=target.id, roster_no=roster_no)
        return moved

    def withdraw(self, actor: Staff, student_id: str) -> None:
        """The student left the school. Their history stays; they can no longer sign in."""
        with self.ctx.tx.transaction():
            _, current = self._current(student_id)
            self.ctx.require_class(actor, Permission.STUDENTS_MANAGE, current.class_section_id)
            self.ctx.students.end_enrollment(current.id, EnrollmentStatus.LEFT, self.ctx.clock.now())
            self.ctx.students.set_password(student_id, None, temporary=True)
            self.ctx.student_sessions.remove_for_student(student_id)
            self.ctx.log(actor, "student.left", "student", student_id)

    # ------------------------------------------------------------ sign-in cards

    def issue_cards(self, actor: Staff, class_id: str, student_ids: list[str] | None = None) -> list[IssuedCard]:
        """Sign-in cards: each student's ID and a new temporary password. Shown once: only hashes are kept.

        Printing a card again resets that student's password (a forgotten or lost
        one stops working); the student chooses their own at the next sign-in.
        """
        section = self._class_for(actor, class_id, Permission.STUDENT_CARDS_PRINT, roles=_CARD_ROLES)
        if section.is_group:
            raise Conflict("Give students from outside a new password from the tutoring group. School students use their school card.")
        enrolled = self.ctx.students.in_class(section.id)
        if student_ids is not None:
            wanted = set(student_ids)
            enrolled = [e for e in enrolled if e.student.id in wanted]
            if len(enrolled) != len(wanted):
                raise NotFound("Some students are not in this class")
        issued = []
        with self.ctx.tx.transaction():
            for e in enrolled:
                password = issue_temporary_password(self.ctx, e.student.id)
                issued.append(IssuedCard(e.student, e.enrollment.roster_no, password))
            self.ctx.log(actor, "students.cards_issued", "class_section", section.id, count=len(issued))
        return issued

    # --------------------------------------------------------------- helpers

    def _classes_by_label(self) -> dict[str, ClassSection]:
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        if year is None:
            raise ValidationFailed("Create the academic year and its classes before importing students")
        return {_label_key(c.label): c for c in self.ctx.classes.list(year.id)}

    def _may_manage(self, actor: Staff, section: ClassSection) -> bool:
        try:
            self.ctx.require_class(actor, Permission.STUDENTS_MANAGE, section.id)
            return True
        except PermissionDenied:
            return False

    def _class_for(self, actor: Staff, class_id: str, *permissions: Permission, roles=_ALL_CLASSES) -> ClassSection:
        """The class, if the actor has any of ``permissions`` for it."""
        if not any(actor.can(p) for p in permissions):
            raise PermissionDenied("You do not have permission to do this")
        section = self.ctx.class_section(class_id)
        if actor.roles & roles and not section.is_group:
            return section
        permission = next(p for p in permissions if actor.can(p))
        return self.ctx.require_class(actor, permission, class_id)

    def _current(self, student_id: str) -> tuple[Student, Enrollment]:
        student = self.ctx.students.get(student_id)
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        enrollment = self.ctx.students.active_enrollment(student_id, year.id) if (student and year) else None
        if student is None or enrollment is None:
            raise NotFound("Student not found in the current year")
        return student, enrollment


class StudentAuthService:
    """Students sign in with their school-issued ID and password, and choose their own password at first."""

    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    def login(self, login_id: str, password: str) -> tuple[str, Student, ClassSection]:
        """A session in the student's class (or, for a student from outside, their first tutoring group)."""
        ctx = self.ctx
        refused = AuthenticationFailed("Wrong student ID or password")
        creds = ctx.students.by_login_id(login_id) if is_student_id(login_id) else None
        now = ctx.clock.now()
        if creds is None or not creds.password_hash:
            raise refused
        if creds.locked_until and creds.locked_until > now:
            raise AuthenticationFailed("Too many wrong passwords. Ask your teacher, or try again in a few minutes.")
        if not ctx.hasher.verify(password or "", creds.password_hash):
            failures = creds.failed_logins + 1
            locked = now + LOCKOUT_SECONDS if failures >= MAX_FAILED_LOGINS else None
            with ctx.tx.transaction():
                ctx.students.record_login_attempt(creds.student.id, success=False, locked_until=locked)
            raise refused
        classes = self.classes_of(creds.student.id)
        if not classes:
            raise AuthenticationFailed("You are not in a class this year. Ask your teacher.")
        with ctx.tx.transaction():
            ctx.students.record_login_attempt(creds.student.id, success=True, locked_until=None)
        return self.start_session(creds.student.id, classes[0]), creds.student, classes[0]

    def must_change_password(self, student_id: str) -> bool:
        creds = self.ctx.students.credentials(student_id)
        return bool(creds and creds.must_change_password)

    def change_password(self, token: str, current: str, new: str) -> None:
        student, _ = self.authenticate(token)
        creds = self.ctx.students.credentials(student.id)
        if creds is None or not creds.password_hash or not self.ctx.hasher.verify(current or "", creds.password_hash):
            raise AuthenticationFailed("Your current password is not right")
        if new == current:
            raise ValidationFailed("Choose a new password, not the one on your card")
        validate_student_password(new, student.login_id)
        with self.ctx.tx.transaction():
            self.ctx.students.set_password(student.id, self.ctx.hasher.hash(new), temporary=False)
            self.ctx.log(None, "student.password_changed", "student", student.id)

    def classes_of(self, student_id: str) -> list[ClassSection]:
        """Where the student learns this year: their school class first, then their tutoring groups."""
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        if year is None:
            return []
        enrollment = self.ctx.students.active_enrollment(student_id, year.id)
        ids = ([enrollment.class_section_id] if enrollment else []) + self.ctx.students.memberships(student_id)
        sections = [self.ctx.classes.get(i) for i in ids]
        return [c for c in sections if c is not None and c.academic_year_id == year.id]

    def switch_class(self, token: str, class_id: str) -> tuple[str, Student, ClassSection]:
        """Move the session to another of the student's classes or groups."""
        student, _ = self.authenticate(token)
        section = next((c for c in self.classes_of(student.id) if c.id == class_id), None)
        if section is None:
            raise NotFound("You are not in this class or group")
        new_token = self.start_session(student.id, section)
        self.logout(token)
        return new_token, student, section

    def start_session(self, student_id: str, section: ClassSection) -> str:
        ctx, now = self.ctx, self.ctx.clock.now()
        token = ctx.tokens.new_token()
        with ctx.tx.transaction():
            ctx.student_sessions.add(ctx.tokens.digest(token), student_id, section.id, now, now + STUDENT_SESSION_SECONDS)
            ctx.activity.start_visit(student_id, section.id, now)
        return token

    def authenticate(self, token: str) -> tuple[Student, ClassSection]:
        found = self.ctx.student_sessions.find(self.ctx.tokens.digest(token), self.ctx.clock.now()) if token else None
        student = self.ctx.students.get(found[0]) if found else None
        if found is None or student is None:
            raise AuthenticationFailed("Please sign in again")
        return student, self.ctx.class_section(found[1])

    def logout(self, token: str) -> None:
        self.ctx.student_sessions.remove(self.ctx.tokens.digest(token))

    def learner(self, token: str = "", class_id: str = "") -> Learner | None:
        """Who is using the student page: a signed-in student, a chosen class, or nobody."""
        if token:
            student, section = self.authenticate(token)
            if self.must_change_password(student.id):
                raise PermissionDenied("Choose your own password first")
            self.ctx.activity.touch_visit(student.id, self.ctx.clock.now())
            return Learner(section.id, student.id)
        if class_id:
            return Learner(self.current_class(class_id).id)
        return None

    def current_classes(self) -> list[ClassSection]:
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        if year is None:
            return []
        return sorted(self.ctx.classes.list(year.id), key=lambda c: (grade_order(c.grade), c.name))

    def current_class(self, class_id: str) -> ClassSection:
        """A school class of this year, for students who use the app without signing in."""
        section = self.ctx.classes.get(class_id)
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        if section is None or year is None or section.academic_year_id != year.id or section.is_group:
            raise NotFound("Class not found")
        return section



def issue_temporary_password(ctx: SchoolContext, student_id: str) -> str:
    """A new temporary password (call inside a transaction). Ends the student's sessions."""
    password = ctx.tokens.new_password(TEMPORARY_PASSWORD_LENGTH)
    ctx.students.set_password(student_id, ctx.hasher.hash(password), temporary=True)
    ctx.student_sessions.remove_for_student(student_id)
    return password


def _label_key(label: str) -> str:
    return "".join((label or "").split()).upper().removeprefix("GRADE")


def _without_guardian(e: EnrolledStudent) -> EnrolledStudent:
    s = e.student
    return EnrolledStudent(Student(s.id, s.full_name, s.sex, has_password=s.has_password, login_id=s.login_id), e.enrollment)


def _with_id(student: Student, student_id: str) -> Student:
    return Student(student_id, student.full_name, student.sex, student.guardian_name, student.guardian_phone)
