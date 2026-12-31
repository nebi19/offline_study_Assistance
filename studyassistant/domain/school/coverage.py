"""Syllabus coverage: which textbook sections a class was taught, against a plan.

The plan needs no setup: the grade's sections are spread evenly over the
school days of the year's terms. A unit can be given its own finish date;
the sections before and after it are then spread over the days on each side.

A class is behind or ahead by *time*, not by a number of sections: how many
school days ago the plan reached the next section, or how many days it still
needs to reach the last one taught. That stays fair when units differ in pace.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from ..calendar import EthiopianDate
from ..errors import ValidationFailed
from .entities import AcademicYear
from .learning import CatalogUnit

DAYS_PER_WEEK = 5           # Monday to Friday
ON_TRACK_WEEKS = 1.0        # up to this far from the plan, either way, is on track


class Status(StrEnum):
    NOT_STARTED = "not_started"     # nothing marked: we cannot tell, so we do not say "behind"
    BEHIND = "behind"
    ON_TRACK = "on_track"
    AHEAD = "ahead"


@dataclass(frozen=True)
class Taught:
    """A section marked as taught."""

    taught_on: date
    marked_by: str
    marked_at: float


@dataclass(frozen=True)
class Progress:
    total: int
    taught: int
    expected: int
    weeks: float = 0.0      # school weeks from the plan: negative is behind, positive ahead

    @property
    def status(self) -> Status:
        if not self.taught:
            return Status.NOT_STARTED
        if self.weeks < -ON_TRACK_WEEKS:
            return Status.BEHIND
        return Status.AHEAD if self.weeks > ON_TRACK_WEEKS else Status.ON_TRACK

    @property
    def percent(self) -> int:
        return round(100 * self.taught / self.total) if self.total else 0

    @property
    def expected_percent(self) -> int:
        return round(100 * self.expected / self.total) if self.total else 0


@dataclass(frozen=True)
class SyllabusPlan:
    days: tuple[date, ...]              # the year's school days
    due: tuple[int, ...]                # per section in teaching order: the school day (1, 2, ...) it is finished by
    dated_units: frozenset[str]         # units whose own finish date is used

    def due_on(self, position: int) -> date:
        """The planned finish day of a section, by its position (0, 1, ...) in teaching order."""
        return self.days[self.due[position] - 1]

    def progress(self, taught: int, today: date) -> Progress:
        day = bisect_right(self.days, today)
        expected = bisect_right(self.due, day)
        apart = 0
        if taught < expected:
            apart = self.due[taught] - day
        elif taught > expected:
            apart = self.due[taught - 1] - day
        return Progress(len(self.due), taught, expected, apart / DAYS_PER_WEEK)


def school_days(year: AcademicYear) -> tuple[date, ...]:
    """Monday to Friday in every term; in the whole year if it has no terms."""
    periods = [(t.starts_on, t.ends_on) for t in sorted(year.terms, key=lambda t: t.sequence)] or [
        (year.starts_on, year.ends_on)]
    days = tuple(day for low, high in periods for n in range((high - low).days + 1)
                 if (day := low + timedelta(days=n)).weekday() < DAYS_PER_WEEK)
    return days or (year.ends_on,)


def build_plan(units: Sequence[CatalogUnit], days: tuple[date, ...], finish: Mapping[str, date]) -> SyllabusPlan:
    """Spread the sections of ``units`` (in teaching order) over ``days``.

    A finish date that no longer comes after the one before it (possible when a
    hidden unit is shown again) is left out rather than breaking the plan.
    """
    due: list[int] = []
    dated: set[str] = set()
    start = waiting = 0             # days used so far; sections not yet given a day
    for unit in units:
        waiting += len(unit.sections)
        stop = bisect_right(days, finish[unit.id]) if unit.id in finish else 0
        if stop > start:
            dated.add(unit.id)
        elif unit is units[-1]:
            stop = len(days)
        else:
            continue
        due += _spread(waiting, start, stop)
        start, waiting = stop, 0
    return SyllabusPlan(days, tuple(due), frozenset(dated))


def _spread(sections: int, start: int, stop: int) -> list[int]:
    """The day each section is finished by, evenly from day ``start`` (used) to day ``stop``."""
    span = stop - start
    return [start + -(-n * span // sections) for n in range(1, sections + 1)]


def check_finish_date(units: Sequence[CatalogUnit], days: tuple[date, ...], finish: Mapping[str, date],
                      unit: CatalogUnit, day: date) -> None:
    """Units are finished in textbook order, each with at least one school day of its own."""
    if not days[0] <= day <= days[-1]:
        raise ValidationFailed(f"Choose a day in the school year, from {_label(days[0])} to {_label(days[-1])}")
    position = [u.id for u in units].index(unit.id)
    reached = bisect_right(days, day)
    before = next((u for u in reversed(units[:position]) if u.id in finish), None)
    after = next((u for u in units[position + 1:] if u.id in finish), None)
    if before and reached <= bisect_right(days, finish[before.id]):
        raise ValidationFailed(f"Unit {unit.number} must finish after Unit {before.number}, which is planned to "
                               f"finish on {_label(finish[before.id])}. Choose a later day, or change Unit {before.number} first.")
    if after and reached >= bisect_right(days, finish[after.id]):
        raise ValidationFailed(f"Unit {unit.number} must finish before Unit {after.number}, which is planned to "
                               f"finish on {_label(finish[after.id])}. Choose an earlier day, or change Unit {after.number} first.")
    if position < len(units) - 1 and reached == len(days):
        raise ValidationFailed("Choose an earlier day: the units after this one also need time")


def check_taught_date(day: date, today: date, year: AcademicYear) -> None:
    if day > today:
        raise ValidationFailed("Choose today or an earlier day: that day has not come yet")
    if not year.starts_on <= day <= year.ends_on:
        raise ValidationFailed("That day is outside the class's school year")


def _label(day: date) -> str:
    return EthiopianDate.from_gregorian(day).label("en")
