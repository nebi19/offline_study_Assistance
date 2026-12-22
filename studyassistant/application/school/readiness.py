"""Grade 8 exam readiness (see domain/school/readiness.py).

- The school sets the exam date; students and teachers see a countdown.
- Teachers set mock exams: timed, exam-mode contests whose problems are
  picked evenly from every exam unit's approved bank questions.
- Each student gets a readiness score from everything they answered in the
  exam units, in any class they were ever in (last year's Grade 7 included).
"""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from ...domain.calendar import EthiopianDate
from ...domain.errors import NotFound, ValidationFailed
from ...domain.school.contests import MOCK_PROBLEM_COUNT, Contest, Phase, Problem
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.learning import CatalogUnit
from ...domain.school.mastery import Evidence
from ...domain.school.question_bank import QuestionStatus
from ...domain.school.readiness import EXAM_GRADE, EXAM_GRADES, MockResult, Readiness, UnitEvidence
from ...domain.school.roles import Permission
from ...domain.school.students import EnrolledStudent
from .context import SchoolContext, require
from .students import Learner

EXAM_DATE_KEY = "exam.grade8.date"      # Ethiopian calendar, YYYY-MM-DD


@dataclass(frozen=True)
class MockInput:
    title: str
    class_ids: list[str]
    count: int
    starts_at: float
    duration_minutes: int


@dataclass(frozen=True)
class ExamDate:
    ec: str                 # YYYY-MM-DD, Ethiopian calendar
    days_left: int          # negative once it has passed


@dataclass(frozen=True)
class ClassReadiness:
    section: ClassSection
    units: list[CatalogUnit]
    rows: list[tuple[EnrolledStudent, Readiness]]
    exam: ExamDate | None
    mocks: list[Contest]                # mock exams set for this class, newest first


@dataclass(frozen=True)
class StudentReadiness:
    readiness: Readiness
    units: dict[str, CatalogUnit]
    exam: ExamDate | None


class ReadinessService:
    def __init__(self, ctx: SchoolContext) -> None:
        self.ctx = ctx

    # ------------------------------------------------------------- exam date

    def exam_date(self) -> ExamDate | None:
        text = self.ctx.state.get(EXAM_DATE_KEY)
        if not text:
            return None
        try:
            day = EthiopianDate.parse(text).to_gregorian()
        except (ValueError, ValidationFailed):
            return None
        today = datetime.fromtimestamp(self.ctx.clock.now()).date()
        return ExamDate(text, (day - today).days)

    def set_exam_date(self, actor: Staff, ec: str | None) -> ExamDate | None:
        require(actor, Permission.SCHOOL_MANAGE)
        text = ""
        if ec:
            try:
                parsed = EthiopianDate.parse(ec)
            except ValueError as e:
                raise ValidationFailed("Choose a valid date") from e
            text = parsed.iso()
        with self.ctx.tx.transaction():
            self.ctx.state.set(EXAM_DATE_KEY, text, self.ctx.clock.now())
            self.ctx.log(actor, "readiness.exam_date_set", "school", "", date=text)
        return self.exam_date()

    # ------------------------------------------------------------- mock exams

    def exam_units(self) -> list[CatalogUnit]:
        """The units the exam covers, in syllabus order. Units the school hid are left out."""
        hidden = self.ctx.learning.school_hidden_units()
        return sorted((u for u in self.ctx.catalog.units() if u.grade in EXAM_GRADES and u.id not in hidden),
                      key=lambda u: (EXAM_GRADES.index(u.grade), u.number, u.id))

    def questions_available(self) -> dict[str, int]:
        """Approved bank questions per exam unit: how big a mock exam can be."""
        return {u.id: len(self.ctx.bank.list(u.id, QuestionStatus.APPROVED)) for u in self.exam_units()}

    def create_mock(self, actor: Staff, data: MockInput) -> Contest:
        require(actor, Permission.UNITS_MANAGE)
        for class_id in data.class_ids:
            section = self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
            if section.grade != EXAM_GRADE:
                raise ValidationFailed(f"Mock exams are for Grade {EXAM_GRADE} classes")
        if data.starts_at < self.ctx.clock.now() - 60:
            raise ValidationFailed("The start is in the past")
        if not MOCK_PROBLEM_COUNT[0] <= data.count <= MOCK_PROBLEM_COUNT[1]:
            raise ValidationFailed(f"A mock exam has {MOCK_PROBLEM_COUNT[0]}-{MOCK_PROBLEM_COUNT[1]} questions")
        contest_id = self.ctx.ids.new_id()
        problems = self._pick(contest_id, data.count)
        contest = Contest(contest_id, data.title, actor.id, data.starts_at, data.duration_minutes, True,
                          tuple(problems), tuple(data.class_ids), self.ctx.clock.now(), kind="mock")
        with self.ctx.tx.transaction():
            self.ctx.contests.add(contest)
            self.ctx.log(actor, "contest.mock_created", "contest", contest.id, title=contest.title,
                         classes=len(contest.class_ids), problems=len(problems))
        return contest

    def _pick(self, seed: str, count: int) -> list[Problem]:
        """Approved questions taken in turn from each exam unit, so every unit is asked about."""
        rng = random.Random(seed)
        pools = []
        for u in self.exam_units():
            questions = self.ctx.bank.list(u.id, QuestionStatus.APPROVED)
            rng.shuffle(questions)
            if questions:
                pools.append(questions)
        available = sum(len(p) for p in pools)
        if available < count:
            raise ValidationFailed(
                f"The question bank has only {available} approved questions for the exam units. "
                "Approve more questions, or ask for fewer.")
        chosen: list[list] = [[] for _ in pools]
        taken = 0
        while taken < count:
            for i, pool in enumerate(pools):
                if taken < count and len(chosen[i]) < len(pool):
                    chosen[i].append(pool[len(chosen[i])])
                    taken += 1
        return [Problem(q.id, q.unit_id, q.question, tuple(q.options), q.answer_index, q.explanation)
                for group in chosen for q in group]

    # ------------------------------------------------------------- readiness

    def for_class(self, actor: Staff, class_id: str) -> ClassReadiness:
        section = self.ctx.require_class(actor, Permission.INSIGHTS_VIEW, class_id)
        if section.grade != EXAM_GRADE:
            raise ValidationFailed(f"Exam readiness is for Grade {EXAM_GRADE} classes")
        enrolled = self.ctx.students.in_class(section.id)
        units = self.exam_units()
        found = self._readiness([e.student.id for e in enrolled], units)
        mocks = [c for c in self.ctx.contests.list({section.id}) if c.kind == "mock"]
        return ClassReadiness(section, units, [(e, found[e.student.id]) for e in enrolled], self.exam_date(), mocks)

    def for_learner(self, learner: Learner | None) -> StudentReadiness | None:
        """A signed-in Grade 8 student's own readiness; None for anyone else."""
        if learner is None or not learner.student_id:
            return None
        section = self.ctx.classes.get(learner.class_section_id)
        if section is None or section.grade != EXAM_GRADE:
            return None
        units = self.exam_units()
        readiness = self._readiness([learner.student_id], units)[learner.student_id]
        return StudentReadiness(readiness, {u.id: u for u in units}, self.exam_date())

    def _readiness(self, student_ids: list[str], units: list[CatalogUnit]) -> dict[str, Readiness]:
        learning = self.ctx.learning
        best_quiz: dict[tuple[str, str], tuple[int, int]] = {}
        for q in learning.quiz_results_of(student_ids):
            if not q.student_id or not q.total:
                continue
            key = (q.student_id, q.unit_id)
            if key not in best_quiz or q.score / q.total > best_quiz[key][0] / best_quiz[key][1]:
                best_quiz[key] = (q.score, q.total)
        exercises = learning.exercise_tallies_of(student_ids)

        unit_of_section = {s.id: u.id for u in units for s in u.sections}
        read: dict[tuple[str, str], int] = defaultdict(int)
        for student_id, section_id in learning.sections_read_by(student_ids):
            if section_id in unit_of_section:
                read[(student_id, unit_of_section[section_id])] += 1

        contest: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
        mock_tally: dict[tuple[str, str], int] = defaultdict(int)
        contests: dict[str, Contest | None] = {}
        now = self.ctx.clock.now()
        for contest_id, student_id, problem_no, correct in self.ctx.contests.official_answers(student_ids):
            if contest_id not in contests:
                contests[contest_id] = self.ctx.contests.get(contest_id)
            c = contests[contest_id]
            if c is None or c.phase(now) != Phase.ENDED:      # answers can still change: a score must not tell which are right
                continue
            if not 0 <= problem_no < len(c.problems):
                continue
            tally = contest[(student_id, c.problems[problem_no].unit_id)]
            tally[0] += int(correct)
            tally[1] += 1
            if c.kind == "mock":
                mock_tally[(student_id, contest_id)] += int(correct)

        out = {}
        for sid in student_ids:
            cells = []
            for u in units:
                k = (sid, u.id)
                qr, qt = best_quiz.get(k, (0, 0))
                er, et = exercises.get(k, (0, 0))
                cr, ca = contest.get(k, (0, 0))
                cells.append(UnitEvidence(u.id, Evidence(qr, qt, er, et, cr, ca, read.get(k, 0), len(u.sections))))
            mocks = sorted(
                (MockResult(c.id, c.title, c.ends_at, right, len(c.problems))
                 for (s, cid), right in mock_tally.items()
                 if s == sid and (c := contests[cid]) is not None),
                key=lambda m: -m.ended_at)
            out[sid] = Readiness(tuple(cells), tuple(mocks))
        return out

