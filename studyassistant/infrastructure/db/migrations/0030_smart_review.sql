-- Smart review: what a student missed, and when it comes back (see domain/school/review.py).
-- Made from the recorded answers. content_json is a copy, so later edits to the bank do not change it.
CREATE TABLE review_cards (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('exercise', 'question')),
    key TEXT NOT NULL,                 -- the exercise's key, or the question with its options
    unit_id TEXT NOT NULL,
    section_id TEXT,
    content_json TEXT NOT NULL,
    step INTEGER NOT NULL,             -- times answered right when it was due
    due_on TEXT,                       -- Gregorian ISO date; NULL: learned
    answered_at REAL NOT NULL,         -- the last answer that was taken into account
    UNIQUE (student_id, kind, key)
);
