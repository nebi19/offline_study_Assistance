"""System facts, and removing personal data (SQLite)."""

from __future__ import annotations

from ...domain.school.students import Student
from ..db.engine import SQLiteEngine


class SqlSystemState:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def get(self, key: str) -> str | None:
        row = self.db.fetch_one("SELECT value FROM system_state WHERE key = ?", (key,))
        return row[0] if row else None

    def set(self, key: str, value: str, at: float) -> None:
        self.db.execute("INSERT OR REPLACE INTO system_state (key, value, updated_at) VALUES (?, ?, ?)", (key, value, at))


class SqlPrivacyRepository:
    def __init__(self, db: SQLiteEngine) -> None:
        self.db = db

    def delete_student(self, student_id: str) -> None:
        with self.db.transaction():
            # Activity tables from before accounts existed have no foreign key to students.
            for table in ("questions", "quiz_attempts", "exercise_attempts"):
                self.db.execute(f"DELETE FROM {table} WHERE student_id = ?", (student_id,))
            # Enrolments, sessions, visits, progress, marks and questions for the teacher go with the student (ON DELETE CASCADE).
            self.db.execute("DELETE FROM students WHERE id = ?", (student_id,))

    def forget_activity_before(self, at: float) -> int:
        count = 0
        with self.db.transaction():
            for table, column in (("questions", "asked_at"), ("class_questions", "asked_at"), ("quiz_attempts", "submitted_at"),
                                  ("exercise_attempts", "checked_at")):
                count += self.db.execute(
                    f"UPDATE {table} SET student_id = NULL WHERE student_id IS NOT NULL AND {column} < ?", (at,)).rowcount
            # What was answered goes with the name; right or wrong stays for the totals.
            self.db.execute("UPDATE exercise_attempts SET given_json = NULL WHERE given_json IS NOT NULL AND checked_at < ?", (at,))
            self.db.execute("""UPDATE quiz_answers SET chosen = NULL WHERE chosen IS NOT NULL
                               AND attempt_id IN (SELECT id FROM quiz_attempts WHERE submitted_at < ?)""", (at,))
            count += self.db.execute("DELETE FROM section_progress WHERE completed_at < ?", (at,)).rowcount
            count += self.db.execute("DELETE FROM daily_answers WHERE answered_at < ?", (at,)).rowcount
            count += self.db.execute(  # live quiz results stay for the class report, without names
                """UPDATE live_game_players SET student_id = NULL, name = 'Player ' || rank
                   WHERE game_id IN (SELECT id FROM live_game_results WHERE finished_at < ?)
                     AND (student_id IS NOT NULL OR name NOT LIKE 'Player %')""", (at,)).rowcount
            self.db.execute("DELETE FROM review_cards WHERE answered_at < ?", (at,))
            self.db.execute("DELETE FROM work_notes WHERE written_at < ?", (at,))
            count += self.db.execute("DELETE FROM lab_visits WHERE last_seen_at < ?", (at,)).rowcount
        return count

    def end_all_sessions(self) -> None:
        self.db.execute("DELETE FROM auth_sessions")
        self.db.execute("DELETE FROM student_sessions")

    def without_class(self, year_id: str) -> list[Student]:
        rows = self.db.fetch_all(
            """SELECT * FROM students s WHERE s.guest_of IS NULL AND NOT EXISTS (
                   SELECT 1 FROM enrollments e WHERE e.student_id = s.id AND e.academic_year_id = ? AND e.status = 'active')
               ORDER BY full_name""", (year_id,))
        return [Student(r["id"], r["full_name"], r["sex"]) for r in rows]
