"""Per-class learning: the textbook as a class sees it, and work set by teachers."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from ..errors import ValidationFailed


@dataclass(frozen=True)
class CatalogSection:
    id: str
    number: str
    title: str


@dataclass(frozen=True)
class CatalogUnit:
    """A textbook unit, as far as school administration needs to know it."""

    id: str
    grade: str
    number: int
    title: str
    sections: tuple[CatalogSection, ...] = ()

    @property
    def label(self) -> str:
        return f"Unit {self.number}: {self.title}"

    def section(self, section_id: str) -> CatalogSection | None:
        return next((s for s in self.sections if s.id == section_id), None)


class AssignmentKind(StrEnum):
    SECTION = "section"      # read a section and try its exercises
    QUIZ = "quiz"            # take a practice quiz on the unit
    EXERCISES = "exercises"  # answer chosen exercises of a section


MAX_EXERCISES = 40
_OPTIONS = {"choice": (2, 6), "tf": (2, 2), "open": (0, 0)}  # how many options each type has


def exercise_key(section_id: str, question: str, options: list[str] | tuple[str, ...], context: str) -> str:
    """The same question under another instruction or in another section is another exercise."""
    parts = [section_id, context, question, *options]
    return hashlib.sha1("\n".join(" ".join(p.split()) for p in parts).encode()).hexdigest()


@dataclass(frozen=True)
class Exercise:
    """One textbook exercise the app can check, as the lesson page shows it."""

    question: str
    label: str = ""             # its number in the book: "3." or "a)"
    group: str = ""             # "Exercise 1.2"
    context: str = ""           # the instruction above it
    type: str = "open"          # choice | tf | open
    options: tuple[str, ...] = ()
    page: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "options", tuple(self.options))
        low, high = _OPTIONS.get(self.type, (1, 0))
        if not low <= len(self.options) <= high:
            raise ValidationFailed("An exercise has the wrong number of options")
        if not 2 <= len(self.question.strip()) <= 1200:
            raise ValidationFailed("An exercise has no question text")

    def key(self, section_id: str) -> str:
        return exercise_key(section_id, self.question, self.options, self.context)


@dataclass(frozen=True)
class Mistake:
    """An exercise a student got wrong and has not yet answered right."""

    key: str
    unit_id: str
    section_id: str | None
    exercise: Exercise
    at: float


@dataclass(frozen=True)
class Assignment:
    id: str
    class_section_id: str
    kind: AssignmentKind
    unit_id: str
    title: str
    created_by: str
    section_id: str | None = None
    note: str = ""
    due_on: date | None = None
    archived: bool = False
    exercises: tuple[Exercise, ...] = ()
    student_ids: tuple[str, ...] = ()   # only these students; empty: the whole class
    opens_on: date | None = None        # students see it from this day on; None: at once

    def is_open(self, today: date) -> bool:
        return self.opens_on is None or self.opens_on <= today

    def is_for(self, student_id: str | None) -> bool:
        return not self.student_ids or (student_id is not None and student_id in self.student_ids)

    def __post_init__(self) -> None:
        object.__setattr__(self, "student_ids", tuple(dict.fromkeys(self.student_ids)))
        try:
            object.__setattr__(self, "kind", AssignmentKind(self.kind))
        except ValueError:
            raise ValidationFailed("The kind of work must be 'section', 'quiz' or 'exercises'") from None
        title = " ".join((self.title or "").split())
        if not 2 <= len(title) <= 160:
            raise ValidationFailed("The title must be 2-160 characters")
        object.__setattr__(self, "title", title)
        object.__setattr__(self, "note", (self.note or "").strip())
        if len(self.note) > 1000:
            raise ValidationFailed("The note must be at most 1000 characters")
        if self.opens_on and self.due_on and self.opens_on > self.due_on:
            raise ValidationFailed("The work must open before it is due")
        if self.kind != AssignmentKind.QUIZ and not self.section_id:
            raise ValidationFailed("Choose the section to read")
        if self.kind == AssignmentKind.EXERCISES:
            unique = {e.key(self.section_id): e for e in self.exercises}
            if not 1 <= len(unique) <= MAX_EXERCISES:
                raise ValidationFailed(f"Choose 1 to {MAX_EXERCISES} exercises")
            object.__setattr__(self, "exercises", tuple(unique.values()))
        elif self.exercises:
            object.__setattr__(self, "exercises", ())
        if self.kind == AssignmentKind.QUIZ and self.section_id:
            object.__setattr__(self, "section_id", None)

    @property
    def exercise_keys(self) -> list[str]:
        return [e.key(self.section_id or "") for e in self.exercises]
