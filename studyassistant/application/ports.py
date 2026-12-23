"""Ports: what the use cases need from the outside world, as interfaces.

The application layer depends only on these protocols. The infrastructure
layer implements them (SQLite, scrypt, the system clock); tests can swap in
fakes. This is what lets storage change later (for example a sync hub on
PostgreSQL) without touching the use cases.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

from ..domain.school.entities import (
    AcademicYear,
    ClassSection,
    School,
    Staff,
    Subject,
    TeachingAssignment,
)
from ..domain.school.gradebook import Cell, Component, MarkSource, SheetStatus
from ..domain.school.attendance import Entry, Mark, Summary
from ..domain.school.class_questions import Answer, ClassQuestion
from ..domain.school.contests import Contest, Submission
from ..domain.school.contests import Entry as ContestEntry
from ..domain.school.coverage import Taught
from ..domain.school.daily_problem import DailyAnswer, DailyProblem
from ..domain.school.daily_problem import Tally as DailyTally
from ..domain.school.my_progress import Visit
from ..domain.school.peer_groups import PeerGroup
from ..domain.school.lesson_plans import Draft, LessonPlan
from ..domain.school.report_cards import Remark
from ..domain.school.insights import Tally
from ..domain.school.review import Answered, Card
from ..domain.school.learning import Assignment, CatalogUnit, Mistake
from ..domain.school.live_quiz import GameResult, LiveGame, PlayedGame
from ..domain.school.my_work import ContestResult, ExerciseTry, QuizAnswer, QuizAttempt
from ..domain.school.question_bank import BankQuestion, QuestionStatus
from ..domain.school.students import EnrolledStudent, Enrollment, EnrollmentStatus, Student

# --------------------------------------------------------------- services


class Clock(Protocol):
    def now(self) -> float: ...  # Unix seconds

    def today(self) -> date: ...


class IdGenerator(Protocol):
    def new_id(self) -> str: ...


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password: str, hashed: str) -> bool: ...


class TokenService(Protocol):
    def new_token(self) -> str: ...

    def digest(self, token: str) -> str: ...  # what is stored; the token itself never is

    def new_pin(self, digits: int) -> str: ...

    def new_password(self, length: int) -> str: ...  # a temporary password, easy to read off a card


class Transactions(Protocol):
    def transaction(self) -> AbstractContextManager[None]: ...


# ----------------------------------------------------------- repositories


class SchoolRepository(Protocol):
    def get(self) -> School | None: ...

    def save(self, school: School) -> None: ...


class AcademicYearRepository(Protocol):
    def add(self, year: AcademicYear) -> None: ...

    def get(self, year_id: str) -> AcademicYear | None: ...

    def by_ec_year(self, ec_year: int) -> AcademicYear | None: ...

    def list(self) -> list[AcademicYear]: ...

    def set_current(self, year_id: str) -> None: ...


class SubjectRepository(Protocol):
    def add(self, subject: Subject) -> None: ...

    def get(self, subject_id: str) -> Subject | None: ...

    def by_code(self, code: str) -> Subject | None: ...

    def list(self) -> list[Subject]: ...


class ClassSectionRepository(Protocol):
    def add(self, section: ClassSection) -> None: ...

    def get(self, section_id: str) -> ClassSection | None: ...

    def find(self, year_id: str, grade: str, name: str) -> ClassSection | None: ...

    def list(self, year_id: str) -> list[ClassSection]: ...  # school classes only, never tutoring groups

    def save(self, section: ClassSection) -> None: ...

    def groups(self, year_id: str, owner_staff_id: str | None = None) -> list[ClassSection]: ...

    def by_code(self, code: str) -> ClassSection | None: ...

    def group_names(self, year_id: str) -> set[str]: ...

    def remove(self, section_id: str) -> None: ...  # tutoring groups only


@dataclass(frozen=True)
class Credentials:
    staff: Staff
    password_hash: str
    failed_logins: int
    locked_until: float | None


class StaffRepository(Protocol):
    def add(self, staff: Staff, password_hash: str) -> None: ...

    def get(self, staff_id: str) -> Staff | None: ...

    def by_username(self, username: str) -> Staff | None: ...

    def credentials(self, username: str) -> Credentials | None: ...

    def list(self) -> list[Staff]: ...

    def count(self) -> int: ...

    def save(self, staff: Staff) -> None: ...  # name, roles, active, must_change_password

    def set_password(self, staff_id: str, password_hash: str, must_change: bool) -> None: ...

    def record_login(self, staff_id: str, *, success: bool, at: float, locked_until: float | None) -> None: ...

    def count_active_with_role(self, role: str) -> int: ...


class TeachingAssignmentRepository(Protocol):
    def add(self, assignment: TeachingAssignment) -> None: ...

    def exists(self, staff_id: str, class_section_id: str, subject_id: str) -> bool: ...

    def remove(self, assignment_id: str) -> bool: ...

    def list(self, *, staff_id: str | None = None, class_section_id: str | None = None) -> list[TeachingAssignment]: ...


@dataclass(frozen=True)
class StudentCredentials:
    student: Student
    password_hash: str | None
    failed_logins: int
    locked_until: float | None
    must_change_password: bool


class StudentRepository(Protocol):
    def add(self, student: Student) -> None: ...

    def get(self, student_id: str) -> Student | None: ...

    def save(self, student: Student) -> None: ...  # name, sex, guardian

    def enroll(self, enrollment: Enrollment) -> None: ...

    def end_enrollment(self, enrollment_id: str, status: EnrollmentStatus, at: float) -> None: ...

    def active_enrollment(self, student_id: str, academic_year_id: str) -> Enrollment | None: ...

    def in_class(self, class_section_id: str) -> list[EnrolledStudent]: ...  # active only, by roster number; group members too

    def add_member(self, group_id: str, student_id: str, at: float) -> None: ...

    def remove_member(self, group_id: str, student_id: str) -> None: ...

    def add_guest(self, student: Student, tutor_id: str) -> None: ...

    def guest_of(self, student_id: str) -> str | None: ...  # the tutor who added a guest learner

    def remove_guest_if_alone(self, student_id: str) -> bool: ...

    def by_roster_no(self, class_section_id: str, roster_no: int) -> EnrolledStudent | None: ...

    def credentials(self, student_id: str) -> StudentCredentials | None: ...

    def by_login_id(self, login_id: str) -> StudentCredentials | None: ...

    def set_password(self, student_id: str, password_hash: str | None, *, temporary: bool) -> None: ...

    def record_login_attempt(self, student_id: str, *, success: bool, locked_until: float | None) -> None: ...

    def memberships(self, student_id: str) -> list[str]: ...  # tutoring groups the student is in

    def count_in_class(self, class_section_id: str) -> int: ...


class StudentSessionRepository(Protocol):
    def add(self, token_hash: str, student_id: str, class_section_id: str, created_at: float, expires_at: float) -> None: ...

    def find(self, token_hash: str, now: float) -> tuple[str, str] | None: ...  # (student_id, class_section_id)

    def remove(self, token_hash: str) -> None: ...

    def remove_for_student(self, student_id: str) -> None: ...


class SessionRepository(Protocol):
    def add(self, token_hash: str, staff_id: str, created_at: float, expires_at: float) -> None: ...

    def staff_id_for(self, token_hash: str, now: float) -> str | None: ...

    def remove(self, token_hash: str) -> None: ...

    def remove_for_staff(self, staff_id: str) -> None: ...


@dataclass(frozen=True)
class AuditEntry:
    id: int
    at: float
    actor_staff_id: str | None
    action: str
    target_type: str
    target_id: str
    details: dict


class AuditLog(Protocol):
    def record(
        self,
        actor_staff_id: str | None,
        action: str,
        target_type: str = "",
        target_id: str = "",
        details: dict | None = None,
        *,
        at: float,
    ) -> None: ...

    def recent(self, limit: int = 100, before_id: int | None = None) -> Iterator[AuditEntry]: ...


# ------------------------------------------------------------------ learning


class CurriculumCatalog(Protocol):
    """The textbook units the app can teach (read from the search index)."""

    def units(self) -> list[CatalogUnit]: ...

    def unit(self, unit_id: str) -> CatalogUnit | None: ...


@dataclass(frozen=True)
class QuizResult:
    student_id: str | None
    assignment_id: str | None
    unit_id: str
    score: int
    total: int
    submitted_at: float


@dataclass(frozen=True)
class ExerciseResult:
    right: bool  # at least one try was marked right
    at: float    # the last try


@dataclass(frozen=True)
class UnitActivity:
    unit_id: str
    questions: int = 0
    unanswered: int = 0
    quiz_attempts: int = 0
    quiz_average: float | None = None
    exercises_checked: int = 0
    exercises_correct: int = 0


@dataclass(frozen=True)
class WorkNote:
    """A teacher's note to one student about one piece of class work."""

    assignment_id: str
    student_id: str
    staff_id: str | None    # None: the teacher's account is gone
    text: str
    written_at: float


class WorkNoteRepository(Protocol):
    def save(self, note: WorkNote) -> None: ...

    def remove(self, assignment_id: str, student_id: str) -> None: ...

    def for_assignment(self, assignment_id: str) -> list[WorkNote]: ...

    def for_student(self, student_id: str) -> list[WorkNote]: ...  # newest first


class ReviewRepository(Protocol):
    def cards(self, student_id: str) -> list[Card]: ...

    def save(self, card: Card) -> None: ...

    def answered(self, student_id: str) -> list[Answered]:
        """What the student answered in exercises, quizzes, daily problems and live quizzes, where the verdict is sure."""
        ...


class LearningRepository(Protocol):
    # visibility
    def school_hidden_units(self) -> set[str]: ...

    def class_visibility(self, class_section_id: str) -> dict[str, bool]: ...

    def set_class_visibility(self, class_section_id: str, unit_id: str, hidden: bool | None, at: float) -> None: ...

    # assignments
    def add_assignment(self, assignment: Assignment, created_at: float) -> None: ...

    def get_assignment(self, assignment_id: str) -> Assignment | None: ...

    def assignments(self, class_section_id: str, include_archived: bool = False) -> list[Assignment]: ...

    def update_assignment(self, assignment: Assignment) -> None:
        """Save its title, note, days and whether it is archived; what the work is stays."""
        ...

    def archive_assignment(self, assignment_id: str) -> None: ...

    # progress
    def complete_section(self, student_id: str, section_id: str, unit_id: str, class_section_id: str, at: float) -> None: ...

    def completed_sections(self, class_section_id: str, student_id: str | None = None) -> dict[tuple[str, str], float]: ...

    def quiz_results(self, class_section_id: str, student_id: str | None = None) -> list[QuizResult]: ...

    def exercise_results(self, class_section_id: str, student_id: str | None = None) -> dict[tuple[str, str], ExerciseResult]:
        """Exercises tried, by (student_id, exercise key)."""
        ...

    def class_activity(self, class_section_id: str) -> list[UnitActivity]: ...

    def exercise_tallies(self, class_section_id: str) -> dict[tuple[str, str], tuple[int, int]]:
        """Textbook exercises by (student_id, unit_id): (right at least once, tried).
        Left out: answers the app could not judge, and those only the AI called wrong."""
        ...

    # By student, whatever class they were in (exam readiness spans years)
    def quiz_results_of(self, student_ids: list[str]) -> list[QuizResult]: ...

    def exercise_tallies_of(self, student_ids: list[str]) -> dict[tuple[str, str], tuple[int, int]]:
        """(student, unit) -> (exercises right at least once, exercises tried), over all classes.
        Left out: answers the app could not judge, and those only the AI called wrong."""
        ...

    def sections_read_by(self, student_ids: list[str]) -> set[tuple[str, str]]: ...  # (student, section)


# --------------------------------------------------------------- gradebook


class GradebookRepository(Protocol):
    def components(self, subject_id: str, grade: str, term_id: str) -> list[Component]: ...

    def save_components(self, subject_id: str, grade: str, term_id: str, components: list[Component]) -> None: ...

    def highest_marks(self, component_ids: list[str]) -> dict[str, float]: ...

    def marks(self, component_ids: list[str]) -> dict[tuple[str, str], Cell]: ...  # (component, student)

    def set_mark(self, component_id: str, student_id: str, score: float | None, source: MarkSource, by: str, at: float) -> None: ...

    def quiz_links(self, component_ids: list[str]) -> dict[str, list[str]]: ...

    def set_quiz_links(self, component_id: str, *, remove: list[str], add: list[str]) -> None: ...

    def sheet_status(self, class_id: str, subject_id: str, term_id: str) -> SheetStatus: ...

    def set_sheet_status(self, class_id: str, subject_id: str, term_id: str, status: SheetStatus, by: str, at: float) -> None: ...

    def remarks(self, class_id: str) -> dict[tuple[str, str], Remark]: ...  # (student, term)

    def set_remark(self, class_id: str, student_id: str, term_id: str, remark: Remark, by: str, at: float) -> None: ...


# ------------------------------------------------------------------ system


@dataclass(frozen=True)
class BackupFile:
    name: str
    kind: str  # daily | manual | before-restore
    created_at: float
    size: int


@dataclass(frozen=True)
class UsbDrive:
    path: str
    name: str
    free: int


class Backups(Protocol):
    def create(self, kind: str, keep: str = "") -> BackupFile: ...

    def list(self) -> list[BackupFile]: ...  # newest first

    def path(self, name: str) -> Path: ...

    def check(self, path: Path) -> str: ...  # the school's name; refuses damaged or foreign files

    def restore(self, path: Path) -> None: ...

    def drives(self) -> list[UsbDrive]: ...

    def copy_to(self, name: str, drive: str) -> str: ...


class SystemState(Protocol):
    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str, at: float) -> None: ...


class PrivacyRepository(Protocol):
    def delete_student(self, student_id: str) -> None: ...

    def forget_activity_before(self, at: float) -> int: ...

    def end_all_sessions(self) -> None: ...

    def without_class(self, year_id: str) -> list[Student]: ...


# --------------------------------------------------------- activity reports


@dataclass(frozen=True)
class AskedQuestion:
    unit_id: str
    section_id: str | None
    question: str
    answered: bool


@dataclass(frozen=True)
class ClassTotals:
    questions: int = 0
    unanswered: int = 0
    quizzes: int = 0
    quiz_average: float | None = None
    exercises: int = 0
    active_students: int = 0
    visits: int = 0
    last_activity: float | None = None


class ActivityRepository(Protocol):
    """Reads learning activity for reports; times are Unix seconds, [low, high)."""

    def section_tallies(self, class_id: str, low: float, high: float,
                        student_id: str | None = None) -> dict[tuple[str, str | None], Tally]: ...

    def unit_tallies(self, low: float, high: float, class_ids: list[str]) -> dict[str, Tally]: ...

    def section_reads(self, class_id: str, low: float, high: float, student_id: str | None = None) -> dict[str, int]: ...

    def asked(self, class_id: str, low: float, high: float, student_id: str | None = None) -> list[AskedQuestion]: ...

    def last_active(self, class_id: str) -> dict[str, float]: ...

    def class_totals(self, low: float, high: float) -> dict[str, ClassTotals]: ...

    def assignment_counts(self, low: float, high: float) -> dict[str, int]: ...

    def staff_work(self, low: float, high: float) -> dict[str, dict[str, int]]: ...

    def last_login(self, staff_id: str) -> float | None: ...

    # lab visits of signed-in students
    def start_visit(self, student_id: str, class_id: str, at: float) -> None: ...

    def touch_visit(self, student_id: str, at: float) -> None: ...

    def visits_since(self, class_id: str, since: float) -> dict[str, tuple[float, float]]: ...  # student: (first, last seen)

    def visit_count(self, student_id: str, low: float, high: float) -> int: ...

    def practice_days(self, low: float, high: float, class_id: str | None = None,
                      student_id: str | None = None) -> dict[date, int]:
        """Quizzes, exercise checks and lessons finished per local day (the whole school if no class or student)."""
        ...

    def practice_days_by_student(self, low: float, high: float, class_id: str) -> dict[str, dict[date, int]]: ...

    def mistakes(self, student_id: str, limit: int) -> list[Mistake]: ...  # newest first


# ------------------------------------------------------------- question bank


class QuestionBankRepository(Protocol):
    def add(self, question: BankQuestion, at: float) -> bool:
        """False (and nothing saved) if the unit already has this question."""
        ...

    def get(self, question_id: str) -> BankQuestion | None: ...

    def save(self, question: BankQuestion, at: float) -> None: ...

    def list(self, unit_id: str, status: QuestionStatus | None = None) -> list[BankQuestion]: ...

    def counts(self) -> dict[str, dict[str, int]]:
        """Per unit: number of questions by status."""
        ...


class QuestionGenerator(Protocol):
    """Writes checked multiple-choice questions for a unit (the AI model)."""

    def generate(self, unit_id: str, count: int) -> list[dict]: ...


@dataclass(frozen=True)
class Job:
    id: str
    kind: str
    target: str
    state: str          # queued | running | done | failed
    message: str = ""
    created_at: float = 0.0


class JobQueue(Protocol):
    """Slow work (the AI model) done one job at a time, in the background."""

    def submit(self, kind: str, target: str, work) -> Job: ...

    def jobs(self) -> list[Job]: ...


class LiveGameStore(Protocol):
    """Live class quizzes being played. They last a lesson, so memory is enough."""

    def add(self, game: LiveGame) -> None: ...

    def get(self, game_id: str) -> LiveGame | None: ...

    def by_code(self, code: str) -> LiveGame | None: ...

    def all(self) -> list[LiveGame]: ...

    def remove(self, game_id: str) -> None: ...


class LiveResultRepository(Protocol):
    """Finished live quizzes, kept so students and teachers can look back. Newest first."""

    def save(self, result: GameResult) -> bool: ...  # False: this game was saved before (nothing changes)

    def get(self, game_id: str) -> GameResult | None: ...

    def for_class(self, class_section_id: str, limit: int = 50) -> list[GameResult]: ...

    def played_by(self, student_id: str) -> list[PlayedGame]: ...


# ------------------------------------------------------------------ attendance


class AttendanceRepository(Protocol):
    def day(self, class_id: str, day: date) -> dict[str, Entry]: ...  # by student; empty: not taken

    def save_day(self, class_id: str, day: date, entries: dict[str, Entry], by: str, at: float) -> None: ...

    def summaries(self, class_id: str, low: date, high: date) -> dict[str, Summary]: ...  # by student, both days included

    def days_taken(self, class_id: str, low: date, high: date) -> list[date]: ...


class ContestRepository(Protocol):
    def add(self, contest: Contest) -> None: ...

    def get(self, contest_id: str) -> Contest | None: ...

    def list(self, class_ids: set[str] | None = None) -> list[Contest]: ...  # newest first; None: all

    def end_early(self, contest_id: str, at: float) -> None: ...

    def delete(self, contest_id: str) -> None: ...

    def enter(self, contest_id: str, student_id: str, class_section_id: str, at: float) -> None: ...  # once

    def entries(self, contest_id: str) -> list[ContestEntry]: ...

    def entered_by(self, student_id: str) -> dict[str, ContestEntry]: ...  # by contest, whatever class they are in now

    def set_finished(self, contest_id: str, student_id: str, at: float | None) -> None: ...  # None: may continue

    def answer(self, contest_id: str, submission: Submission) -> None: ...  # replaces a different choice

    def submissions(self, contest_id: str, student_id: str | None = None) -> list[Submission]: ...

    def official_answers(self, student_ids: list[str]) -> list[tuple[str, str, int, bool]]: ...


class PeerGroupRepository(Protocol):
    """1-to-5 groups of a class. The leader is one of the members."""

    def replace(self, class_section_id: str, groups: list[PeerGroup], created_by: str, at: float) -> None: ...

    def list(self, class_section_id: str) -> list[PeerGroup]: ...  # by number

    def get(self, group_id: str) -> PeerGroup | None: ...

    def move(self, class_section_id: str, student_id: str, group_id: str) -> None: ...

    def set_leader(self, group_id: str, student_id: str | None) -> None: ...


class LessonPlanRepository(Protocol):
    def save(self, plan: LessonPlan) -> None: ...  # insert or update

    def get(self, plan_id: str) -> LessonPlan | None: ...

    def list(self, *, class_ids: set[str] | None = None, created_by: str | None = None) -> list[LessonPlan]: ...

    def delete(self, plan_id: str) -> None: ...


class LessonPlanWriter(Protocol):
    """Writes a first draft of a lesson plan from a textbook section (the AI model)."""

    def write(self, section_id: str, period_minutes: int) -> Draft: ...


class CoverageRepository(Protocol):
    """Syllabus coverage: sections taught, and units given their own finish date."""

    def taught(self, class_id: str) -> dict[str, Taught]: ...  # by textbook section

    def mark(self, class_id: str, section_ids: list[str], taught: Taught) -> None: ...  # insert or update

    def unmark(self, class_id: str, section_id: str) -> None: ...

    def finish_dates(self, class_id: str) -> dict[str, date]: ...  # by unit

    def set_finish_date(self, class_id: str, unit_id: str, day: date | None) -> None: ...  # None removes it


class ClassQuestionRepository(Protocol):
    """Questions students ask their teacher, per class or tutoring group."""

    def add(self, question: ClassQuestion) -> None: ...

    def get(self, question_id: str) -> ClassQuestion | None: ...

    def list(self, class_section_id: str) -> list[ClassQuestion]: ...  # oldest first

    def waiting_counts(self, class_ids: list[str]) -> dict[str, int]: ...  # only classes with some waiting

    def give_answer(self, question_id: str, answer: Answer) -> None: ...

    def edit_answer(self, answer: Answer) -> None: ...  # for every question that has it

    def delete(self, question_id: str) -> None: ...


class DailyProblemRepository(Protocol):
    """Daily problem and class league. Days include both ends; replaced problems are left out unless said."""

    def add(self, problem: DailyProblem) -> None: ...

    def on_day(self, grade: str, day: date) -> DailyProblem | None: ...

    def between(self, grade: str, low: date, high: date) -> list[DailyProblem]: ...  # newest first

    def last_used(self, grade: str) -> dict[str, float]: ...  # by bank question; replaced ones too

    def withdraw(self, problem_id: str, at: float) -> bool: ...  # False: somebody has answered it

    def answer(self, problem_id: str, answer: DailyAnswer) -> bool: ...  # False: already answered

    def answer_of(self, problem_id: str, student_id: str) -> DailyAnswer | None: ...

    def has_answers(self, problem_id: str) -> bool: ...

    def days_answered(self, student_id: str | None = None) -> set[date]: ...  # None: by anyone at the school

    def tallies(self, grade: str, class_ids: list[str], low: date, high: date) -> dict[str, DailyTally]:
        """Per class: the answers of the students who are in it now. Classes without answers are left out."""
        ...


class MyWorkRepository(Protocol):
    """Everything one student did, in whatever class or year. Times are Unix seconds, [low, high)."""

    def quiz_attempts(self, student_id: str) -> list[QuizAttempt]: ...

    def quiz_attempt(self, student_id: str, attempt_id: int) -> QuizAttempt | None: ...  # None: not this student's

    def quiz_answers(self, attempt_id: int) -> list[QuizAnswer]: ...  # in the order of the quiz

    def exercise_tries(self, student_id: str, low: float | None = None, high: float | None = None) -> list[ExerciseTry]: ...

    def sections_read(self, student_id: str) -> list[tuple[str, str, float]]: ...  # (section, unit, when)

    def contest_entries(self, student_id: str) -> dict[str, ContestResult]: ...  # by contest

    def daily_answers(self, student_id: str, problem_id: str | None = None) -> list[tuple[DailyProblem, DailyAnswer]]: ...

    def answered_questions(self, student_id: str) -> list[ClassQuestion]: ...

    def joined(self, student_id: str) -> dict[str, float]: ...  # when they joined each class and group they are in now


class MyProgressRepository(Protocol):
    """What one student sees about themselves. Every query is for one student or their class, never other students."""

    def last_visit(self, student_id: str, class_id: str) -> Visit | None: ...

    def save_visit(self, student_id: str, class_id: str, visit: Visit) -> None: ...

    def scores(self, student_id: str, component_ids: list[str]) -> dict[str, float]: ...  # locked or not: check first

    def locked_sheets(self, class_id: str) -> list[tuple[str, str, float]]: ...  # (subject, term, when)

    def attendance(self, student_id: str, low: date, high: date) -> list[tuple[date, Mark]]: ...  # school classes only

    def work_set_at(self, class_id: str) -> dict[str, float]: ...  # when each open assignment was set
