-- School module foundation: school profile, academic structure, staff,
-- roles, login sessions and the audit log.
--
-- Ids are UUID strings, so records from different schools never collide if
-- they are later combined (for example by an optional sync hub).
-- Times are Unix seconds (REAL); calendar dates are ISO Gregorian strings
-- (YYYY-MM-DD). The Ethiopian calendar is applied when dates are shown/entered.

CREATE TABLE school (
    id TEXT PRIMARY KEY,
    name_en TEXT NOT NULL,
    name_am TEXT NOT NULL DEFAULT '',
    national_id TEXT NOT NULL DEFAULT '',          -- MoE school ID
    school_type TEXT NOT NULL,                     -- government | private | community | faith_based
    region TEXT NOT NULL DEFAULT '',
    zone TEXT NOT NULL DEFAULT '',                 -- zone or sub-city
    woreda TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    student_mode TEXT NOT NULL DEFAULT 'anonymous',-- anonymous | signed_in
    show_question_text INTEGER NOT NULL DEFAULT 1, -- may teachers read students' question text
    retention_years INTEGER NOT NULL DEFAULT 2,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE academic_years (
    id TEXT PRIMARY KEY,
    ec_year INTEGER NOT NULL UNIQUE,               -- e.g. 2019 (E.C.)
    starts_on TEXT NOT NULL,
    ends_on TEXT NOT NULL,
    is_current INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    CHECK (starts_on < ends_on)
);
CREATE UNIQUE INDEX one_current_year ON academic_years(is_current) WHERE is_current = 1;

CREATE TABLE terms (
    id TEXT PRIMARY KEY,
    academic_year_id TEXT NOT NULL REFERENCES academic_years(id) ON DELETE CASCADE,
    sequence INTEGER NOT NULL,
    name TEXT NOT NULL,
    starts_on TEXT NOT NULL,
    ends_on TEXT NOT NULL,
    locked INTEGER NOT NULL DEFAULT 0,
    UNIQUE (academic_year_id, sequence),
    CHECK (starts_on < ends_on)
);

CREATE TABLE subjects (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE COLLATE NOCASE,      -- e.g. MATH
    name_en TEXT NOT NULL,
    name_am TEXT NOT NULL DEFAULT '',
    book_ids TEXT NOT NULL DEFAULT '[]',           -- textbooks (books.json ids) with AI content
    active INTEGER NOT NULL DEFAULT 1,
    created_at REAL NOT NULL
);

CREATE TABLE staff (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    must_change_password INTEGER NOT NULL DEFAULT 0,
    failed_logins INTEGER NOT NULL DEFAULT 0,
    locked_until REAL,
    last_login_at REAL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE staff_roles (
    staff_id TEXT NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    PRIMARY KEY (staff_id, role)
);

CREATE TABLE class_sections (
    id TEXT PRIMARY KEY,
    academic_year_id TEXT NOT NULL REFERENCES academic_years(id) ON DELETE CASCADE,
    grade TEXT NOT NULL,                           -- KG1..KG3, 1..12
    name TEXT NOT NULL,                            -- e.g. A
    homeroom_staff_id TEXT REFERENCES staff(id) ON DELETE SET NULL,
    created_at REAL NOT NULL,
    UNIQUE (academic_year_id, grade, name)
);

CREATE TABLE teaching_assignments (
    id TEXT PRIMARY KEY,
    staff_id TEXT NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    subject_id TEXT NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    created_at REAL NOT NULL,
    UNIQUE (staff_id, class_section_id, subject_id)
);
CREATE INDEX idx_teaching_by_class ON teaching_assignments(class_section_id);

CREATE TABLE auth_sessions (
    token_hash TEXT PRIMARY KEY,                   -- SHA-256 of the bearer token
    staff_id TEXT NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);
CREATE INDEX idx_sessions_staff ON auth_sessions(staff_id);

CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    at REAL NOT NULL,
    actor_staff_id TEXT,                           -- NULL for the system or first-run setup
    action TEXT NOT NULL,                          -- e.g. staff.created
    target_type TEXT NOT NULL DEFAULT '',
    target_id TEXT NOT NULL DEFAULT '',
    details_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX idx_audit_at ON audit_log(at);
