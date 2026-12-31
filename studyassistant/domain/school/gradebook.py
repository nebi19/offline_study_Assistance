"""Gradebook rules: assessment plans, marks and totals."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum

from ..errors import ValidationFailed

MAX_COMPONENTS = 12


class SheetStatus(StrEnum):
    OPEN = "open"            # the teacher enters marks
    SUBMITTED = "submitted"  # finished by the teacher, waiting for the academic lead
    LOCKED = "locked"        # final


class MarkSource(StrEnum):
    MANUAL = "manual"
    QUIZ = "quiz"  # filled in from quizzes taken in the app


@dataclass(frozen=True)
class Cell:
    """A student's mark for one component."""

    score: float
    source: MarkSource


@dataclass(frozen=True)
class Component:
    """One part of a subject's assessment, e.g. "Mid test", worth 25% and marked out of 50."""

    id: str
    name: str
    weight: float
    max_mark: float

    def __post_init__(self) -> None:
        name = " ".join((self.name or "").split())
        if not 1 <= len(name) <= 40:
            raise ValidationFailed("Give each assessment a name (at most 40 characters)")
        object.__setattr__(self, "name", name)
        if not (math.isfinite(self.weight) and 0 < self.weight <= 100):
            raise ValidationFailed(f"The weight of {name} must be more than 0 and at most 100")
        if not (math.isfinite(self.max_mark) and 0 < self.max_mark <= 1000):
            raise ValidationFailed(f"The highest mark of {name} must be between 1 and 1000")


def check_plan(components: list[Component]) -> None:
    if not components:
        raise ValidationFailed("Add at least one assessment")
    if len(components) > MAX_COMPONENTS:
        raise ValidationFailed(f"At most {MAX_COMPONENTS} assessments")
    if len({c.name.casefold() for c in components}) != len(components):
        raise ValidationFailed("Two assessments have the same name")
    total = sum(c.weight for c in components)
    if abs(total - 100) > 0.01:
        raise ValidationFailed(f"The weights must add up to 100%, not {number(total)}%")


def parse_mark(text: str | None, component: Component) -> float | None:
    """A typed mark, or None for an empty cell."""
    text = str(text or "").strip().replace(",", ".")
    if not text:
        return None
    try:
        mark = float(text)
    except ValueError:
        raise ValidationFailed(f"{component.name}: {text!r} is not a number") from None
    if not math.isfinite(mark) or mark < 0:
        raise ValidationFailed(f"{component.name}: a mark cannot be below 0")
    if mark > component.max_mark:
        raise ValidationFailed(f"{component.name}: {number(mark)} is above the highest mark, {number(component.max_mark)}")
    return round(mark, 2)


def total(components: list[Component], scores: dict[str, float]) -> float | None:
    """Out of 100, from the marks entered so far (None if there are none)."""
    entered = [c for c in components if c.id in scores]
    if not entered:
        return None
    return round(sum(scores[c.id] / c.max_mark * c.weight for c in entered), 2)


def number(value: float) -> str:
    return f"{value:g}"
