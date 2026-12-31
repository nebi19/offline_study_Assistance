"""Rules for reading learning activity: near-identical questions, weak sections, periods."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from ..errors import ValidationFailed

INACTIVE_DAYS = 14
MIN_ANSWERS = 5        # fewer checked answers say little about a section
WEAK_BELOW = 60.0      # percent right
MAX_WEAK = 3

_FILLER = frozenset(
    "a an the is are was were be do does did of in on to for and or what whats which how why when who can could you "
    "i we me my us please tell explain define describe give show mean means meaning definition about it this that with".split()
)


@dataclass(frozen=True)
class Period:
    """Days counted in a report (both ends included); None is open."""

    start: date | None = None
    end: date | None = None

    def __post_init__(self) -> None:
        if self.start and self.end and self.start > self.end:
            raise ValidationFailed("The start date must be before the end date")

    def bounds(self) -> tuple[float, float]:
        """Unix times [from, until) in the school's local time."""
        low = datetime.combine(self.start, time()).timestamp() if self.start else 0.0
        high = datetime.combine(self.end + timedelta(days=1), time()).timestamp() if self.end else 4e10
        return low, high


@dataclass(frozen=True)
class Tally:
    """What a class (or student) did in one section, unit or in total."""

    questions: int = 0
    unanswered: int = 0
    quiz_answers: int = 0
    quiz_correct: int = 0
    exercises: int = 0
    exercises_correct: int = 0

    def __add__(self, other: Tally) -> Tally:
        return Tally(*(getattr(self, f) + getattr(other, f) for f in self.__dataclass_fields__))

    @property
    def quiz_percent(self) -> float | None:
        return _percent(self.quiz_correct, self.quiz_answers)

    @property
    def exercise_percent(self) -> float | None:
        return _percent(self.exercises_correct, self.exercises)

    @property
    def checked(self) -> int:
        return self.quiz_answers + self.exercises

    @property
    def score(self) -> float | None:
        """Quiz and exercise answers together."""
        return _percent(self.quiz_correct + self.exercises_correct, self.checked)


def _percent(part: int, whole: int) -> float | None:
    return round(100.0 * part / whole, 1) if whole else None


def weakest(tallies: dict[str, Tally]) -> set[str]:
    """Keys with the lowest scores: below the pass line and with enough answers to judge."""
    judged = [(t.score, key) for key, t in tallies.items() if t.checked >= MIN_ANSWERS and (t.score or 0) < WEAK_BELOW]
    return {key for _, key in sorted(judged, key=lambda x: x[0] or 0)[:MAX_WEAK]}


def topic_key(question: str) -> str:
    """"What is a proper subset?" and "define proper subset" ask the same thing."""
    words = re.findall(r"\w+|[^\w\s?.,!;:'\"]", question.lower())
    kept = [w for w in words if w not in _FILLER]
    return " ".join(sorted(set(kept)) if len(kept) < 8 and not any(c.isdigit() for c in question) else kept) or " ".join(words)


@dataclass(frozen=True)
class AskedGroup:
    question: str   # the wording asked most recently
    count: int
    answered: bool  # False if any of them got "not in your textbook"


def group_questions(asked: Iterable[tuple[str, bool]], limit: int = 5) -> list[AskedGroup]:
    """Most-asked first. ``asked`` is newest first: (question, answered)."""
    groups: dict[str, list] = {}
    for text, answered in asked:
        g = groups.setdefault(topic_key(text), [text, 0, True])
        g[1] += 1
        g[2] = g[2] and answered
    ranked = sorted(groups.values(), key=lambda g: -g[1])
    return [AskedGroup(*g) for g in ranked[:limit]]
