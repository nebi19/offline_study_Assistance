"""Composition root: the one place where concrete classes are chosen and wired.

Inner layers only see interfaces (``application/ports.py``). Swapping storage,
the clock or the password hasher, in production or in tests, happens here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .application.school.academic import AcademicService
from .application.school.audit import AuditService
from .application.school.attendance import AttendanceService
from .application.school.awards import AwardsService
from .application.school.early_warning import EarlyWarningService
from .application.school.mistakes import MistakesService
from .application.school.highlights import HighlightsService
from .application.school.report_cards import ReportCardService
from .application.school.auth import AuthService
from .application.ports import CurriculumCatalog
from .application.school.context import SchoolContext
from .application.school.gradebook import GradebookService
from .application.school.insights import InsightsService
from .application.school.learning import LearningService
from .application.school.live_quiz import LiveQuizService
from .application.school.live_results import LiveResultsService
from .application.school.question_bank import QuestionBankService
from .application.school.setup import SetupService
from .application.school.staff import StaffService
from .application.school.system import SystemService
from .application.school.students import StudentAuthService, StudentService
from .application.school.contests import ContestService
from .application.school.mastery import MasteryService
from .application.school.peer_groups import PeerGroupService
from .application.school.lesson_plans import LessonPlanService
from .application.school.readiness import ReadinessService
from .application.school.coverage import CoverageService
from .application.school.class_questions import ClassQuestionService
from .application.school.daily_problem import DailyProblemService
from .application.school.packs import PackService
from .application.school.my_work import MyWorkService
from .application.school.my_progress import MyProgressService
from .application.school.tutoring import TutoringService
from .application.school.answers import AnswersService
from .application.school.review import ReviewService
from .infrastructure.backups import BackupStore
from .infrastructure.curriculum_catalog import StaticCatalog
from .infrastructure.db.engine import SQLiteEngine
from .infrastructure.jobs import ThreadJobQueue
from .infrastructure.live_games import InMemoryLiveGames
from .infrastructure.school.live_results import SqlLiveResultRepository
from .infrastructure.school.attendance import SqlAttendanceRepository
from .infrastructure.school.contests import SqlContestRepository
from .infrastructure.school.peer_groups import SqlPeerGroupRepository
from .infrastructure.school.lesson_plans import SqlLessonPlanRepository
from .infrastructure.school.coverage import SqlCoverageRepository
from .infrastructure.school.class_questions import SqlClassQuestionRepository
from .infrastructure.school.daily_problem import SqlDailyProblemRepository
from .infrastructure.school.my_work import SqlMyWorkRepository
from .infrastructure.school.my_progress import SqlMyProgressRepository
from .infrastructure.school.review import SqlReviewRepository
from .infrastructure.school.work_notes import SqlWorkNoteRepository
from .infrastructure.question_generator import NoGenerator, NoLessonPlanWriter
from .infrastructure.school import repositories as repo
from .infrastructure.school.activity import SqlActivityRepository
from .infrastructure.school.gradebook import SqlGradebookRepository
from .infrastructure.school.system import SqlPrivacyRepository, SqlSystemState
from .infrastructure.security import ScryptPasswordHasher, SecureTokens, SystemClock, UuidGenerator


@dataclass(frozen=True)
class SchoolServices:
    setup: SetupService
    auth: AuthService
    academic: AcademicService
    staff: StaffService
    audit: AuditService
    students: StudentService
    student_auth: StudentAuthService
    learning: LearningService
    live_quiz: LiveQuizService
    live_results: LiveResultsService
    question_bank: QuestionBankService
    insights: InsightsService
    awards: AwardsService
    highlights: HighlightsService
    report_cards: ReportCardService
    attendance: AttendanceService
    tutoring: TutoringService
    contests: ContestService
    mastery: MasteryService
    peer_groups: PeerGroupService
    lesson_plans: LessonPlanService
    readiness: ReadinessService
    coverage: CoverageService
    class_questions: ClassQuestionService
    daily_problem: DailyProblemService
    packs: PackService
    my_work: MyWorkService
    my_progress: MyProgressService
    answers: AnswersService
    review: ReviewService
    early_warning: EarlyWarningService
    mistakes: MistakesService
    gradebook: GradebookService
    system: SystemService


def build_school_context(db: SQLiteEngine, catalog: CurriculumCatalog | None = None, **overrides: object) -> SchoolContext:
    parts: dict[str, object] = dict(
        tx=db,
        clock=SystemClock(),
        ids=UuidGenerator(),
        hasher=ScryptPasswordHasher(),
        tokens=SecureTokens(),
        schools=repo.SqlSchoolRepository(db),
        years=repo.SqlAcademicYearRepository(db),
        subjects=repo.SqlSubjectRepository(db),
        classes=repo.SqlClassSectionRepository(db),
        staff=repo.SqlStaffRepository(db),
        teaching=repo.SqlTeachingAssignmentRepository(db),
        sessions=repo.SqlSessionRepository(db),
        audit=repo.SqlAuditLog(db),
        students=repo.SqlStudentRepository(db),
        student_sessions=repo.SqlStudentSessionRepository(db),
        learning=repo.SqlLearningRepository(db),
        catalog=catalog or StaticCatalog(),
        activity=SqlActivityRepository(db),
        gradebook=SqlGradebookRepository(db),
        backups=BackupStore(db, Path(db.path).parent / "backups"),
        state=SqlSystemState(db),
        privacy=SqlPrivacyRepository(db),
        bank=repo.SqlQuestionBankRepository(db),
        generator=NoGenerator(),
        jobs=ThreadJobQueue(),
        live_games=InMemoryLiveGames(),
        live_results=SqlLiveResultRepository(db),
        attendance=SqlAttendanceRepository(db),
        contests=SqlContestRepository(db),
        peer_groups=SqlPeerGroupRepository(db),
        lesson_plans=SqlLessonPlanRepository(db),
        lesson_writer=NoLessonPlanWriter(),
        coverage=SqlCoverageRepository(db),
        class_questions=SqlClassQuestionRepository(db),
        daily_problem=SqlDailyProblemRepository(db),
        my_work=SqlMyWorkRepository(db),
        my_progress=SqlMyProgressRepository(db),
        work_notes=SqlWorkNoteRepository(db),
        reviews=SqlReviewRepository(db),
    )
    parts.update(overrides)
    return SchoolContext(**parts)  # type: ignore[arg-type]


def build_school_services(
    db: SQLiteEngine, catalog: CurriculumCatalog | None = None, **overrides: object
) -> SchoolServices:
    ctx = build_school_context(db, catalog, **overrides)
    question_bank = QuestionBankService(ctx)
    awards = AwardsService(ctx)
    gradebook = GradebookService(ctx)
    student_auth = StudentAuthService(ctx)
    mastery = MasteryService(ctx)
    learning = LearningService(ctx)
    contests = ContestService(ctx, student_auth)
    readiness = ReadinessService(ctx)
    return SchoolServices(
        setup=SetupService(ctx),
        auth=AuthService(ctx),
        academic=AcademicService(ctx),
        staff=StaffService(ctx),
        audit=AuditService(ctx),
        students=StudentService(ctx),
        student_auth=student_auth,
        learning=learning,
        question_bank=question_bank,
        live_quiz=LiveQuizService(ctx, question_bank),
        live_results=LiveResultsService(ctx),
        insights=InsightsService(ctx),
        awards=awards,
        highlights=HighlightsService(ctx, awards),
        gradebook=gradebook,
        report_cards=ReportCardService(ctx, gradebook),
        attendance=AttendanceService(ctx),
        tutoring=TutoringService(ctx, student_auth),
        contests=contests,
        mastery=mastery,
        peer_groups=PeerGroupService(ctx, mastery),
        lesson_plans=LessonPlanService(ctx),
        readiness=readiness,
        coverage=CoverageService(ctx),
        class_questions=ClassQuestionService(ctx, learning),
        daily_problem=DailyProblemService(ctx),
        packs=PackService(ctx),
        my_work=MyWorkService(ctx, learning, student_auth),
        my_progress=MyProgressService(ctx, student_auth, learning, contests, awards, readiness),
        answers=AnswersService(ctx),
        review=ReviewService(ctx, learning),
        early_warning=EarlyWarningService(ctx, gradebook),
        mistakes=MistakesService(ctx),
        system=SystemService(ctx),
    )
