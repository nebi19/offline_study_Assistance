-- Students, their class enrolments, and optional PIN sign-in.
-- Only the minimum personal data is kept (requirements FR-STU-2).

CREATE TABLE students (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    sex TEXT NOT NULL DEFAULT '' CHECK (sex IN ('F', 'M', '')),
    guardian_name TEXT NOT NULL DEFAULT '',
    guardian_phone TEXT NOT NULL DEFAULT '',
    pin_hash TEXT,                                  -- NULL until a teacher issues PINs
    failed_pins INTEGER NOT NULL DEFAULT 0,
    locked_until REAL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE enrollments (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    academic_year_id TEXT NOT NULL REFERENCES academic_years(id) ON DELETE CASCADE,
    roster_no INTEGER NOT NULL CHECK (roster_no BETWEEN 1 AND 999),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'transferred', 'left')),
    created_at REAL NOT NULL,
    ended_at REAL
);
-- One active class per student per year, and roster numbers unique in a class.
CREATE UNIQUE INDEX one_active_class_per_year ON enrollments(student_id, academic_year_id) WHERE status = 'active';
CREATE UNIQUE INDEX unique_roster_no ON enrollments(class_section_id, roster_no) WHERE status = 'active';
CREATE INDEX idx_enrollments_class ON enrollments(class_section_id, status);

CREATE TABLE student_sessions (
    token_hash TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);
CREATE INDEX idx_student_sessions_student ON student_sessions(student_id);
