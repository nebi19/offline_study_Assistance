"""Class contests and exam mode (see domain/school/contests.py).

Teachers set a contest for their classes from approved bank questions; it
opens and closes by itself. Students who are signed in take it on their
page, may change their answers until they hand in, and can look back at every
contest they entered, also after changing class. While an exam-mode contest
runs, the rest of the student page is closed for its classes (``exam_for``),
for those who have handed in too (others are still working), and for anyone
using the app without a class.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from ...domain.school.contests import (
    Contest,
    Entrant,
    Entry,
    Phase,
    Problem,
    ProblemStats,
    Standing,
    Submission,
    option_order,
    problem_stats,
    standings,
)
from ...domain.school.entities import Staff
from ...domain.school.question_bank import QuestionStatus
from ...domain.school.roles import Permission, Role
from .context import SchoolContext, require
from .students import Learner, StudentAuthService

SHOWN_DAYS_AFTER = 30          # ended contests stay on the student page this long
SHOWN_DAYS_BEFORE = 14         # upcoming ones appear this far ahead


@dataclass(frozen=True)
class ContestInput:
    title: str
    class_ids: list[str]
    question_ids: list[str]
    starts_at: float
    duration_minutes: int
    exam_mode: bool = True


@dataclass(frozen=True)
class Board:
    """The teacher's view: who is taking part, the standings, and how each problem went."""

    contest: Contest
    phase: Phase
    class_labels: dict[str, str]
    standings: list[Standing]
    problems: list[ProblemStats]
    entries: dict[str, Entry]       # by student: those who opened it
    not_started: list[Entrant]      # of the contest's classes
    can_manage: bool                # end it, or let a student continue


@dataclass(frozen=True)
class StudentView:
    contest: Contest
    phase: Phase
    student_id: str
    entry: Entry | None                     # None: did not take part
    answers: dict[int, Submission]          # official, by problem
    practice: dict[int, Submission]         # after the end
    standing: Standing | None = None
    standings: list[Standing] | None = None  # for everyone once it has ended

    def options(self, problem_no: int) -> list[int]:
        return option_order(self.contest.id, self.student_id, problem_no, len(self.contest.problems[problem_no].options))


class ContestService:
    def __init__(self, ctx: SchoolContext, auth: StudentAuthService) -> None:
        self.ctx = ctx
        self.auth = auth

    def now(self) -> float:
        """The server's time: pages count down from this, not from the device's clock."""
        return self.ctx.clock.now()

    # ------------------------------------------------------------- teacher

    def create(self, actor: Staff, data: ContestInput) -> Contest:
        require(actor, Permission.UNITS_MANAGE)
        for class_id in data.class_ids:
            self.ctx.require_class(actor, Permission.UNITS_MANAGE, class_id)
        if data.starts_at < self.ctx.clock.now() - 60:
            raise ValidationFailed("The start is in the past")
        problems = []
        for question_id in data.question_ids:
            q = self.ctx.bank.get(question_id)
            if q is None or q.status != QuestionStatus.APPROVED:
                raise ValidationFailed("Only approved questions from the question bank can be contest problems")
            problems.append(Problem(q.id, q.unit_id, q.question, tuple(q.options), q.answer_index, q.explanation))
        contest = Contest(self.ctx.ids.new_id(), data.title, actor.id, data.starts_at, data.duration_minutes,
                          data.exam_mode, tuple(problems), tuple(data.class_ids), self.ctx.clock.now())
        with self.ctx.tx.transaction():
            self.ctx.contests.add(contest)
            self.ctx.log(actor, "contest.created", "contest", contest.id, title=contest.title,
                         classes=len(contest.class_ids), problems=len(problems), exam_mode=contest.exam_mode)
        return contest

    def list(self, actor: Staff) -> list[tuple[Contest, Phase]]:
        require(actor, Permission.UNITS_MANAGE)
        now = self.ctx.clock.now()
        return [(c, c.phase(now)) for c in self.ctx.contests.list(self._visible(actor)) if self._may_see(actor, c)]

    def board(self, actor: Staff, contest_id: str) -> Board:
        contest = self._seen(actor, contest_id)
        subs = self.ctx.contests.submissions(contest.id)
        labels = {cid: (c.label if (c := self.ctx.classes.get(cid)) else "") for cid in contest.class_ids}
        entries = {e.student_id: e for e in self.ctx.contests.entries(contest.id)}
        not_started = {e.student.id: Entrant(e.student.id, e.student.full_name, labels[cid])
                       for cid in contest.class_ids for e in self.ctx.students.in_class(cid) if e.student.id not in entries}
        return Board(contest, contest.phase(self.ctx.clock.now()), labels, standings(contest, self._entrants(contest), subs),
                     problem_stats(contest, subs), entries, list(not_started.values()), self._may_manage(actor, contest))

    def end_now(self, actor: Staff, contest_id: str) -> Contest:
        contest = self._managed(actor, contest_id)
        now = self.ctx.clock.now()
        if contest.phase(now) == Phase.ENDED:
            raise Conflict("This contest has already ended")
        with self.ctx.tx.transaction():
            self.ctx.contests.end_early(contest.id, now)
            self.ctx.log(actor, "contest.ended_early", "contest", contest.id)
        return self.ctx.contests.get(contest.id)

    def reopen(self, actor: Staff, contest_id: str, student_id: str) -> None:
        """Let one student who handed in continue, while there is time left."""
        contest = self._managed(actor, contest_id)
        if contest.phase(self.ctx.clock.now()) != Phase.RUNNING:
            raise Conflict("The time is up. Nobody can continue.")
        entry = next((e for e in self.ctx.contests.entries(contest.id) if e.student_id == student_id), None)
        if entry is None or entry.finished_at is None:
            raise NotFound("This student has not handed in")
        with self.ctx.tx.transaction():
            self.ctx.contests.set_finished(contest.id, student_id, None)
            self.ctx.log(actor, "contest.reopened", "contest", contest.id, student=student_id)

    def delete(self, actor: Staff, contest_id: str) -> None:
        contest = self._managed(actor, contest_id)
        if contest.phase(self.ctx.clock.now()) != Phase.UPCOMING:
            raise Conflict("A contest that has started keeps its results. End it instead.")
        with self.ctx.tx.transaction():
            self.ctx.contests.delete(contest.id)
            self.ctx.log(actor, "contest.deleted", "contest", contest.id, title=contest.title)

    # ------------------------------------------------------------- student

    def for_learner(self, learner: Learner | None) -> list[tuple[Contest, Phase]]:
        """Contests of the student's classes, and those they entered from an earlier class:
        upcoming soon, running, or ended not long ago. Older ones still open (``view``)."""
        if learner is None:
            return []
        now = self.ctx.clock.now()
        found = {c.id: c for c in self.ctx.contests.list(self._learner_classes(learner))}
        for contest_id in self._entered(learner):
            if contest_id not in found:
                found[contest_id] = self.ctx.contests.get(contest_id)
        out = []
        for c in found.values():
            phase = c.phase(now)
            soon = c.starts_at - now <= SHOWN_DAYS_BEFORE * 86400
            recent = now - c.ends_at <= SHOWN_DAYS_AFTER * 86400
            if (phase == Phase.UPCOMING and soon) or phase == Phase.RUNNING or (phase == Phase.ENDED and recent):
                out.append((c, phase))
        order = {Phase.RUNNING: 0, Phase.UPCOMING: 1, Phase.ENDED: 2}
        return sorted(out, key=lambda x: (order[x[1]], x[0].starts_at if x[1] != Phase.ENDED else -x[0].ends_at))

    def finished(self, learner: Learner | None) -> set[str]:
        """The contests this student has handed in."""
        return {cid for cid, e in self._entered(learner).items() if e.finished_at is not None}

    def view(self, learner: Learner | None, contest_id: str) -> StudentView:
        """The student's page of a contest. Opening it while it runs enters them (they appear in the standings)."""
        student_id, contest, class_id = self._taking_part(learner, contest_id)
        now = self.ctx.clock.now()
        phase = contest.phase(now)
        if phase == Phase.RUNNING:
            self.ctx.contests.enter(contest.id, student_id, class_id, now)
        elif phase == Phase.ENDED:
            self._no_answers_during_an_exam(learner)
        entry = self._entered(learner).get(contest.id)
        subs = self.ctx.contests.submissions(contest.id, student_id)
        official = {s.problem_no: s for s in subs if not s.practice}
        practice = {s.problem_no: s for s in subs if s.practice}
        if phase != Phase.ENDED:
            return StudentView(contest, phase, student_id, entry, official, practice)
        table = standings(contest, self._entrants(contest), self.ctx.contests.submissions(contest.id))
        mine = next((s for s in table if s.entrant.student_id == student_id), None)
        return StudentView(contest, phase, student_id, entry, official, practice, mine, table)

    def answer(self, learner: Learner | None, contest_id: str, problem_no: int, shown_choice: int,
               practice: bool = False) -> Submission:
        """An official answer while the contest runs (a new one replaces the last), or practice after it ended.

        The caller says which one it means: an answer that arrives too late is
        refused, not quietly taken as practice.
        """
        student_id, contest, class_id = self._taking_part(learner, contest_id)
        now = self.ctx.clock.now()
        phase = contest.phase(now)
        if phase == Phase.UPCOMING:
            raise Conflict("The contest has not started yet")
        if practice and phase == Phase.RUNNING:
            raise Conflict("Practice opens when the contest has ended")
        if not practice and phase == Phase.ENDED:
            raise Conflict("The time is up. Answers can no longer change.")
        if practice:
            self._no_answers_during_an_exam(learner)
        if not 0 <= problem_no < len(contest.problems):
            raise NotFound("No such problem")
        problem = contest.problems[problem_no]
        order = option_order(contest.id, student_id, problem_no, len(problem.options))
        if not 0 <= shown_choice < len(order):
            raise ValidationFailed("Choose one of the options")
        choice = order[shown_choice]
        submission = Submission(student_id, problem_no, choice, choice == problem.answer_index, now, practice)
        with self.ctx.tx.transaction():
            if not practice:
                self.ctx.contests.enter(contest.id, student_id, class_id, now)
                if contest.id in self.finished(learner):
                    raise Conflict("You have handed in. Answers can no longer change.")
            self.ctx.contests.answer(contest.id, submission)
        return submission

    def finish(self, learner: Learner | None, contest_id: str) -> None:
        """Hand in before the time is up. The student cannot undo it (a teacher can: ``reopen``)."""
        student_id, contest, class_id = self._taking_part(learner, contest_id)
        now = self.ctx.clock.now()
        phase = contest.phase(now)
        if phase != Phase.RUNNING:
            raise Conflict("The contest has not started yet" if phase == Phase.UPCOMING else "The contest has already ended")
        with self.ctx.tx.transaction():
            self.ctx.contests.enter(contest.id, student_id, class_id, now)
            if contest.id not in self.finished(learner):          # pressed twice: the first time counts
                self.ctx.contests.set_finished(contest.id, student_id, now)

    def exam_for(self, learner: Learner | None) -> Contest | None:
        """The exam-mode contest that closes the rest of the student page for this learner, if any.

        Anyone using the app without a class is held back while any exam runs,
        so that "continue without a class" is no way around it. Handing in does
        not open the page again; but of two exams at once, one not handed in yet comes first.
        """
        now = self.ctx.clock.now()
        classes = self._learner_classes(learner) if learner else None
        running = [c for c in self.ctx.contests.list(classes) if c.exam_mode and c.phase(now) == Phase.RUNNING]
        if not running:
            return None
        done = self.finished(learner)
        return min(running, key=lambda c: c.id in done)

    # --------------------------------------------------------------- helpers

    def _learner_classes(self, learner: Learner) -> set[str]:
        classes = {learner.class_section_id}
        if learner.student_id:
            classes |= {c.id for c in self.auth.classes_of(learner.student_id)}
        return classes

    def _entered(self, learner: Learner | None) -> dict[str, Entry]:
        return self.ctx.contests.entered_by(learner.student_id) if learner and learner.student_id else {}

    def _no_answers_during_an_exam(self, learner: Learner | None) -> None:
        """An ended contest shows right answers, perhaps to a question of the running exam."""
        exam = self.exam_for(learner)
        if exam is not None:
            raise Conflict("An exam is running. Only the contest is open until it ends.", exam=exam.id, ends_at=exam.ends_at)

    def _taking_part(self, learner: Learner | None, contest_id: str) -> tuple[str, Contest, str]:
        """(student, contest, class): theirs through a class of now, or one they entered from an earlier class."""
        if learner is None or not learner.student_id:
            raise PermissionDenied("Sign in to take part in a contest")
        contest = self.ctx.contests.get(contest_id)
        entry = self._entered(learner).get(contest_id)
        mine = self._learner_classes(learner)
        if contest is None or not (entry or mine & set(contest.class_ids)):
            raise NotFound("Contest not found")
        if entry:
            return learner.student_id, contest, entry.class_section_id
        class_id = learner.class_section_id if learner.class_section_id in contest.class_ids else \
            next(c for c in contest.class_ids if c in mine)
        return learner.student_id, contest, class_id

    def _entrants(self, contest: Contest) -> list[Entrant]:
        out = []
        for entry in self.ctx.contests.entries(contest.id):
            student = self.ctx.students.get(entry.student_id)
            section = self.ctx.classes.get(entry.class_section_id)
            if student:
                out.append(Entrant(student.id, student.full_name, section.label if section else ""))
        return out

    def _visible(self, actor: Staff) -> set[str] | None:
        year = next((y for y in self.ctx.years.list() if y.is_current), None)
        mine = self.ctx.visible_class_ids(actor, year.id) if year else set()
        if mine is None:
            return None
        return mine | {g.id for g in (self.ctx.classes.groups(year.id, owner_staff_id=actor.id) if year else [])}

    def _may_see(self, actor: Staff, contest: Contest) -> bool:
        if contest.created_by == actor.id or actor.roles & {Role.ADMIN, Role.ACADEMIC_LEAD}:
            return True
        visible = self._visible(actor)
        return visible is None or bool(visible & set(contest.class_ids))

    def _seen(self, actor: Staff, contest_id: str) -> Contest:
        require(actor, Permission.UNITS_MANAGE)
        contest = self.ctx.contests.get(contest_id)
        if contest is None or not self._may_see(actor, contest):
            raise NotFound("Contest not found")
        return contest

    def _may_manage(self, actor: Staff, contest: Contest) -> bool:
        return contest.created_by == actor.id or Role.ADMIN in actor.roles

    def _managed(self, actor: Staff, contest_id: str) -> Contest:
        contest = self._seen(actor, contest_id)
        if not self._may_manage(actor, contest):
            raise PermissionDenied("Only the teacher who set this contest, or an administrator, can change it")
        return contest
