"""School entities and their rules. Pure Python: no database, no web framework.

Each entity validates itself when created or changed, so invalid data is
rejected the same way whether it comes from the web page, an import or a test.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import date
from enum import StrEnum

from ..calendar import EthiopianDate
from ..errors import ValidationFailed
from .roles import Permission, Role, permissions_for


class SchoolType(StrEnum):
    GOVERNMENT = "government"
    PRIVATE = "private"
    COMMUNITY = "community"
    FAITH_BASED = "faith_based"
    TUTOR = "tutor"            # a private tutor or study group running its own copy (no ministry details)


class StudentMode(StrEnum):
    ANONYMOUS = "anonymous"    # students choose their class only (default)
    SIGNED_IN = "signed_in"    # students sign in; needs guardian consent


# Grade levels of the Ethiopian 6-2-4 structure, with kindergarten, in order.
GRADE_LEVELS: tuple[str, ...] = ("KG1", "KG2", "KG3", *(str(n) for n in range(1, 13)))


def grade_order(grade: str) -> int:
    return GRADE_LEVELS.index(grade)


def _text(value: str, name: str, *, max_len: int = 120, required: bool = True) -> str:
    value = " ".join((value or "").split())
    if required and not value:
        raise ValidationFailed(f"{name} is required")
    if len(value) > max_len:
        raise ValidationFailed(f"{name} must be at most {max_len} characters")
    return value


# ----------------------------------------------------------------- school


@dataclass(frozen=True)
class School:
    id: str
    name_en: str
    school_type: SchoolType
    name_am: str = ""
    national_id: str = ""
    region: str = ""
    zone: str = ""
    woreda: str = ""
    phone: str = ""
    student_mode: StudentMode = StudentMode.ANONYMOUS
    show_question_text: bool = True
    retention_years: int = 2
    tutoring_allowed: bool = False         # teachers may run their own tutoring groups
    tutoring_own_students: bool = False    # ... with students from classes they teach
    teachers_approve_questions: bool = False   # not only academic leads approve questions for the bank

    def __post_init__(self) -> None:
        object.__setattr__(self, "name_en", _text(self.name_en, "School name"))
        object.__setattr__(self, "name_am", _text(self.name_am, "Amharic name", required=False))
        for name in ("national_id", "region", "zone", "woreda", "phone"):
            object.__setattr__(self, name, _text(getattr(self, name), name, max_len=80, required=False))
        object.__setattr__(self, "school_type", SchoolType(self.school_type))
        object.__setattr__(self, "student_mode", StudentMode(self.student_mode))
        if not 1 <= self.retention_years <= 20:
            raise ValidationFailed("Retention must be between 1 and 20 years")

    def updated(self, **changes: object) -> School:
        return replace(self, **changes)


# ------------------------------------------------------- academic structure


@dataclass(frozen=True)
class Term:
    id: str
    academic_year_id: str
    sequence: int
    name: str
    starts_on: date
    ends_on: date
    locked: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _text(self.name, "Term name", max_len=40))
        if self.starts_on >= self.ends_on:
            raise ValidationFailed(f"{self.name} must start before it ends")


@dataclass(frozen=True)
class AcademicYear:
    """A school year, named by its Ethiopian year (e.g. 2019 E.C.)."""

    id: str
    ec_year: int
    starts_on: date
    ends_on: date
    is_current: bool = False
    terms: tuple[Term, ...] = ()

    def __post_init__(self) -> None:
        if self.starts_on >= self.ends_on:
            raise ValidationFailed("The year must start before it ends")
        if (self.ends_on - self.starts_on).days > 400:
            raise ValidationFailed("An academic year cannot be longer than about one year")
        if EthiopianDate.from_gregorian(self.starts_on).year != self.ec_year:
            raise ValidationFailed(f"Academic year {self.ec_year} E.C. must start in {self.ec_year} E.C.")
        previous_end = None
        for term in sorted(self.terms, key=lambda t: t.sequence):
            if term.starts_on < self.starts_on or term.ends_on > self.ends_on:
                raise ValidationFailed(f"{term.name} must lie within the academic year")
            if previous_end and term.starts_on <= previous_end:
                raise ValidationFailed(f"{term.name} overlaps the term before it")
            previous_end = term.ends_on
        if [t.sequence for t in sorted(self.terms, key=lambda t: t.sequence)] != list(range(1, len(self.terms) + 1)):
            raise ValidationFailed("Terms must be numbered 1, 2, ...")

    @property
    def label(self) -> str:
        return f"{self.ec_year} E.C."


@dataclass(frozen=True)
class Subject:
    id: str
    code: str
    name_en: str
    name_am: str = ""
    book_ids: tuple[str, ...] = ()  # textbooks in books.json that give this subject AI content
    active: bool = True

    def __post_init__(self) -> None:
        code = (self.code or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]{2,12}", code):
            raise ValidationFailed("Subject code must be 2-12 letters or digits, e.g. MATH")
        object.__setattr__(self, "code", code)
        object.__setattr__(self, "name_en", _text(self.name_en, "Subject name", max_len=60))
        object.__setattr__(self, "name_am", _text(self.name_am, "Amharic name", max_len=60, required=False))


@dataclass(frozen=True)
class ClassSection:
    """A class of students in one grade for one year, e.g. Grade 8, section B."""

    id: str
    academic_year_id: str
    grade: str
    name: str
    homeroom_staff_id: str | None = None
    # A teacher's tutoring group rather than a school class (see application/school/tutoring.py).
    kind: str = "class"                 # class | tutoring
    owner_staff_id: str | None = None   # the tutor, for a group
    title: str = ""                     # a group's own name, e.g. "Saturday maths"
    join_code: str | None = None        # students type it to find the group

    def __post_init__(self) -> None:
        if self.kind not in ("class", "tutoring"):
            raise ValidationFailed("Unknown kind of class")
        if self.kind == "tutoring":
            title = " ".join((self.title or "").split())
            if not 2 <= len(title) <= 60:
                raise ValidationFailed("A group's name must be 2-60 characters")
            object.__setattr__(self, "title", title)
        grade = str(self.grade).strip().upper()
        if grade not in GRADE_LEVELS:
            raise ValidationFailed(f"Grade must be one of {', '.join(GRADE_LEVELS)}")
        object.__setattr__(self, "grade", grade)
        name = (self.name or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{1,4}", name):
            raise ValidationFailed("Section name must be 1-4 letters or digits, e.g. A")
        object.__setattr__(self, "name", name)

    @property
    def is_group(self) -> bool:
        return self.kind == "tutoring"

    @property
    def label(self) -> str:
        return self.title if self.is_group else f"{self.grade}{self.name}"


# ------------------------------------------------------------------- staff

USERNAME = re.compile(r"^[a-z0-9][a-z0-9._-]{2,31}$")
MIN_PASSWORD = 8


def validate_password(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise ValidationFailed(f"Password must be at least {MIN_PASSWORD} characters")
    if len(password) > 128:
        raise ValidationFailed("Password is too long")


@dataclass(frozen=True)
class Staff:
    id: str
    full_name: str
    username: str
    roles: frozenset[Role] = field(default_factory=frozenset)
    active: bool = True
    must_change_password: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "full_name", _text(self.full_name, "Full name", max_len=100))
        username = (self.username or "").strip().lower()
        if not USERNAME.match(username) or not any(c.isalpha() for c in username):
            # At least one letter: 6-digit names are student IDs on the shared sign-in page.
            raise ValidationFailed("Username must be 3-32 characters with at least one letter: letters, digits, '.', '_' or '-'")
        object.__setattr__(self, "username", username)
        object.__setattr__(self, "roles", frozenset(Role(r) for r in self.roles))

    @property
    def permissions(self) -> frozenset[Permission]:
        return permissions_for(self.roles) if self.active else frozenset()

    def can(self, permission: Permission) -> bool:
        return permission in self.permissions


@dataclass(frozen=True)
class TeachingAssignment:
    id: str
    staff_id: str
    class_section_id: str
    subject_id: str
