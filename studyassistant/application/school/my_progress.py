"""A student's own progress: released marks, attendance, topics, and what is new.

Only for signed-in students, and only ever about the student who asks: the
queries take that one student's id. No rank, class average or remark is given.
(Remarks are left out because nothing in the app says a report card is final.)
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, time
from urllib.parse import quote

from ...domain.errors import PermissionDenied
from ...domain.school.contests import Phase
from ...domain.school.entities import ClassSection, Term
from ...domain.school.gradebook import SheetStatus
from ...domain.school.learning import Assignment, AssignmentKind
from ...domain.school.mastery import Evidence
from ...domain.school.my_progress import (
    MyAttendance,
    News,
    NewsKind,
    Standing,
    SubjectMarks,
    TermMarks,
    Topic,
    one_line_per_kind,
    open_page,
    released,
)
from ...domain.school.readiness import EXAM_GRADE
from .awards import AwardsService
from .contests import ContestService
from .context import SchoolContext
from .learning import LearningService
from .readiness import ExamDate, ReadinessService
from .students import Learner, StudentAuthService


@dataclass(frozen=True)
class MyProgress:
    marks: list[TermMarks]                  # the newest term first
    attendance: MyAttendance | None         # None: no term has started, or not in a school class
    topics: list[Topic]


@dataclass(frozen=True)
class Welcome:
    """What the home page shows about the student when it is opened."""

    news: list[News]
    strong: int                             # units the student is strong in
    units: int
    exam: ExamDate | None                   # Grade 8 only, until it has passed


class MyProgressService:
    def __init__(self, ctx: SchoolContext, auth: StudentAuthService, learning: LearningService,
                 contests: ContestService, awards: AwardsService, readiness: ReadinessService) -> None:
        self.ctx = ctx
        self.auth = auth
        self.learning = learning
        self.contests = contests
        self.awards = awards
        self.readiness = readiness

    def mine(self, learner: Learner | None) -> MyProgress:
        student_id = self._student(learner)
        section = self._school_class(student_id)
        terms = self._terms_so_far(section)
        marks = [TermMarks(t, tuple(self._marks(section, t, student_id))) for t in terms]
        attendance = None
        if terms:
            days = self.ctx.my_progress.attendance(student_id, terms[0].starts_on, terms[0].ends_on)
            attendance = MyAttendance(terms[0], tuple(days))
        return MyProgress([m for m in marks if m.subjects], attendance, self._topics(learner))

    def open_home(self, learner: Learner | None) -> Welcome:
        """The student opened their home page: what is new since their last visit."""
        student_id = self._student(learner)
        repo, class_id, now = self.ctx.my_progress, learner.class_section_id, self.ctx.clock.now()
        with self.ctx.tx.transaction():
            visit = open_page(repo.last_visit(student_id, class_id), now)
            repo.save_visit(student_id, class_id, visit)
        news = [n for n in self._news(learner, visit.news_since) if n.at > visit.news_since]
        topics = self._topics(learner)
        exam = self.readiness.exam_date() if self.ctx.class_section(class_id).grade == EXAM_GRADE else None
        return Welcome(one_line_per_kind(news), sum(t.standing == Standing.STRONG for t in topics), len(topics),
                       exam if exam and exam.days_left >= 0 else None)

    # ---------------------------------------------------------------- marks

    def _marks(self, section: ClassSection, term: Term, student_id: str) -> Iterator[SubjectMarks]:
        for subject in sorted((s for s in self.ctx.subjects.list() if s.active), key=lambda s: s.name_en):
            plan = self.ctx.gradebook.components(subject.id, section.grade, term.id)
            if not plan:
                continue
            if self.ctx.gradebook.sheet_status(section.id, subject.id, term.id) == SheetStatus.LOCKED:
                yield released(subject, plan, self.ctx.my_progress.scores(student_id, [c.id for c in plan]))
            else:
                yield SubjectMarks(subject, None)

    # --------------------------------------------------------------- topics

    def _topics(self, learner: Learner) -> list[Topic]:
        """The units of the student's grade their class can open, from everything they answered in any class."""
        grade = self.ctx.class_section(learner.class_section_id).grade
        visible = self.learning.visible_unit_ids(learner.class_section_id)
        units = sorted((u for u in self.ctx.catalog.units() if u.grade == grade and u.id in visible),
                       key=lambda u: (u.number, u.id))
        sid, learning = learner.student_id, self.ctx.learning
        quiz: dict[str, tuple[int, int]] = {}
        for q in learning.quiz_results_of([sid]):
            best = quiz.get(q.unit_id)
            if q.total and (best is None or q.score / q.total > best[0] / best[1]):
                quiz[q.unit_id] = (q.score, q.total)
        exercises = learning.exercise_tallies_of([sid])
        right, answered = self._contest_answers(sid)
        read = {section_id for _, section_id in learning.sections_read_by([sid])}
        return [Topic(u, Evidence(*quiz.get(u.id, (0, 0)), *exercises.get((sid, u.id), (0, 0)), right[u.id], answered[u.id],
                                  sum(s.id in read for s in u.sections), len(u.sections)).level) for u in units]

    def _contest_answers(self, student_id: str) -> tuple[Counter[str], Counter[str]]:
        """Right and all official answers per unit. A contest counts once it has ended: before, it would
        tell the student whether their answers were right."""
        now, found = self.ctx.clock.now(), {}
        right: Counter[str] = Counter()
        answered: Counter[str] = Counter()
        for contest_id, _, problem_no, correct in self.ctx.contests.official_answers([student_id]):
            if contest_id not in found:
                found[contest_id] = self.ctx.contests.get(contest_id)
            contest = found[contest_id]
            if contest and contest.phase(now) == Phase.ENDED and 0 <= problem_no < len(contest.problems):
                unit_id = contest.problems[problem_no].unit_id
                answered[unit_id] += 1
                right[unit_id] += int(correct)
        return right, answered

    # ----------------------------------------------------------------- news

    def _news(self, learner: Learner, since: float) -> Iterator[News]:
        """What happened to this student; the caller keeps what is newer than ``since``."""
        yield from self._new_marks(learner.student_id)
        for q in self.ctx.class_questions.list(learner.class_section_id):
            if q.student_id == learner.student_id and q.answer:
                yield News(NewsKind.ANSWER, q.answer.answered_at, link="#practice/questions")
        for note in self.ctx.work_notes.for_student(learner.student_id):
            yield News(NewsKind.NOTE, note.written_at, link="#mywork")
        yield from self._new_work(learner)
        for contest, phase in self.contests.for_learner(learner):
            link = f"#contest/{contest.id}"
            if phase != Phase.ENDED:
                yield News(NewsKind.CONTEST, contest.created_at, contest.title, link=link)
            elif contest.ends_at > since and self._took(learner.student_id, contest.id):
                yield News(NewsKind.RESULTS, contest.ends_at, contest.title, link=link)
        for badge in self.awards.badges_by_student(learner.class_section_id, learner.student_id)[learner.student_id]:
            yield News(NewsKind.BADGE, badge.earned_at, link="#progress")

    def _new_marks(self, student_id: str) -> Iterator[News]:
        section = self._school_class(student_id)
        if section is None:
            return
        subjects = {s.id: s for s in self.ctx.subjects.list() if s.active}
        terms = {t.id for t in self._terms_so_far(section)}
        for subject_id, term_id, at in self.ctx.my_progress.locked_sheets(section.id):
            if subject_id in subjects and term_id in terms:
                subject = subjects[subject_id]
                yield News(NewsKind.MARKS, at, subject.name_en, subject.name_am, "#progress")

    def _new_work(self, learner: Learner) -> Iterator[News]:
        set_at = self.ctx.my_progress.work_set_at(learner.class_section_id)
        for work in self.learning.student_home(learner):
            if work.assignment.id in set_at and not work.status.done:
                opened = work.assignment.opens_on      # work prepared ahead is new on the day it opens
                at = max(set_at[work.assignment.id], datetime.combine(opened, time.min).timestamp() if opened else 0.0)
                yield News(NewsKind.WORK, at, work.assignment.title, link=work_link(work.assignment))

    def _took(self, student_id: str, contest_id: str) -> bool:
        return any(not s.practice for s in self.ctx.contests.submissions(contest_id, student_id))

    # -------------------------------------------------------------- helpers

    @staticmethod
    def _student(learner: Learner | None) -> str:
        if learner is None or not learner.student_id:
            raise PermissionDenied("Sign in to see your progress")
        return learner.student_id

    def _school_class(self, student_id: str) -> ClassSection | None:
        """Marks and attendance belong to the school class, also while the student is in a tutoring group."""
        return next((c for c in self.auth.classes_of(student_id) if not c.is_group), None)

    def _terms_so_far(self, section: ClassSection | None) -> list[Term]:
        year = self.ctx.years.get(section.academic_year_id) if section else None
        started = [t for t in year.terms if t.starts_on <= self.ctx.clock.today()] if year else []
        return sorted(started, key=lambda t: -t.sequence)


def work_link(a: Assignment) -> str:
    """The page of the student app where this work is done."""
    if a.kind == AssignmentKind.EXERCISES:
        return f"#work/{a.id}"
    unit = f"#unit/{quote(a.unit_id, safe='')}"
    return f"{unit}/quiz" if a.kind == AssignmentKind.QUIZ else f"{unit}/lessons/{quote(a.section_id or '', safe='')}"
