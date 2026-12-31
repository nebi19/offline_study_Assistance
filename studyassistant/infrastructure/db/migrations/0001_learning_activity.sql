-- The original schema (before migrations existed). "IF NOT EXISTS" lets
-- databases created by earlier versions of the app pass through unchanged.

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY,
    asked_at REAL NOT NULL,
    unit_id TEXT NOT NULL,
    question TEXT NOT NULL,
    language TEXT NOT NULL,
    answered INTEGER NOT NULL          -- 0 when "not in the textbook"
);
CREATE TABLE IF NOT EXISTS quizzes (
    id TEXT PRIMARY KEY,
    created_at REAL NOT NULL,
    unit_id TEXT NOT NULL,
    language TEXT NOT NULL,
    questions_json TEXT NOT NULL       -- includes answers; never sent to students
);
CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY,
    quiz_id TEXT NOT NULL REFERENCES quizzes(id),
    submitted_at REAL NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS hidden_units (
    unit_id TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS answer_cache (
    key TEXT PRIMARY KEY,              -- unit, question, language and index version
    created_at REAL NOT NULL,
    answer TEXT NOT NULL,
    sources_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS answer_keys (
    key TEXT PRIMARY KEY,              -- unit, question text and options
    unit_id TEXT NOT NULL,
    question TEXT NOT NULL,
    options_json TEXT NOT NULL,
    answer_index INTEGER,              -- for multiple choice and true/false
    answer_text TEXT,                  -- for typed answers
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_questions_unit ON questions(unit_id);
CREATE INDEX IF NOT EXISTS idx_answer_keys_unit ON answer_keys(unit_id);
