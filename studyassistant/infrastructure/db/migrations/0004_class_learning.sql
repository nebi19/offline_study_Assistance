-- Per-class learning: which units a class sees, work set by teachers,
-- and student activity linked to a class (and, when signed in, a student).

-- A class's own choice for a unit, over the school-wide hidden_units list.
CREATE TABLE class_unit_visibility (
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    unit_id TEXT NOT NULL,
    hidden INTEGER NOT NULL CHECK (hidden IN (0, 1)),
    updated_at REAL NOT NULL,
    PRIMARY KEY (class_section_id, unit_id)
);

CREATE TABLE assignments (
    id TEXT PRIMARY KEY,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('section', 'quiz')),
    unit_id TEXT NOT NULL,
    section_id TEXT,                   -- for kind 'section'
    title TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    due_on TEXT,                       -- Gregorian ISO date, like the other tables
    created_by TEXT NOT NULL REFERENCES staff(id),
    created_at REAL NOT NULL,
    archived INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_assignments_class ON assignments(class_section_id, archived);

-- Sections a signed-in student has finished reading.
CREATE TABLE section_progress (
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    section_id TEXT NOT NULL,
    unit_id TEXT NOT NULL,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id),
    completed_at REAL NOT NULL,
    PRIMARY KEY (student_id, section_id)
);

-- Textbook exercises checked by the app (right / wrong / needs the teacher).
CREATE TABLE exercise_attempts (
    id INTEGER PRIMARY KEY,
    checked_at REAL NOT NULL,
    unit_id TEXT NOT NULL,
    class_section_id TEXT,
    student_id TEXT,
    correct INTEGER                    -- 1, 0, or NULL when it could not be decided
);
CREATE INDEX idx_exercise_attempts_class ON exercise_attempts(class_section_id, unit_id);

-- Who did it. NULL for activity from before classes existed or from an unknown device.
ALTER TABLE questions ADD COLUMN class_section_id TEXT;
ALTER TABLE questions ADD COLUMN student_id TEXT;
ALTER TABLE quiz_attempts ADD COLUMN class_section_id TEXT;
ALTER TABLE quiz_attempts ADD COLUMN student_id TEXT;
ALTER TABLE quiz_attempts ADD COLUMN assignment_id TEXT;
CREATE INDEX idx_questions_class ON questions(class_section_id, unit_id);
CREATE INDEX idx_quiz_attempts_class ON quiz_attempts(class_section_id, student_id);
