"""The daily register: marks, per-student totals and absence risk.

Risk levels follow the tiers attendance dashboards commonly use: under 5% of
school days missed is fine, 5-9% is an early sign, 10-14% is close to chronic
absence and 15% or more is chronic. Excused days count as missed: the child
still missed the lesson.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from ..errors import ValidationFailed

MIN_DAYS = 5       # fewer days taken say little about a student
MAX_NOTE = 120


class Mark(StrEnum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"          # came, but late: counts as present
    EXCUSED = "excused"    # absent with a reason (illness, family)


class Risk(StrEnum):
    OK = "ok"
    EARLY = "early"
    APPROACHING = "approaching"
    CHRONIC = "chronic"


@dataclass(frozen=True)
class Entry:
    mark: Mark
    note: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "mark", Mark(self.mark))
        note = " ".join((self.note or "").split())
        if len(note) > MAX_NOTE:
            raise ValidationFailed(f"A note can have at most {MAX_NOTE} characters")
        object.__setattr__(self, "note", note)


@dataclass(frozen=True)
class Summary:
    days: int = 0
    absent: int = 0
    late: int = 0
    excused: int = 0

    @property
    def missed(self) -> int:
        return self.absent + self.excused

    @property
    def missed_percent(self) -> float | None:
        return round(100.0 * self.missed / self.days, 1) if self.days else None

    @property
    def risk(self) -> Risk | None:
        if self.days < MIN_DAYS:
            return None
        share = self.missed / self.days
        if share >= 0.15:
            return Risk.CHRONIC
        if share >= 0.10:
            return Risk.APPROACHING
        if share >= 0.05:
            return Risk.EARLY
        return Risk.OK


def check_day(day: date, today: date, starts: date, ends: date) -> None:
    if day > today:
        raise ValidationFailed("The register cannot be taken for a day that has not come yet")
    if not starts <= day <= ends:
        raise ValidationFailed("That day is outside the academic year")
    if day.weekday() == 6:
        raise ValidationFailed("That day is a Sunday")
