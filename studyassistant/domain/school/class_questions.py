"""Questions for the teacher: a student asks about a lesson, the teacher answers for the class.

A question belongs to one class (or tutoring group) and to a unit, usually to
one of its sections. Similar questions can be answered together: they then
share one Answer. Classmates see a question once it is answered for the whole
class, and never who asked it.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..errors import ValidationFailed

QUESTION_LENGTH = (5, 500)
ANSWER_LENGTH = (1, 2000)
MAX_WAITING = 5         # unanswered questions a student may have in a class at once
MAX_TOGETHER = 50       # questions answered with one text


@dataclass(frozen=True)
class Answer:
    id: str                     # the same for questions answered together
    text: str
    whole_class: bool           # False: only the students who asked see it
    answered_by: str | None
    answered_at: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "text", _clean(self.text, ANSWER_LENGTH, "The answer"))


@dataclass(frozen=True)
class ClassQuestion:
    id: str
    class_section_id: str
    student_id: str | None      # None: forgotten after the school's retention period
    unit_id: str
    section_id: str | None      # None: about the unit (asked beside the AI assistant)
    text: str
    asked_at: float
    answer: Answer | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "text", _clean(self.text, QUESTION_LENGTH, "Your question"))


@dataclass(frozen=True)
class AnsweredTogether:
    """One answer with the questions it is for."""

    answer: Answer
    questions: tuple[ClassQuestion, ...]

    @property
    def texts(self) -> list[str]:
        """The questions' wording, each once however many students asked it."""
        return list({" ".join(q.text.lower().split()).rstrip("?፧ "): q.text for q in self.questions}.values())

    def asked_by(self, student_id: str) -> bool:
        return any(q.student_id == student_id for q in self.questions)


def by_answer(questions: list[ClassQuestion]) -> list[AnsweredTogether]:
    """Answered questions gathered by their answer, the newest answer first."""
    groups: dict[str, list[ClassQuestion]] = {}
    for q in sorted(questions, key=lambda q: q.asked_at):
        if q.answer:
            groups.setdefault(q.answer.id, []).append(q)
    together = [AnsweredTogether(g[0].answer, tuple(g)) for g in groups.values()]
    return sorted(together, key=lambda a: -a.answer.answered_at)


def _clean(text: str, length: tuple[int, int], what: str) -> str:
    """Extra spaces removed, line breaks kept (students and teachers write steps on lines)."""
    text = "\n".join(" ".join(line.split()) for line in (text or "").splitlines()).strip()
    if not length[0] <= len(text) <= length[1]:
        raise ValidationFailed(f"{what} must be {length[0]}-{length[1]} characters")
    return text
