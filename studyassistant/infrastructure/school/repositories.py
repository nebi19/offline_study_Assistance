"""SQLite implementations of the school repositories (see ``application/ports.py``).

Only this module knows table and column names. Rows are turned into domain
entities here, so the rest of the code never handles ``sqlite3.Row``.
"""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Iterable, Iterator
from dataclasses import asdict
from datetime import date

from ...application.ports import AuditEntry, Credentials, ExerciseResult, QuizResult, StudentCredentials, UnitActivity
from ...domain.school.entities import (
    AcademicYear,
    ClassSection,
    School,
    Staff,
    Subject,
    TeachingAssignment,
    Term,
)
from ...domain.school.roles import Role
from ...domain.school.learning import Assignment, AssignmentKind, Exercise
from ...domain.school.question_bank import BankQuestion, QuestionStatus
from ...domain.school.students import EnrolledStudent, Enrollment, EnrollmentStatus, Student
from ..db.engine import SQLiteEngine


def _d(value: str) -> date:
    return date.fromisoformat(value)


class SqlSchoolRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def get(self) -> School | None:
        row = self.db.fetch_one("SELECT * FROM school LIMIT 1")
        if row is None:
            return None
        return School(
            id=row["id"], name_en=row["name_en"], name_am=row["name_am"], national_id=row["national_id"],
            school_type=row["school_type"], region=row["region"], zone=row["zone"], woreda=row["woreda"],
            phone=row["phone"], student_mode=row["student_mode"], show_question_text=bool(row["show_question_text"]),
            retention_years=row["retention_years"], tutoring_allowed=bool(row["tutoring_allowed"]),
            tutoring_own_students=bool(row["tutoring_own_students"]),
            teachers_approve_questions=bool(row["teachers_approve_questions"]),
        )

    def save(self, school: School) -> None:
        now = time.time()
        self.db.execute(
            """INSERT INTO school (id, name_en, name_am, national_id, school_type, region, zone, woreda, phone,
                                   student_mode, show_question_text, retention_years, tutoring_allowed,
                                   tutoring_own_students, teachers_approve_questions, created_at, updated_at)
               VALUES (:id, :name_en, :name_am, :national_id, :school_type, :region, :zone, :woreda, :phone,
                       :student_mode, :show_question_text, :retention_years, :tutoring_allowed,
                       :tutoring_own_students, :teachers_approve_questions, :now, :now)
               ON CONFLICT(id) DO UPDATE SET
                   name_en = excluded.name_en, name_am = excluded.name_am, national_id = excluded.national_id,
                   school_type = excluded.school_type, region = excluded.region, zone = excluded.zone,
                   woreda = excluded.woreda, phone = excluded.phone, student_mode = excluded.student_mode,
                   show_question_text = excluded.show_question_text, retention_years = excluded.retention_years,
                   tutoring_allowed = excluded.tutoring_allowed, tutoring_own_students = excluded.tutoring_own_students,
                   teachers_approve_questions = excluded.teachers_approve_questions,
                   updated_at = excluded.updated_at""",
            {**school.__dict__, "school_type": str(school.school_type), "student_mode": str(school.student_mode),
             "show_question_text": int(school.show_question_text), "tutoring_allowed": int(school.tutoring_allowed),
             "tutoring_own_students": int(school.tutoring_own_students),
             "teachers_approve_questions": int(school.teachers_approve_questions), "now": now},
        )


class SqlAcademicYearRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, year: AcademicYear) -> None:
        with self.db.transaction():
            self.db.execute(
                "INSERT INTO academic_years (id, ec_year, starts_on, ends_on, is_current, created_at) VALUES (?, ?, ?, ?, 0, ?)",
                (year.id, year.ec_year, year.starts_on.isoformat(), year.ends_on.isoformat(), time.time()),
            )
            for t in year.terms:
                self.db.execute(
                    "INSERT INTO terms (id, academic_year_id, sequence, name, starts_on, ends_on, locked) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (t.id, year.id, t.sequence, t.name, t.starts_on.isoformat(), t.ends_on.isoformat(), int(t.locked)),
                )

    def get(self, year_id: str) -> AcademicYear | None:
        row = self.db.fetch_one("SELECT * FROM academic_years WHERE id = ?", (year_id,))
        return self._year(row) if row else None

    def by_ec_year(self, ec_year: int) -> AcademicYear | None:
        row = self.db.fetch_one("SELECT * FROM academic_years WHERE ec_year = ?", (ec_year,))
        return self._year(row) if row else None

    def list(self) -> list[AcademicYear]:
        return [self._year(r) for r in self.db.fetch_all("SELECT * FROM academic_years ORDER BY ec_year")]

    def set_current(self, year_id: str) -> None:
        with self.db.transaction():
            self.db.execute("UPDATE academic_years SET is_current = 0 WHERE is_current = 1")
            self.db.execute("UPDATE academic_years SET is_current = 1 WHERE id = ?", (year_id,))

    def _year(self, row: sqlite3.Row) -> AcademicYear:
        terms = tuple(
            Term(t["id"], t["academic_year_id"], t["sequence"], t["name"], _d(t["starts_on"]), _d(t["ends_on"]), bool(t["locked"]))
            for t in self.db.fetch_all("SELECT * FROM terms WHERE academic_year_id = ? ORDER BY sequence", (row["id"],))
        )
        return AcademicYear(row["id"], row["ec_year"], _d(row["starts_on"]), _d(row["ends_on"]), bool(row["is_current"]), terms)


class SqlSubjectRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, subject: Subject) -> None:
        self.db.execute(
            "INSERT INTO subjects (id, code, name_en, name_am, book_ids, active, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (subject.id, subject.code, subject.name_en, subject.name_am, json.dumps(list(subject.book_ids)),
             int(subject.active), time.time()),
        )

    def get(self, subject_id: str) -> Subject | None:
        row = self.db.fetch_one("SELECT * FROM subjects WHERE id = ?", (subject_id,))
        return self._subject(row) if row else None

    def by_code(self, code: str) -> Subject | None:
        row = self.db.fetch_one("SELECT * FROM subjects WHERE code = ?", (code,))
        return self._subject(row) if row else None

    def list(self) -> list[Subject]:
        return [self._subject(r) for r in self.db.fetch_all("SELECT * FROM subjects")]

    @staticmethod
    def _subject(row: sqlite3.Row) -> Subject:
        return Subject(row["id"], row["code"], row["name_en"], row["name_am"], tuple(json.loads(row["book_ids"])), bool(row["active"]))


class SqlClassSectionRepository:
    """School classes and teachers' tutoring groups (one table; see migration 0013)."""

    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, section: ClassSection) -> None:
        self.db.execute(
            """INSERT INTO class_sections (id, academic_year_id, grade, name, homeroom_staff_id, created_at,
                                           kind, owner_staff_id, title, join_code) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (section.id, section.academic_year_id, section.grade, section.name, section.homeroom_staff_id, time.time(),
             section.kind, section.owner_staff_id, section.title, section.join_code),
        )

    def get(self, section_id: str) -> ClassSection | None:
        row = self.db.fetch_one("SELECT * FROM class_sections WHERE id = ?", (section_id,))
        return self._section(row) if row else None

    def find(self, year_id: str, grade: str, name: str) -> ClassSection | None:
        row = self.db.fetch_one(
            "SELECT * FROM class_sections WHERE academic_year_id = ? AND grade = ? AND name = ? AND kind = 'class'",
            (year_id, grade, name))
        return self._section(row) if row else None

    def list(self, year_id: str) -> list[ClassSection]:
        """The school's classes. Tutoring groups are never among them."""
        rows = self.db.fetch_all("SELECT * FROM class_sections WHERE academic_year_id = ? AND kind = 'class'", (year_id,))
        return [self._section(r) for r in rows]

    def groups(self, year_id: str, owner_staff_id: str | None = None) -> list[ClassSection]:
        rows = self.db.fetch_all(
            """SELECT * FROM class_sections WHERE academic_year_id = ? AND kind = 'tutoring'
               AND (? IS NULL OR owner_staff_id = ?) ORDER BY created_at""", (year_id, owner_staff_id, owner_staff_id))
        return [self._section(r) for r in rows]

    def by_code(self, code: str) -> ClassSection | None:
        row = self.db.fetch_one("SELECT * FROM class_sections WHERE join_code = ? AND kind = 'tutoring'", (code,))
        return self._section(row) if row else None

    def group_names(self, year_id: str) -> set[str]:
        return {r[0] for r in self.db.fetch_all(
            "SELECT name FROM class_sections WHERE academic_year_id = ? AND kind = 'tutoring'", (year_id,))}

    def save(self, section: ClassSection) -> None:
        self.db.execute("UPDATE class_sections SET homeroom_staff_id = ?, title = ?, join_code = ? WHERE id = ?",
                        (section.homeroom_staff_id, section.title, section.join_code, section.id))

    def remove(self, section_id: str) -> None:
        with self.db.transaction():
            # Reading progress made in the group stays with the student: it moves to their school class.
            self.db.execute(
                """UPDATE section_progress SET class_section_id = (
                       SELECT e.class_section_id FROM enrollments e WHERE e.student_id = section_progress.student_id
                       AND e.status = 'active' LIMIT 1)
                   WHERE class_section_id = ? AND EXISTS (
                       SELECT 1 FROM enrollments e WHERE e.student_id = section_progress.student_id AND e.status = 'active')""",
                (section_id,))
            self.db.execute("DELETE FROM section_progress WHERE class_section_id = ?", (section_id,))
            self.db.execute("DELETE FROM class_sections WHERE id = ? AND kind = 'tutoring'", (section_id,))

    @staticmethod
    def _section(row: sqlite3.Row) -> ClassSection:
        return ClassSection(row["id"], row["academic_year_id"], row["grade"], row["name"], row["homeroom_staff_id"],
                            row["kind"], row["owner_staff_id"], row["title"], row["join_code"])


class SqlStaffRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, staff: Staff, password_hash: str) -> None:
        now = time.time()
        with self.db.transaction():
            self.db.execute(
                """INSERT INTO staff (id, full_name, username, password_hash, active, must_change_password, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (staff.id, staff.full_name, staff.username, password_hash, int(staff.active), int(staff.must_change_password), now, now),
            )
            self._write_roles(staff)

    def get(self, staff_id: str) -> Staff | None:
        row = self.db.fetch_one("SELECT * FROM staff WHERE id = ?", (staff_id,))
        return self._staff(row) if row else None

    def by_username(self, username: str) -> Staff | None:
        row = self.db.fetch_one("SELECT * FROM staff WHERE username = ?", (username,))
        return self._staff(row) if row else None

    def credentials(self, username: str) -> Credentials | None:
        row = self.db.fetch_one("SELECT * FROM staff WHERE username = ?", (username,))
        if row is None:
            return None
        return Credentials(self._staff(row), row["password_hash"], row["failed_logins"], row["locked_until"])

    def list(self) -> list[Staff]:
        return [self._staff(r) for r in self.db.fetch_all("SELECT * FROM staff")]

    def count(self) -> int:
        return self.db.fetch_one("SELECT COUNT(*) FROM staff")[0]

    def save(self, staff: Staff) -> None:
        with self.db.transaction():
            self.db.execute(
                "UPDATE staff SET full_name = ?, active = ?, must_change_password = ?, updated_at = ? WHERE id = ?",
                (staff.full_name, int(staff.active), int(staff.must_change_password), time.time(), staff.id),
            )
            self._write_roles(staff)

    def set_password(self, staff_id: str, password_hash: str, must_change: bool) -> None:
        self.db.execute(
            """UPDATE staff SET password_hash = ?, must_change_password = ?, failed_logins = 0, locked_until = NULL,
                                updated_at = ? WHERE id = ?""",
            (password_hash, int(must_change), time.time(), staff_id),
        )

    def record_login(self, staff_id: str, *, success: bool, at: float, locked_until: float | None) -> None:
        if success:
            self.db.execute(
                "UPDATE staff SET failed_logins = 0, locked_until = NULL, last_login_at = ? WHERE id = ?", (at, staff_id)
            )
        else:
            self.db.execute(
                "UPDATE staff SET failed_logins = CASE WHEN ? IS NULL THEN failed_logins + 1 ELSE 0 END, locked_until = ? WHERE id = ?",
                (locked_until, locked_until, staff_id),
            )

    def count_active_with_role(self, role: str) -> int:
        return self.db.fetch_one(
            "SELECT COUNT(*) FROM staff s JOIN staff_roles r ON r.staff_id = s.id WHERE s.active = 1 AND r.role = ?",
            (str(role),),
        )[0]

    def _write_roles(self, staff: Staff) -> None:
        self.db.execute("DELETE FROM staff_roles WHERE staff_id = ?", (staff.id,))
        for role in sorted(staff.roles):
            self.db.execute("INSERT INTO staff_roles (staff_id, role) VALUES (?, ?)", (staff.id, str(role)))

    def _staff(self, row: sqlite3.Row) -> Staff:
        roles = frozenset(Role(r["role"]) for r in self.db.fetch_all("SELECT role FROM staff_roles WHERE staff_id = ?", (row["id"],)))
        return Staff(row["id"], row["full_name"], row["username"], roles, bool(row["active"]), bool(row["must_change_password"]))


class SqlTeachingAssignmentRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, a: TeachingAssignment) -> None:
        self.db.execute(
            "INSERT INTO teaching_assignments (id, staff_id, class_section_id, subject_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (a.id, a.staff_id, a.class_section_id, a.subject_id, time.time()),
        )

    def exists(self, staff_id: str, class_section_id: str, subject_id: str) -> bool:
        return self.db.fetch_one(
            "SELECT 1 FROM teaching_assignments WHERE staff_id = ? AND class_section_id = ? AND subject_id = ?",
            (staff_id, class_section_id, subject_id),
        ) is not None

    def remove(self, assignment_id: str) -> bool:
        return self.db.execute("DELETE FROM teaching_assignments WHERE id = ?", (assignment_id,)).rowcount > 0

    def list(self, *, staff_id: str | None = None, class_section_id: str | None = None) -> list[TeachingAssignment]:
        sql, params = "SELECT * FROM teaching_assignments WHERE 1 = 1", []
        if staff_id:
            sql += " AND staff_id = ?"
            params.append(staff_id)
        if class_section_id:
            sql += " AND class_section_id = ?"
            params.append(class_section_id)
        return [
            TeachingAssignment(r["id"], r["staff_id"], r["class_section_id"], r["subject_id"])
            for r in self.db.fetch_all(sql + " ORDER BY created_at", tuple(params))
        ]


class SqlSessionRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, token_hash: str, staff_id: str, created_at: float, expires_at: float) -> None:
        with self.db.transaction():
            self.db.execute("DELETE FROM auth_sessions WHERE expires_at <= ?", (created_at,))  # tidy as we go
            self.db.execute(
                "INSERT INTO auth_sessions (token_hash, staff_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (token_hash, staff_id, created_at, expires_at),
            )

    def staff_id_for(self, token_hash: str, now: float) -> str | None:
        row = self.db.fetch_one("SELECT staff_id FROM auth_sessions WHERE token_hash = ? AND expires_at > ?", (token_hash, now))
        return row["staff_id"] if row else None

    def remove(self, token_hash: str) -> None:
        self.db.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (token_hash,))

    def remove_for_staff(self, staff_id: str) -> None:
        self.db.execute("DELETE FROM auth_sessions WHERE staff_id = ?", (staff_id,))


class SqlAuditLog:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def record(self, actor_staff_id, action, target_type="", target_id="", details=None, *, at: float) -> None:
        self.db.execute(
            "INSERT INTO audit_log (at, actor_staff_id, action, target_type, target_id, details_json) VALUES (?, ?, ?, ?, ?, ?)",
            (at, actor_staff_id, action, target_type, target_id, json.dumps(details or {}, ensure_ascii=False, default=str)),
        )

    def recent(self, limit: int = 100, before_id: int | None = None) -> Iterator[AuditEntry]:
        rows = self.db.fetch_all(
            "SELECT * FROM audit_log WHERE id < ? ORDER BY id DESC LIMIT ?", (before_id or 2**62, limit)
        )
        for r in rows:
            yield AuditEntry(r["id"], r["at"], r["actor_staff_id"], r["action"], r["target_type"], r["target_id"], json.loads(r["details_json"]))


# ------------------------------------------------------------------ students


class SqlStudentRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, s: Student) -> None:
        now = time.time()
        self.db.execute(
            f"""INSERT INTO students (id, full_name, sex, guardian_name, guardian_phone, login_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, {_NEXT_LOGIN_ID}, ?, ?)""",
            (s.id, s.full_name, str(s.sex), s.guardian_name, s.guardian_phone, now, now),
        )

    def get(self, student_id: str) -> Student | None:
        row = self.db.fetch_one("SELECT * FROM students WHERE id = ?", (student_id,))
        return _student(row) if row else None

    def save(self, s: Student) -> None:
        self.db.execute(
            "UPDATE students SET full_name = ?, sex = ?, guardian_name = ?, guardian_phone = ?, updated_at = ? WHERE id = ?",
            (s.full_name, str(s.sex), s.guardian_name, s.guardian_phone, time.time(), s.id),
        )

    def enroll(self, e: Enrollment) -> None:
        self.db.execute(
            """INSERT INTO enrollments (id, student_id, class_section_id, academic_year_id, roster_no, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (e.id, e.student_id, e.class_section_id, e.academic_year_id, e.roster_no, str(e.status), time.time()),
        )

    def end_enrollment(self, enrollment_id: str, status: EnrollmentStatus, at: float) -> None:
        self.db.execute("UPDATE enrollments SET status = ?, ended_at = ? WHERE id = ?", (str(status), at, enrollment_id))

    def active_enrollment(self, student_id: str, academic_year_id: str) -> Enrollment | None:
        row = self.db.fetch_one(
            "SELECT * FROM enrollments WHERE student_id = ? AND academic_year_id = ? AND status = 'active'",
            (student_id, academic_year_id),
        )
        return _enrollment(row) if row else None

    def in_class(self, class_section_id: str) -> list[EnrolledStudent]:
        """A class's students by roster number; for a tutoring group, its members."""
        rows = self.db.fetch_all(
            """SELECT s.*, e.id AS e_id, e.student_id, e.class_section_id, e.academic_year_id, e.roster_no, e.status
               FROM enrollments e JOIN students s ON s.id = e.student_id
               WHERE e.class_section_id = ? AND e.status = 'active'
               UNION ALL
               SELECT s.*, 'member:' || m.group_id || ':' || s.id AS e_id, s.id AS student_id, m.group_id AS class_section_id,
                      c.academic_year_id, m.roster_no, 'active' AS status
               FROM tutoring_members m JOIN students s ON s.id = m.student_id JOIN class_sections c ON c.id = m.group_id
               WHERE m.group_id = ?
               ORDER BY roster_no""",
            (class_section_id, class_section_id),
        )
        return [EnrolledStudent(_student(r), _enrollment(r, id_column="e_id")) for r in rows]

    # ------------------------------------------------------- tutoring groups

    def add_member(self, group_id: str, student_id: str, at: float) -> None:
        with self.db.transaction():
            top = self.db.fetch_one("SELECT COALESCE(MAX(roster_no), 0) FROM tutoring_members WHERE group_id = ?", (group_id,))[0]
            self.db.execute("INSERT OR IGNORE INTO tutoring_members (group_id, student_id, roster_no, joined_at) VALUES (?, ?, ?, ?)",
                            (group_id, student_id, top + 1, at))

    def remove_member(self, group_id: str, student_id: str) -> None:
        self.db.execute("DELETE FROM tutoring_members WHERE group_id = ? AND student_id = ?", (group_id, student_id))
        self.db.execute("DELETE FROM student_sessions WHERE student_id = ? AND class_section_id = ?", (student_id, group_id))

    def add_guest(self, student: Student, tutor_id: str) -> None:
        now = time.time()
        self.db.execute(
            f"""INSERT INTO students (id, full_name, sex, guardian_name, guardian_phone, guest_of, login_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, {_NEXT_LOGIN_ID}, ?, ?)""",
            (student.id, student.full_name, str(student.sex), student.guardian_name, student.guardian_phone, tutor_id, now, now))

    def guest_of(self, student_id: str) -> str | None:
        row = self.db.fetch_one("SELECT guest_of FROM students WHERE id = ?", (student_id,))
        return row[0] if row else None

    def remove_guest_if_alone(self, student_id: str) -> bool:
        """A guest learner in no group any more is deleted with their activity."""
        if self.db.fetch_one("SELECT 1 FROM tutoring_members WHERE student_id = ?", (student_id,)):
            return False
        with self.db.transaction():
            for table in ("questions", "quiz_attempts", "exercise_attempts"):
                self.db.execute(f"DELETE FROM {table} WHERE student_id = ?", (student_id,))
            self.db.execute("DELETE FROM students WHERE id = ? AND guest_of IS NOT NULL", (student_id,))
        return True


    def by_roster_no(self, class_section_id: str, roster_no: int) -> EnrolledStudent | None:
        return next((e for e in self.in_class(class_section_id) if e.enrollment.roster_no == roster_no), None)

    def credentials(self, student_id: str) -> StudentCredentials | None:
        return _credentials(self.db.fetch_one("SELECT * FROM students WHERE id = ?", (student_id,)))

    def by_login_id(self, login_id: str) -> StudentCredentials | None:
        return _credentials(self.db.fetch_one("SELECT * FROM students WHERE login_id = ?", ((login_id or "").strip(),)))

    def set_password(self, student_id: str, password_hash: str | None, *, temporary: bool) -> None:
        self.db.execute(
            """UPDATE students SET password_hash = ?, must_change_password = ?, failed_logins = 0, locked_until = NULL,
                      updated_at = ? WHERE id = ?""",
            (password_hash, int(temporary), time.time(), student_id),
        )

    def record_login_attempt(self, student_id: str, *, success: bool, locked_until: float | None) -> None:
        if success:
            self.db.execute("UPDATE students SET failed_logins = 0, locked_until = NULL WHERE id = ?", (student_id,))
        else:
            self.db.execute(
                "UPDATE students SET failed_logins = CASE WHEN ? IS NULL THEN failed_logins + 1 ELSE 0 END, locked_until = ? WHERE id = ?",
                (locked_until, locked_until, student_id),
            )

    def memberships(self, student_id: str) -> list[str]:
        return [r[0] for r in self.db.fetch_all(
            "SELECT group_id FROM tutoring_members WHERE student_id = ? ORDER BY joined_at", (student_id,))]

    def count_in_class(self, class_section_id: str) -> int:
        return self.db.fetch_one(
            """SELECT (SELECT COUNT(*) FROM enrollments WHERE class_section_id = ? AND status = 'active')
                    + (SELECT COUNT(*) FROM tutoring_members WHERE group_id = ?)""", (class_section_id, class_section_id)
        )[0]


class SqlStudentSessionRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, token_hash: str, student_id: str, class_section_id: str, created_at: float, expires_at: float) -> None:
        with self.db.transaction():
            self.db.execute("DELETE FROM student_sessions WHERE expires_at <= ?", (created_at,))
            self.db.execute(
                "INSERT INTO student_sessions (token_hash, student_id, class_section_id, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
                (token_hash, student_id, class_section_id, created_at, expires_at),
            )

    def find(self, token_hash: str, now: float) -> tuple[str, str] | None:
        row = self.db.fetch_one(
            "SELECT student_id, class_section_id FROM student_sessions WHERE token_hash = ? AND expires_at > ?", (token_hash, now)
        )
        return (row["student_id"], row["class_section_id"]) if row else None

    def remove(self, token_hash: str) -> None:
        self.db.execute("DELETE FROM student_sessions WHERE token_hash = ?", (token_hash,))

    def remove_for_student(self, student_id: str) -> None:
        self.db.execute("DELETE FROM student_sessions WHERE student_id = ?", (student_id,))


# The next free 6-digit student ID; runs inside the INSERT, so two at once cannot get the same one.
_NEXT_LOGIN_ID = "(SELECT printf('%06d', COALESCE(MAX(CAST(login_id AS INTEGER)), 100000) + 1) FROM students)"


def _student(row: sqlite3.Row) -> Student:
    return Student(row["id"], row["full_name"], row["sex"], row["guardian_name"], row["guardian_phone"],
                   bool(row["password_hash"]), row["login_id"] or "")


def _credentials(row: sqlite3.Row | None) -> StudentCredentials | None:
    if row is None:
        return None
    return StudentCredentials(_student(row), row["password_hash"], row["failed_logins"], row["locked_until"],
                              bool(row["must_change_password"]))


def _enrollment(row: sqlite3.Row, id_column: str = "id") -> Enrollment:
    return Enrollment(row[id_column], row["student_id"], row["class_section_id"], row["academic_year_id"], row["roster_no"], row["status"])


# ------------------------------------------------------------------ learning


# Answers that say something about a student. Left out: those the app could not judge,
# and a "wrong" that only the AI model gave, since the model is mistaken too often.
_JUDGED = "(correct = 1 OR (correct = 0 AND COALESCE(checked_by, '') <> 'model'))"


class SqlLearningRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def school_hidden_units(self) -> set[str]:
        return {r["unit_id"] for r in self.db.fetch_all("SELECT unit_id FROM hidden_units")}

    def class_visibility(self, class_section_id: str) -> dict[str, bool]:
        rows = self.db.fetch_all(
            "SELECT unit_id, hidden FROM class_unit_visibility WHERE class_section_id = ?", (class_section_id,)
        )
        return {r["unit_id"]: bool(r["hidden"]) for r in rows}

    def set_class_visibility(self, class_section_id: str, unit_id: str, hidden: bool | None, at: float) -> None:
        if hidden is None:
            self.db.execute(
                "DELETE FROM class_unit_visibility WHERE class_section_id = ? AND unit_id = ?", (class_section_id, unit_id)
            )
        else:
            self.db.execute(
                """INSERT INTO class_unit_visibility (class_section_id, unit_id, hidden, updated_at) VALUES (?, ?, ?, ?)
                   ON CONFLICT (class_section_id, unit_id) DO UPDATE SET hidden = excluded.hidden, updated_at = excluded.updated_at""",
                (class_section_id, unit_id, int(hidden), at),
            )

    def add_assignment(self, a: Assignment, created_at: float) -> None:
        self.db.execute(
            """INSERT INTO assignments (id, class_section_id, kind, unit_id, section_id, title, note, due_on, created_by, created_at, archived, exercises_json, opens_on)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (a.id, a.class_section_id, str(AssignmentKind.SECTION if a.exercises else a.kind), a.unit_id, a.section_id, a.title, a.note,
             a.due_on.isoformat() if a.due_on else None, a.created_by, created_at, int(a.archived),
             json.dumps([asdict(e) for e in a.exercises], ensure_ascii=False), a.opens_on.isoformat() if a.opens_on else None),
        )
        for student_id in a.student_ids:
            self.db.execute("INSERT INTO assignment_students (assignment_id, student_id) VALUES (?, ?)", (a.id, student_id))

    def get_assignment(self, assignment_id: str) -> Assignment | None:
        row = self.db.fetch_one("SELECT * FROM assignments WHERE id = ?", (assignment_id,))
        if row is None:
            return None
        targets = [r[0] for r in self.db.fetch_all(
            "SELECT student_id FROM assignment_students WHERE assignment_id = ?", (assignment_id,))]
        return _assignment(row, targets)

    def assignments(self, class_section_id: str, include_archived: bool = False) -> list[Assignment]:
        rows = self.db.fetch_all(
            "SELECT * FROM assignments WHERE class_section_id = ? AND (? OR archived = 0) ORDER BY created_at DESC",
            (class_section_id, int(include_archived)),
        )
        targets: dict[str, list[str]] = {}
        for r in self.db.fetch_all(
            """SELECT t.assignment_id, t.student_id FROM assignment_students t
               JOIN assignments a ON a.id = t.assignment_id WHERE a.class_section_id = ?""", (class_section_id,)
        ):
            targets.setdefault(r[0], []).append(r[1])
        return [_assignment(r, targets.get(r["id"], ())) for r in rows]

    def update_assignment(self, a: Assignment) -> None:
        self.db.execute("UPDATE assignments SET title = ?, note = ?, due_on = ?, opens_on = ?, archived = ? WHERE id = ?",
                        (a.title, a.note, a.due_on.isoformat() if a.due_on else None,
                         a.opens_on.isoformat() if a.opens_on else None, int(a.archived), a.id))

    def archive_assignment(self, assignment_id: str) -> None:
        self.db.execute("UPDATE assignments SET archived = 1 WHERE id = ?", (assignment_id,))

    def complete_section(self, student_id: str, section_id: str, unit_id: str, class_section_id: str, at: float) -> None:
        self.db.execute(
            """INSERT OR IGNORE INTO section_progress (student_id, section_id, unit_id, class_section_id, completed_at)
               VALUES (?, ?, ?, ?, ?)""",
            (student_id, section_id, unit_id, class_section_id, at),
        )

    def completed_sections(self, class_section_id: str, student_id: str | None = None) -> dict[tuple[str, str], float]:
        rows = self.db.fetch_all(
            """SELECT student_id, section_id, completed_at FROM section_progress
               WHERE student_id IN (SELECT student_id FROM enrollments WHERE class_section_id = ? AND status = 'active'
                                    UNION SELECT student_id FROM tutoring_members WHERE group_id = ?)
                 AND (? IS NULL OR student_id = ?)""",
            (class_section_id, class_section_id, student_id, student_id),
        )
        return {(r["student_id"], r["section_id"]): r["completed_at"] for r in rows}

    def quiz_results(self, class_section_id: str, student_id: str | None = None) -> list[QuizResult]:
        rows = self.db.fetch_all(
            """SELECT a.student_id, a.assignment_id, q.unit_id, a.score, a.total, a.submitted_at
               FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id
               WHERE a.class_section_id = ? AND (? IS NULL OR a.student_id = ?)""",
            (class_section_id, student_id, student_id),
        )
        return [QuizResult(r["student_id"], r["assignment_id"], r["unit_id"], r["score"], r["total"], r["submitted_at"])
                for r in rows]

    def exercise_results(self, class_section_id: str, student_id: str | None = None) -> dict[tuple[str, str], ExerciseResult]:
        rows = self.db.fetch_all(
            """SELECT student_id, exercise_key, MAX(COALESCE(correct, 0)) AS ok, MAX(checked_at) AS at FROM exercise_attempts
               WHERE class_section_id = ? AND exercise_key IS NOT NULL AND student_id IS NOT NULL AND (? IS NULL OR student_id = ?)
               GROUP BY student_id, exercise_key""",
            (class_section_id, student_id, student_id),
        )
        return {(r["student_id"], r["exercise_key"]): ExerciseResult(bool(r["ok"]), r["at"]) for r in rows}

    def exercise_tallies(self, class_section_id: str) -> dict[tuple[str, str], tuple[int, int]]:
        rows = self.db.fetch_all(
            f"""SELECT student_id, unit_id, SUM(ok) AS right_count, COUNT(*) AS tried FROM (
                   SELECT student_id, unit_id, exercise_key, MAX(correct) AS ok FROM exercise_attempts
                   WHERE class_section_id = ? AND student_id IS NOT NULL AND exercise_key IS NOT NULL AND {_JUDGED}
                   GROUP BY student_id, unit_id, exercise_key)
               GROUP BY student_id, unit_id""",
            (class_section_id,),
        )
        return {(r["student_id"], r["unit_id"]): (int(r["right_count"] or 0), int(r["tried"])) for r in rows}

    def quiz_results_of(self, student_ids: list[str]) -> list[QuizResult]:
        if not student_ids:
            return []
        rows = self.db.fetch_all(
            f"""SELECT a.student_id, a.assignment_id, q.unit_id, a.score, a.total, a.submitted_at
               FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id
               WHERE a.student_id IN ({_marks(student_ids)})""", tuple(student_ids))
        return [QuizResult(r["student_id"], r["assignment_id"], r["unit_id"], r["score"], r["total"], r["submitted_at"])
                for r in rows]

    def exercise_tallies_of(self, student_ids: list[str]) -> dict[tuple[str, str], tuple[int, int]]:
        if not student_ids:
            return {}
        rows = self.db.fetch_all(
            f"""SELECT student_id, unit_id, SUM(ok) AS right_count, COUNT(*) AS tried FROM (
                   SELECT student_id, unit_id, exercise_key, MAX(correct) AS ok FROM exercise_attempts
                   WHERE student_id IN ({_marks(student_ids)}) AND exercise_key IS NOT NULL AND {_JUDGED}
                   GROUP BY student_id, unit_id, exercise_key)
               GROUP BY student_id, unit_id""", tuple(student_ids))
        return {(r["student_id"], r["unit_id"]): (int(r["right_count"] or 0), int(r["tried"])) for r in rows}

    def sections_read_by(self, student_ids: list[str]) -> set[tuple[str, str]]:
        if not student_ids:
            return set()
        rows = self.db.fetch_all(
            f"SELECT student_id, section_id FROM section_progress WHERE student_id IN ({_marks(student_ids)})",
            tuple(student_ids))
        return {(r["student_id"], r["section_id"]) for r in rows}

    def class_activity(self, class_section_id: str) -> list[UnitActivity]:
        stats: dict[str, dict] = {}
        for r in self.db.fetch_all(
            """SELECT unit_id, COUNT(*) AS n, SUM(1 - answered) AS missed FROM questions
               WHERE class_section_id = ? GROUP BY unit_id""", (class_section_id,)
        ):
            stats.setdefault(r["unit_id"], {}).update(questions=r["n"], unanswered=r["missed"] or 0)
        for r in self.db.fetch_all(
            """SELECT q.unit_id, COUNT(*) AS n, AVG(100.0 * a.score / a.total) AS pct
               FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id
               WHERE a.class_section_id = ? AND a.total > 0 GROUP BY q.unit_id""", (class_section_id,)
        ):
            stats.setdefault(r["unit_id"], {}).update(quiz_attempts=r["n"], quiz_average=round(r["pct"], 1))
        for r in self.db.fetch_all(
            """SELECT unit_id, COUNT(*) AS n, SUM(correct = 1) AS ok FROM exercise_attempts
               WHERE class_section_id = ? GROUP BY unit_id""", (class_section_id,)
        ):
            stats.setdefault(r["unit_id"], {}).update(exercises_checked=r["n"], exercises_correct=r["ok"] or 0)
        return [UnitActivity(unit_id, **values) for unit_id, values in stats.items()]


def _assignment(row: sqlite3.Row, student_ids: Iterable[str] = ()) -> Assignment:
    exercises = tuple(Exercise(**e) for e in json.loads(row["exercises_json"]))
    return Assignment(
        row["id"], row["class_section_id"], AssignmentKind.EXERCISES if exercises else row["kind"], row["unit_id"], row["title"], row["created_by"],
        row["section_id"], row["note"],
        date.fromisoformat(row["due_on"]) if row["due_on"] else None, bool(row["archived"]), exercises,
        tuple(student_ids), date.fromisoformat(row["opens_on"]) if row["opens_on"] else None,
    )


# ------------------------------------------------------------- question bank


class SqlQuestionBankRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def add(self, q: BankQuestion, at: float) -> bool:
        cur = self.db.execute(
            """INSERT OR IGNORE INTO question_bank (id, unit_id, section_id, question, question_key, options_json,
                   answer_index, explanation, source_json, status, checked_by, created_by, reviewed_by, reviewed_at,
                   created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (q.id, q.unit_id, q.section_id, q.question, q.key, json.dumps(list(q.options), ensure_ascii=False),
             q.answer_index, q.explanation, json.dumps(q.source, ensure_ascii=False), str(q.status), str(q.checked_by),
             q.created_by, q.reviewed_by, at if q.reviewed_by else None, at, at),
        )
        return cur.rowcount == 1

    def get(self, question_id: str) -> BankQuestion | None:
        row = self.db.fetch_one("SELECT * FROM question_bank WHERE id = ?", (question_id,))
        return _bank_question(row) if row else None

    def save(self, q: BankQuestion, at: float) -> None:
        self.db.execute(
            """UPDATE question_bank SET section_id = ?, question = ?, question_key = ?, options_json = ?,
                   answer_index = ?, explanation = ?, source_json = ?, status = ?, checked_by = ?, reviewed_by = ?,
                   reviewed_at = CASE WHEN ? IS NOT NULL THEN ? ELSE reviewed_at END, updated_at = ?
               WHERE id = ?""",
            (q.section_id, q.question, q.key, json.dumps(list(q.options), ensure_ascii=False), q.answer_index,
             q.explanation, json.dumps(q.source, ensure_ascii=False), str(q.status), str(q.checked_by), q.reviewed_by,
             q.reviewed_by, at, at, q.id),
        )

    def list(self, unit_id: str, status: QuestionStatus | None = None) -> list[BankQuestion]:
        rows = self.db.fetch_all(
            """SELECT * FROM question_bank WHERE unit_id = ? AND (? IS NULL OR status = ?)
               ORDER BY CASE status WHEN 'draft' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, created_at""",
            (unit_id, str(status) if status else None, str(status) if status else None),
        )
        return [_bank_question(r) for r in rows]

    def counts(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for r in self.db.fetch_all("SELECT unit_id, status, COUNT(*) AS n FROM question_bank GROUP BY unit_id, status"):
            out.setdefault(r["unit_id"], {})[r["status"]] = r["n"]
        return out


def _bank_question(row: sqlite3.Row) -> BankQuestion:
    return BankQuestion(
        id=row["id"], unit_id=row["unit_id"], question=row["question"], options=tuple(json.loads(row["options_json"])),
        answer_index=row["answer_index"], explanation=row["explanation"], section_id=row["section_id"],
        source=json.loads(row["source_json"]), status=row["status"], checked_by=row["checked_by"],
        created_by=row["created_by"], reviewed_by=row["reviewed_by"],
    )


def _marks(values: list) -> str:
    """Placeholders for an IN (...) list."""
    return ",".join("?" * len(values))
