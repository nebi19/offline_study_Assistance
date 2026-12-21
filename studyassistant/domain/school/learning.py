"""Per-class learning: the textbook as a class sees it, and work set by teachers."""

from __future__ import annotations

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
    SECTION = "section"  # read a section and try its exercises
    QUIZ = "quiz"        # take a practice quiz on the unit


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

    def __post_init__(self) -> None:
        try:
            object.__setattr__(self, "kind", AssignmentKind(self.kind))
        except ValueError:
            raise ValidationFailed("The kind of work must be 'section' or 'quiz'") from None
        title = " ".join((self.title or "").split())
        if not 2 <= len(title) <= 160:
            raise ValidationFailed("The title must be 2-160 characters")
        object.__setattr__(self, "title", title)
        object.__setattr__(self, "note", (self.note or "").strip())
        if len(self.note) > 1000:
            raise ValidationFailed("The note must be at most 1000 characters")
        if self.kind == AssignmentKind.SECTION and not self.section_id:
            raise ValidationFailed("Choose the section to read")
        if self.kind == AssignmentKind.QUIZ and self.section_id:
            object.__setattr__(self, "section_id", None)
