"""Daily lesson plans, in the four-stage format used in Ethiopian schools.

Each plan is for one textbook section and one period. The stages are
Introduction, Presentation, Stabilization and Evaluation; each has what the
teacher does, what the students do, and minutes. The AI writes a first draft
from the textbook section; the teacher edits it and prints it.

The layout is the common one, not yet matched to a pilot school's own form
(see the project's open questions).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from enum import StrEnum

from ..errors import ValidationFailed

STAGES = ("introduction", "presentation", "stabilization", "evaluation")
STAGE_SHARE = {"introduction": 0.125, "presentation": 0.5, "stabilization": 0.25, "evaluation": 0.125}
PERIOD_MINUTES = (30, 120)
TEXT_LIMIT = 2000           # one activity, homework, notes
ITEM_LIMIT = 400            # one objective, material or check question
MAX_ITEMS = 10


class PlanState(StrEnum):
    WRITING = "writing"      # the AI is writing it
    READY = "ready"
    FAILED = "failed"        # the AI could not; the teacher can try again or write it


@dataclass(frozen=True)
class Step:
    stage: str
    minutes: int
    teacher: str = ""        # the teacher's activity
    students: str = ""       # the students' activity


@dataclass(frozen=True)
class LessonPlan:
    id: str
    class_section_id: str
    unit_id: str
    section_id: str
    title: str
    created_by: str
    period_minutes: int = 40
    lesson_on: date | None = None
    objectives: tuple[str, ...] = ()
    materials: tuple[str, ...] = ()
    steps: tuple[Step, ...] = ()
    assessment: tuple[str, ...] = ()        # questions to check understanding
    homework: str = ""
    notes: str = ""                         # the teacher's reflection after the lesson
    state: PlanState = PlanState.READY
    message: str = ""                       # why the AI failed
    written_by_ai: bool = False
    created_at: float = 0.0
    updated_at: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "state", PlanState(self.state))
        title = " ".join(self.title.split())
        if not 2 <= len(title) <= 160:
            raise ValidationFailed("The title must be 2-160 characters")
        object.__setattr__(self, "title", title)
        if not PERIOD_MINUTES[0] <= self.period_minutes <= PERIOD_MINUTES[1]:
            raise ValidationFailed(f"A period is {PERIOD_MINUTES[0]} to {PERIOD_MINUTES[1]} minutes")
        for name in ("objectives", "materials", "assessment"):
            items = tuple(" ".join(str(x).split()) for x in getattr(self, name) if str(x).strip())
            if len(items) > MAX_ITEMS or any(len(x) > ITEM_LIMIT for x in items):
                raise ValidationFailed(f"Too many or too long items in {name}")
            object.__setattr__(self, name, items)
        for name in ("homework", "notes"):
            text = (getattr(self, name) or "").strip()
            if len(text) > TEXT_LIMIT:
                raise ValidationFailed(f"The {name} must be at most {TEXT_LIMIT} characters")
            object.__setattr__(self, name, text)
        steps = tuple(self.steps)
        if steps:
            if [s.stage for s in steps] != list(STAGES):
                raise ValidationFailed("A plan has the four stages in order")
            for s in steps:
                if not 0 <= s.minutes <= self.period_minutes or len(s.teacher) > TEXT_LIMIT or len(s.students) > TEXT_LIMIT:
                    raise ValidationFailed("Each stage needs sensible minutes and at most 2000 characters of text")
        object.__setattr__(self, "steps", steps)

    @property
    def planned_minutes(self) -> int:
        return sum(s.minutes for s in self.steps)

    def filled(self, **changes: object) -> LessonPlan:
        return replace(self, **changes)


def stage_minutes(period: int) -> dict[str, int]:
    """Default minutes per stage for a period; they add up to the period."""
    out = {s: max(1, round(period * STAGE_SHARE[s])) for s in STAGES}
    out["presentation"] += period - sum(out.values())
    return out


def empty_steps(period: int) -> tuple[Step, ...]:
    minutes = stage_minutes(period)
    return tuple(Step(s, minutes[s]) for s in STAGES)


def fit_minutes(steps: list[Step], period: int) -> tuple[Step, ...]:
    """Stages from the AI, with minutes scaled to add up to the period."""
    by_stage = {s.stage: s for s in steps if s.stage in STAGES}
    default = stage_minutes(period)
    ordered = [by_stage.get(s) or Step(s, default[s]) for s in STAGES]
    total = sum(max(0, s.minutes) for s in ordered)
    if total <= 0:
        return tuple(replace(s, minutes=default[s.stage]) for s in ordered)
    scaled = [max(1, round(max(0, s.minutes) * period / total)) for s in ordered]
    scaled[1] += period - sum(scaled)
    if scaled[1] < 1:
        return tuple(replace(s, minutes=default[s.stage]) for s in ordered)
    return tuple(replace(s, minutes=m) for s, m in zip(ordered, scaled))


@dataclass(frozen=True)
class Draft:
    """What the AI wrote, before it becomes part of a plan."""

    objectives: list[str] = field(default_factory=list)
    materials: list[str] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)
    assessment: list[str] = field(default_factory=list)
    homework: str = ""
