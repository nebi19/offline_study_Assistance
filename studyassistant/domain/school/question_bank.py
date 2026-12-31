"""The question bank: multiple-choice questions a school has reviewed.

Questions are written ahead of time (by the AI, checked by the calculator or a
blind answer) or by teachers. Only approved questions are used in quizzes
built from the bank, so those quizzes start at once and are trusted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum

from ..errors import ValidationFailed


class QuestionStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"


class CheckedBy(StrEnum):
    CALCULATOR = "calculator"  # the key was computed
    MODEL = "model"            # the model, answering blind, chose the same key
    TEACHER = "teacher"        # written or edited by a teacher


@dataclass(frozen=True)
class BankQuestion:
    id: str
    unit_id: str
    question: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str = ""
    section_id: str | None = None
    source: dict = field(default_factory=dict)  # unit, section, page: shown to students
    status: QuestionStatus = QuestionStatus.DRAFT
    checked_by: CheckedBy = CheckedBy.TEACHER
    created_by: str | None = None    # staff id; None when the AI wrote it
    reviewed_by: str | None = None

    def __post_init__(self) -> None:
        question = " ".join((self.question or "").split())
        if not 5 <= len(question) <= 600:
            raise ValidationFailed("The question must be 5-600 characters")
        options = tuple(" ".join(str(o).split()) for o in self.options)
        if len(options) != 4 or any(not o for o in options):
            raise ValidationFailed("Write four answer options")
        if len({o.lower() for o in options}) != 4:
            raise ValidationFailed("The four options must be different")
        if any(len(o) > 200 for o in options):
            raise ValidationFailed("Each option must be at most 200 characters")
        if not isinstance(self.answer_index, int) or not 0 <= self.answer_index < 4:
            raise ValidationFailed("Mark which option is correct")
        explanation = (self.explanation or "").strip()
        if len(explanation) > 1000:
            raise ValidationFailed("The explanation must be at most 1000 characters")
        object.__setattr__(self, "question", question)
        object.__setattr__(self, "options", options)
        object.__setattr__(self, "explanation", explanation)
        object.__setattr__(self, "status", QuestionStatus(self.status))
        object.__setattr__(self, "checked_by", CheckedBy(self.checked_by))

    @property
    def key(self) -> str:
        """The same question written twice (see ``question_key``)."""
        return question_key(self.question)

    def as_quiz_question(self) -> dict:
        return {"question": self.question, "options": list(self.options), "answer_index": self.answer_index,
                "explanation": self.explanation, "source": self.source, "section_id": self.section_id,
                "bank_id": self.id}


def question_key(text: str) -> str:
    """Case, spaces and sentence punctuation do not matter; maths signs do (2 + 3 is not 2 − 3)."""
    text = re.sub(r"[.,;:!?'\"“”‘’…]+", " ", (text or "").lower())
    return " ".join(re.sub(r"([^\w\s])", r" \1 ", text).split())


# A quiz built from the bank needs at least this many approved questions.
MIN_BANK_QUIZ = 3
BANK_QUIZ_SIZE = 5
