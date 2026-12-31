"""Everything the school use cases need, bundled once by the composition root."""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.errors import NotFound, PermissionDenied
from ...domain.school.entities import ClassSection, Staff
from ...domain.school.roles import Permission, Role
from .. import ports


@dataclass(frozen=True)
class SchoolContext:
    tx: ports.Transactions
    clock: ports.Clock
    ids: ports.IdGenerator
    hasher: ports.PasswordHasher
    tokens: ports.TokenService
    schools: ports.SchoolRepository
    years: ports.AcademicYearRepository
    subjects: ports.SubjectRepository
    classes: ports.ClassSectionRepository
    staff: ports.StaffRepository
    teaching: ports.TeachingAssignmentRepository
    sessions: ports.SessionRepository
    audit: ports.AuditLog
    students: ports.StudentRepository
    student_sessions: ports.StudentSessionRepository
    learning: ports.LearningRepository
    catalog: ports.CurriculumCatalog
    activity: ports.ActivityRepository
    gradebook: ports.GradebookRepository
    backups: ports.Backups
    state: ports.SystemState
    privacy: ports.PrivacyRepository
    bank: ports.QuestionBankRepository
    generator: ports.QuestionGenerator
    jobs: ports.JobQueue
    live_games: ports.LiveGameStore
    live_results: ports.LiveResultRepository
    attendance: ports.AttendanceRepository
    contests: ports.ContestRepository
    peer_groups: ports.PeerGroupRepository
    lesson_plans: ports.LessonPlanRepository
    lesson_writer: ports.LessonPlanWriter
    coverage: ports.CoverageRepository
    class_questions: ports.ClassQuestionRepository
    daily_problem: ports.DailyProblemRepository
    my_work: ports.MyWorkRepository
    my_progress: ports.MyProgressRepository
    work_notes: ports.WorkNoteRepository
    reviews: ports.ReviewRepository

    def log(self, actor: Staff | None, action: str, target_type: str = "", target_id: str = "", **details: object) -> None:
        self.audit.record(actor.id if actor else None, action, target_type, target_id, details, at=self.clock.now())

    def class_section(self, class_id: str) -> ClassSection:
        section = self.classes.get(class_id)
        if section is None:
            raise NotFound("Class not found")
        return section

    def school_class(self, class_id: str) -> ClassSection:
        """A school class, not a tutoring group: for marks, report cards and other school records."""
        section = self.class_section(class_id)
        if section.is_group:
            raise NotFound("Tutoring groups have no school marks or report cards")
        return section

    def require_class(self, actor: Staff, permission: Permission, class_id: str) -> ClassSection:
        """``permission`` for this particular class.

        Admins and academic leads act on every class. Teachers act on the
        classes they teach or are homeroom teacher of. A tutoring group is
        open to its tutor only.
        """
        require(actor, permission)
        section = self.class_section(class_id)
        if section.is_group:
            # A tutoring group is its tutor's alone: the school sees that it exists, not what happens in it.
            if section.owner_staff_id == actor.id:
                return section
            raise PermissionDenied("This is another teacher's tutoring group", class_section_id=class_id)
        if actor.roles & {Role.ADMIN, Role.ACADEMIC_LEAD}:
            return section
        if section.homeroom_staff_id == actor.id or self.teaching.list(staff_id=actor.id, class_section_id=class_id):
            return section
        raise PermissionDenied("You do not teach this class", class_section_id=class_id)

    def visible_class_ids(self, actor: Staff, year_id: str) -> set[str] | None:
        """Classes this staff member may see; None means all of them."""
        if actor.roles & {Role.ADMIN, Role.ACADEMIC_LEAD}:
            return None
        mine = {a.class_section_id for a in self.teaching.list(staff_id=actor.id)}
        mine |= {c.id for c in self.classes.list(year_id) if c.homeroom_staff_id == actor.id}
        return mine


def require(actor: Staff, permission: Permission) -> None:
    """Every use case that changes or reveals school data starts with this."""
    if not actor.can(permission):
        raise PermissionDenied("You do not have permission to do this", permission=str(permission))
