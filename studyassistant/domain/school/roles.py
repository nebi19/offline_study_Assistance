"""School roles and what each may do (requirements, section 6).

Permissions are checked in the application layer, never only in the web page.
This step grants permissions per role. Limiting a teacher to *their own*
classes and subjects uses teaching assignments and comes with the features
that need it (assignments, insights, marks).
"""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"                # director, deputy, or someone they choose
    ACADEMIC_LEAD = "academic_lead"  # deputy (academic) or department head
    TEACHER = "teacher"
    HOMEROOM = "homeroom"          # homeroom teacher of a class section
    LAB_COORDINATOR = "lab_coordinator"


class Permission(StrEnum):
    SCHOOL_MANAGE = "school.manage"            # profile, settings, years, classes, subjects
    STAFF_MANAGE = "staff.manage"              # accounts, roles, teaching assignments
    STUDENTS_MANAGE = "students.manage"
    STUDENT_CARDS_PRINT = "students.print_cards"
    UNITS_MANAGE = "units.manage"              # show/hide units, assign work
    QUESTION_BANK_APPROVE = "question_bank.approve"
    ANSWER_KEYS_MANAGE = "answer_keys.manage"
    INSIGHTS_VIEW = "insights.view"
    QUESTION_TEXT_READ = "questions.read_text"
    MARKS_ENTER = "marks.enter"
    ATTENDANCE_TAKE = "attendance.take"        # the daily register of a class they teach
    MARKS_LOCK = "marks.lock"
    OVERVIEW_VIEW = "overview.view"            # school-wide overview
    DATA_EXPORT = "data.export"
    SYSTEM_MANAGE = "system.manage"            # backups, health
    AUDIT_VIEW = "audit.view"


P = Permission
_TEACHING = {
    P.UNITS_MANAGE, P.ANSWER_KEYS_MANAGE, P.INSIGHTS_VIEW, P.QUESTION_TEXT_READ,
    P.MARKS_ENTER, P.DATA_EXPORT, P.STUDENT_CARDS_PRINT, P.ATTENDANCE_TAKE,
}

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    # Directors see marks but do not enter them: corrections go through the teacher.
    Role.ADMIN: frozenset(set(Permission) - {P.MARKS_ENTER}),
    Role.ACADEMIC_LEAD: frozenset(_TEACHING | {P.QUESTION_BANK_APPROVE, P.MARKS_LOCK, P.OVERVIEW_VIEW}),
    Role.TEACHER: frozenset(_TEACHING),
    Role.HOMEROOM: frozenset(_TEACHING | {P.STUDENTS_MANAGE}),
    Role.LAB_COORDINATOR: frozenset({P.SYSTEM_MANAGE, P.STUDENT_CARDS_PRINT}),
}


def permissions_for(roles: set[Role] | frozenset[Role]) -> frozenset[Permission]:
    granted: set[Permission] = set()
    for role in roles:
        granted |= ROLE_PERMISSIONS[role]
    return frozenset(granted)
