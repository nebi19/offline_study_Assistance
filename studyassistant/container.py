"""Composition root: the one place where concrete classes are chosen and wired.

Inner layers only see interfaces (``application/ports.py``). Swapping storage,
the clock or the password hasher, in production or in tests, happens here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .application.school.academic import AcademicService
from .application.school.audit import AuditService
from .application.school.auth import AuthService
from .application.ports import CurriculumCatalog
from .application.school.context import SchoolContext
from .application.school.gradebook import GradebookService
from .application.school.insights import InsightsService
from .application.school.learning import LearningService
from .application.school.question_bank import QuestionBankService
from .application.school.setup import SetupService
from .application.school.staff import StaffService
from .application.school.system import SystemService
from .application.school.students import StudentAuthService, StudentService
from .infrastructure.backups import BackupStore
from .infrastructure.curriculum_catalog import StaticCatalog
from .infrastructure.db.engine import SQLiteEngine
from .infrastructure.jobs import ThreadJobQueue
from .infrastructure.question_generator import NoGenerator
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
    question_bank: QuestionBankService
    insights: InsightsService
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
    )
    parts.update(overrides)
    return SchoolContext(**parts)  # type: ignore[arg-type]


def build_school_services(
    db: SQLiteEngine, catalog: CurriculumCatalog | None = None, **overrides: object
) -> SchoolServices:
    ctx = build_school_context(db, catalog, **overrides)
    return SchoolServices(
        setup=SetupService(ctx),
        auth=AuthService(ctx),
        academic=AcademicService(ctx),
        staff=StaffService(ctx),
        audit=AuditService(ctx),
        students=StudentService(ctx),
        student_auth=StudentAuthService(ctx),
        learning=LearningService(ctx),
        question_bank=QuestionBankService(ctx),
        insights=InsightsService(ctx),
        gradebook=GradebookService(ctx),
        system=SystemService(ctx),
    )
