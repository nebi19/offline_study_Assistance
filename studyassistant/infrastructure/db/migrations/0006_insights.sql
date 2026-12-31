-- Activity per textbook section, who set each answer key, and lab visits.

ALTER TABLE questions ADD COLUMN section_id TEXT;          -- section of the best source; NULL if none
ALTER TABLE exercise_attempts ADD COLUMN section_id TEXT;
ALTER TABLE answer_keys ADD COLUMN set_by TEXT;            -- staff id; NULL before staff accounts
CREATE INDEX idx_questions_asked ON questions(asked_at);
CREATE INDEX idx_quiz_attempts_at ON quiz_attempts(submitted_at);
CREATE INDEX idx_exercise_attempts_at ON exercise_attempts(checked_at);

-- One row per question of a submitted quiz, so results can be shown per section.
CREATE TABLE quiz_answers (
    attempt_id INTEGER NOT NULL REFERENCES quiz_attempts(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    section_id TEXT,
    correct INTEGER NOT NULL CHECK (correct IN (0, 1)),
    PRIMARY KEY (attempt_id, position)
);

-- A signed-in student's visit to the app: automatic lab attendance.
CREATE TABLE lab_visits (
    id INTEGER PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    started_at REAL NOT NULL,
    last_seen_at REAL NOT NULL
);
CREATE INDEX idx_lab_visits_class ON lab_visits(class_section_id, last_seen_at);
CREATE INDEX idx_lab_visits_student ON lab_visits(student_id, last_seen_at);
