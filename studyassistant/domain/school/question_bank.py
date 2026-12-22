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


# Question packs: approved questions in a file, carried to another school on a USB stick.
PACK_FORMAT = "studyassistant-question-pack"
PACK_VERSION = 1
MAX_PACK = 5000


def pack_entry(q: BankQuestion) -> dict:
    """One question as it travels: no staff ids, nothing about this school's people."""
    return {"unit_id": q.unit_id, "section_id": q.section_id, "question": q.question, "options": list(q.options),
            "answer_index": q.answer_index, "explanation": q.explanation, "checked_by": str(q.checked_by),
            "source": {k: q.source[k] for k in ("unit", "section", "page", "grade") if k in q.source}}


def pack_questions(data: object) -> list[dict]:
    """The question entries of a pack file, after checking it is one."""
    if not isinstance(data, dict) or data.get("format") != PACK_FORMAT:
        raise ValidationFailed("This is not a question pack file")
    if data.get("version") != PACK_VERSION:
        raise ValidationFailed("This question pack was made by a newer version of the app")
    questions = data.get("questions")
    if not isinstance(questions, list):
        raise ValidationFailed("This question pack has no questions")
    if len(questions) > MAX_PACK:
        raise ValidationFailed(f"A question pack can hold at most {MAX_PACK} questions")
    return [q for q in questions if isinstance(q, dict)]


# A quiz built from the bank needs at least this many approved questions.
MIN_BANK_QUIZ = 3
BANK_QUIZ_SIZE = 5
