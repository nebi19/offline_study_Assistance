"""Which students need someone to step in, and why.

Three signs, each checked on its own: missing school, falling marks, and
(where students sign in) no practice in the app. Research on early-warning
systems is clear that a list only helps when someone acts on it, so each
reason is written as something a teacher can follow up.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .attendance import Risk, Summary
from .gradebook import Component

FAIL_BELOW = 50.0        # percent of the marks entered so far
SERIOUS_BELOW = 40.0
MIN_WEIGHT = 30.0        # judge a subject once at least 30% of its weight has marks
QUIET_DAYS = 21          # no practice for three weeks


class Sign(StrEnum):
    ATTENDANCE = "attendance"
    MARKS = "marks"
    PRACTICE = "practice"


class Level(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"


@dataclass(frozen=True)
class Reason:
    sign: Sign
    level: Level
    text: str


def attendance_reason(s: Summary) -> Reason | None:
    if s.risk not in (Risk.APPROACHING, Risk.CHRONIC):
        return None
    level = Level.HIGH if s.risk == Risk.CHRONIC else Level.MEDIUM
    return Reason(Sign.ATTENDANCE, level, f"Missed {s.missed} of {s.days} school days ({round(s.missed_percent or 0)}%)")


def marks_so_far(components: list[Component], scores: dict[str, float]) -> float | None:
    """Percent of the marks entered so far, once enough of the subject is marked."""
    entered = [c for c in components if c.id in scores]
    weight = sum(c.weight for c in entered)
    if weight < MIN_WEIGHT:
        return None
    return round(100 * sum(scores[c.id] / c.max_mark * c.weight for c in entered) / weight, 1)


def marks_reason(low: dict[str, float]) -> Reason | None:
    """``low``: subject name → percent so far, for subjects below the pass mark."""
    if not low:
        return None
    level = Level.HIGH if len(low) > 1 or min(low.values()) < SERIOUS_BELOW else Level.MEDIUM
    parts = ", ".join(f"{name} {round(v)}%" for name, v in sorted(low.items(), key=lambda x: x[1]))
    return Reason(Sign.MARKS, level, f"Below 50% so far: {parts}")


def practice_reason() -> Reason:
    return Reason(Sign.PRACTICE, Level.MEDIUM, f"No practice in the study app for {QUIET_DAYS // 7} weeks")
