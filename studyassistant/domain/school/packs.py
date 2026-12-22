"""Sharing packs: approved questions and lesson plans in one file, carried to another school.

A pack never holds personal data: no students, classes, dates or staff ids. A
plan's ``notes`` stay behind too, because teachers write there how a lesson
went and may name students. The author's and school's names travel only when
the author asks for it.

The checksum finds damage, such as a copy cut short on a flash drive. It is
not a signature: anyone can edit a pack and compute it again. So a pack is
untrusted, its content is validated, and its questions wait for approval.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass

from ..errors import ValidationFailed
from .lesson_plans import LessonPlan, Step
from .question_bank import BankQuestion

FORMAT = "studyassistant-sharing-pack"
VERSION = 1
EXTENSION = "studypack"
OLD_FORMAT = "studyassistant-question-pack"      # .json files saved before sharing packs existed
MAX_BYTES = 5 * 1024 * 1024
MAX_QUESTIONS = 2000
MAX_PLANS = 100
MAX_UNITS = 100
NAME_LENGTH = (2, 80)
NOTE_LIMIT = 500

_DAMAGED = "This pack is damaged. Copy the file again, or ask the other teacher for a new copy."
_FOREIGN = "This is not a sharing pack. Choose a file whose name ends in .studypack"


@dataclass(frozen=True)
class PackUnit:
    """How the sender's textbook names a unit, to notice when the books differ."""

    id: str
    grade: str
    number: int
    title: str

    @property
    def label(self) -> str:
        return f"Unit {self.number}: {self.title}"


@dataclass(frozen=True)
class PackQuestion:
    unit_id: str
    section_id: str | None
    question: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str = ""
    page: int | None = None

    @classmethod
    def of(cls, q: BankQuestion) -> PackQuestion:
        page = q.source.get("page")
        return cls(q.unit_id, q.section_id, q.question, q.options, q.answer_index, q.explanation,
                   page if isinstance(page, int) else None)


@dataclass(frozen=True)
class PackPlan:
    """The teaching content of a lesson plan. Two plans with equal content are the same plan."""

    unit_id: str
    section_id: str
    title: str
    period_minutes: int
    objectives: tuple[str, ...] = ()
    materials: tuple[str, ...] = ()
    steps: tuple[Step, ...] = ()
    assessment: tuple[str, ...] = ()
    homework: str = ""
    written_by_ai: bool = False

    @classmethod
    def of(cls, p: LessonPlan) -> PackPlan:
        return cls(p.unit_id, p.section_id, p.title, p.period_minutes, p.objectives, p.materials, p.steps,
                   p.assessment, p.homework, p.written_by_ai)


@dataclass(frozen=True)
class Pack:
    name: str
    note: str = ""
    author: str = ""         # empty unless the author chose to show it
    school: str = ""         # likewise
    units: tuple[PackUnit, ...] = ()
    questions: tuple[PackQuestion, ...] = ()
    plans: tuple[PackPlan, ...] = ()

    def __post_init__(self) -> None:
        name = " ".join(self.name.split())
        if not NAME_LENGTH[0] <= len(name) <= NAME_LENGTH[1]:
            raise ValidationFailed(f"The pack's name must be {NAME_LENGTH[0]}-{NAME_LENGTH[1]} characters")
        if len(self.note) > NOTE_LIMIT:
            raise ValidationFailed(f"The note must be at most {NOTE_LIMIT} characters")
        if not self.questions and not self.plans:
            raise ValidationFailed("Choose at least one question or lesson plan")
        if len(self.questions) > MAX_QUESTIONS or len(self.plans) > MAX_PLANS:
            raise ValidationFailed(f"A pack holds at most {MAX_QUESTIONS} questions and {MAX_PLANS} lesson plans")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "note", self.note.strip())


def write_pack(pack: Pack) -> bytes:
    """The pack as a file."""
    content = asdict(pack)
    data = {"format": FORMAT, "version": VERSION, "checksum": _checksum(content), "content": content}
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValidationFailed("This pack is too big. Choose fewer questions or lesson plans.")
    return raw


def read_content(raw: bytes) -> dict:
    """The content of a pack file that is whole and of a version we know. Its fields are not checked yet."""
    if len(raw) > MAX_BYTES:
        raise ValidationFailed("The file is too large to be a sharing pack (5 MB at most)")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError):      # a pack cut short still starts with our format name
        raise ValidationFailed(_DAMAGED if FORMAT.encode() in raw[:200] else _FOREIGN) from None
    found = data.get("format") if isinstance(data, dict) else None
    if found == OLD_FORMAT:
        return _old_content(data)
    if found != FORMAT:
        raise ValidationFailed(_FOREIGN)
    version, content = data.get("version"), data.get("content")
    if type(version) is int and version > VERSION:
        raise ValidationFailed("This pack was made by a newer version of the app. Update the app here, then open it again.")
    if version != VERSION or not isinstance(content, dict) or data.get("checksum") != _checksum(content):
        raise ValidationFailed(_DAMAGED)
    return content


def _old_content(data: dict) -> dict:
    """An older question pack (questions only, no checksum) in today's shape. Its fields are not checked yet."""
    questions = data.get("questions")
    if data.get("version") != 1 or not isinstance(questions, list) or not all(isinstance(q, dict) for q in questions):
        raise ValidationFailed(_DAMAGED)

    def convert(q: dict) -> dict:
        source = q.get("source") if isinstance(q.get("source"), dict) else {}
        return {**{k: q.get(k) for k in ("unit_id", "section_id", "question", "options", "answer_index")},
                "explanation": q.get("explanation") or "", "page": source.get("page")}

    return {"name": "Question pack", "note": "", "author": "", "school": "", "units": [], "plans": [],
            "questions": [convert(q) for q in questions]}


def file_name(name: str) -> str:
    """A name that is safe on any computer: letters, digits and dashes only."""
    safe = re.sub(r"[\W_]+", "-", name).strip("-")[:60].strip("-")
    return f"{safe or 'pack'}.{EXTENSION}"


def _checksum(content: dict) -> str:
    """The same for equal content, whatever the spacing or key order in the file."""
    plain = json.dumps(content, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(plain.encode("ascii")).hexdigest()
