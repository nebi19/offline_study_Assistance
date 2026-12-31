"""Mastery: how well each student knows each unit, from everything they have answered.

Evidence comes from quizzes (the best attempt), textbook exercises (right at
least once), and contest problems (the official answer). It is pooled: right
answers over answered questions. Reading counts as a start, never as mastery.

Levels, in order:
- not started: nothing read, nothing answered
- started: read something, or fewer than MIN_ANSWERS answered
- struggling: under STRUGGLING_BELOW right
- practising: in between
- mastered: MASTERED_FROM right or better, on at least MIN_FOR_MASTERY answers
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

MIN_ANSWERS = 3
MIN_FOR_MASTERY = 5
STRUGGLING_BELOW = 0.5
MASTERED_FROM = 0.8


class Level(StrEnum):
    NOT_STARTED = "not_started"
    STARTED = "started"
    STRUGGLING = "struggling"
    PRACTISING = "practising"
    MASTERED = "mastered"


@dataclass(frozen=True)
class Evidence:
    """What one student did in one unit."""

    quiz_right: int = 0         # best quiz attempt
    quiz_total: int = 0
    exercises_right: int = 0
    exercises_tried: int = 0
    contest_right: int = 0
    contest_answered: int = 0
    sections_read: int = 0
    sections: int = 0

    @property
    def answered(self) -> int:
        return self.quiz_total + self.exercises_tried + self.contest_answered

    @property
    def right(self) -> int:
        return self.quiz_right + self.exercises_right + self.contest_right

    @property
    def accuracy(self) -> float | None:
        return self.right / self.answered if self.answered else None

    @property
    def level(self) -> Level:
        if not self.answered:
            return Level.STARTED if self.sections_read else Level.NOT_STARTED
        if self.answered < MIN_ANSWERS:
            return Level.STARTED
        accuracy = self.right / self.answered
        if accuracy < STRUGGLING_BELOW:
            return Level.STRUGGLING
        if accuracy >= MASTERED_FROM and self.answered >= MIN_FOR_MASTERY:
            return Level.MASTERED
        return Level.PRACTISING


LEVELS = tuple(Level)
