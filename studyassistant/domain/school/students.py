"""Students and their enrolment in a class. Minimal personal data by design."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from ..errors import ValidationFailed

_SEX = {"f": "F", "female": "F", "ሴ": "F", "ሴት": "F", "m": "M", "male": "M", "ወ": "M", "ወንድ": "M", "": ""}


class Sex(StrEnum):
    FEMALE = "F"
    MALE = "M"
    UNKNOWN = ""


class EnrollmentStatus(StrEnum):
    ACTIVE = "active"
    TRANSFERRED = "transferred"  # moved to another class in the same year
    LEFT = "left"                # left the school


def parse_sex(value: str) -> Sex:
    key = (value or "").strip().lower()
    if key not in _SEX:
        raise ValidationFailed("Sex must be F or M (or left empty)")
    return Sex(_SEX[key])


def normalise_phone(value: str) -> str:
    """Store phones one way: Ethiopian numbers as 09xxxxxxxx / 07xxxxxxxx, others as given digits."""
    phone = re.sub(r"[\s\-().]", "", value or "")
    if not phone:
        return ""
    if phone.startswith("+251"):
        phone = "0" + phone[4:]
    elif phone.startswith("251") and len(phone) == 12:
        phone = "0" + phone[3:]
    if not re.fullmatch(r"\+?\d{9,15}", phone):
        raise ValidationFailed("Guardian phone must be 9-15 digits, e.g. 0911 234567")
    return phone


@dataclass(frozen=True)
class Student:
    id: str
    full_name: str
    sex: Sex = Sex.UNKNOWN
    guardian_name: str = ""
    guardian_phone: str = ""
    has_password: bool = False
    login_id: str = ""           # the school-issued student ID, e.g. 100042

    def __post_init__(self) -> None:
        name = " ".join((self.full_name or "").split())
        if len(name) < 2:
            raise ValidationFailed("Student name is required")
        if len(name) > 100:
            raise ValidationFailed("Student name must be at most 100 characters")
        object.__setattr__(self, "full_name", name)
        object.__setattr__(self, "sex", parse_sex(self.sex))
        object.__setattr__(self, "guardian_name", " ".join((self.guardian_name or "").split())[:100])
        object.__setattr__(self, "guardian_phone", normalise_phone(self.guardian_phone))


@dataclass(frozen=True)
class Enrollment:
    id: str
    student_id: str
    class_section_id: str
    academic_year_id: str
    roster_no: int
    status: EnrollmentStatus = EnrollmentStatus.ACTIVE

    def __post_init__(self) -> None:
        if not 1 <= int(self.roster_no) <= 999:
            raise ValidationFailed("Roster number must be between 1 and 999")
        object.__setattr__(self, "status", EnrollmentStatus(self.status))


@dataclass(frozen=True)
class EnrolledStudent:
    """A student as listed in one class."""

    student: Student
    enrollment: Enrollment


# Students sign in with a school-issued ID (6 digits, so it can never be a staff
# username, which must contain a letter) and a password. The school gives a
# temporary password on a card; the student chooses their own at first sign-in.
# Lock-out after repeated failures (application layer) keeps guessing slow.
STUDENT_ID = re.compile(r"^\d{6}$")
MIN_STUDENT_PASSWORD = 6
MAX_STUDENT_PASSWORD = 64
TEMPORARY_PASSWORD_LENGTH = 6


def is_student_id(text: str) -> bool:
    return bool(STUDENT_ID.match((text or "").strip()))


def validate_student_password(password: str, login_id: str = "") -> str:
    if not MIN_STUDENT_PASSWORD <= len(password or "") <= MAX_STUDENT_PASSWORD:
        raise ValidationFailed(f"The password must be {MIN_STUDENT_PASSWORD}-{MAX_STUDENT_PASSWORD} characters")
    if password == login_id or len(set(password)) < 3:
        raise ValidationFailed("Choose a password that is harder to guess")
    return password
