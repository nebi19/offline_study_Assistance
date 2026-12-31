"""Smart review: missed questions come back after some days, until they are known.

A missed question is due the next day. Answered right when it is due, it comes
back later each time (after 3 days, then 7) and is then learned. Answered wrong,
it starts again. Right answers before it is due change nothing: remembering an
answer from minutes ago is not yet knowing it.

Each day's set is short and mixes units, which helps more than one topic at a time.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from enum import StrEnum

WAIT_DAYS = (1, 3, 7)       # before each time it comes back
DAILY = 10                  # questions in one day's set


class CardKind(StrEnum):
    EXERCISE = "exercise"   # a textbook exercise, checked like in the lesson
    QUESTION = "question"   # four options, from a quiz, contest, live quiz or problem of the day


@dataclass(frozen=True)
class Answered:
    """One recorded answer of a student, wherever it was given."""

    kind: CardKind
    key: str
    unit_id: str
    section_id: str | None
    correct: bool
    at: float
    content: dict           # the question, to show it again; may be empty when it was right


@dataclass(frozen=True)
class Card:
    id: str
    student_id: str
    kind: CardKind
    key: str
    unit_id: str
    section_id: str | None
    content: dict
    step: int
    due_on: date | None     # None: learned
    answered_at: float

    @property
    def learned(self) -> bool:
        return self.due_on is None

    def is_due(self, today: date) -> bool:
        return self.due_on is not None and self.due_on <= today

    def after(self, correct: bool, day: date, at: float) -> Card:
        """The card once it was answered on ``day``."""
        if not correct:
            return replace(self, step=0, due_on=day + timedelta(days=WAIT_DAYS[0]), answered_at=at)
        if not self.is_due(day):
            return replace(self, answered_at=at)
        step = self.step + 1
        due = day + timedelta(days=WAIT_DAYS[step]) if step < len(WAIT_DAYS) else None
        return replace(self, step=step, due_on=due, answered_at=at)


def question_key(question: str, options: Sequence[str]) -> str:
    """The same question with its options in another order is the same question."""
    parts = [question, *sorted(options)]
    return hashlib.sha1("\n".join(" ".join(p.split()) for p in parts).encode()).hexdigest()


def todays_set(cards: Sequence[Card], today: date, limit: int = DAILY) -> list[Card]:
    """The cards due longest, taking the units in turn."""
    by_unit: dict[str, list[Card]] = {}
    for c in sorted((c for c in cards if c.is_due(today)), key=lambda c: (c.due_on, c.answered_at, c.id)):
        by_unit.setdefault(c.unit_id, []).append(c)
    out: list[Card] = []
    while by_unit and len(out) < limit:
        for unit_id in list(by_unit):
            out.append(by_unit[unit_id].pop(0))
            if not by_unit[unit_id]:
                del by_unit[unit_id]
    return out[:limit]
