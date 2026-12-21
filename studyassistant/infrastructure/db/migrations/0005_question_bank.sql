-- The question bank: questions written ahead of time and reviewed by the school.

CREATE TABLE question_bank (
    id TEXT PRIMARY KEY,
    unit_id TEXT NOT NULL,
    section_id TEXT,
    question TEXT NOT NULL,
    question_key TEXT NOT NULL,          -- normalised text, to avoid duplicates
    options_json TEXT NOT NULL,
    answer_index INTEGER NOT NULL CHECK (answer_index BETWEEN 0 AND 3),
    explanation TEXT NOT NULL DEFAULT '',
    source_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'approved', 'rejected')),
    checked_by TEXT NOT NULL CHECK (checked_by IN ('calculator', 'model', 'teacher')),
    created_by TEXT REFERENCES staff(id),
    reviewed_by TEXT REFERENCES staff(id),
    reviewed_at REAL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    UNIQUE (unit_id, question_key)
);
CREATE INDEX idx_question_bank_unit ON question_bank(unit_id, status);
