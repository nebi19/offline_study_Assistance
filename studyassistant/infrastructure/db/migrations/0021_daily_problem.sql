-- Daily problem and class league (see domain/school/daily_problem.py).
-- The problem is a copy of a bank question. A teacher may replace it before anyone
-- answers; the replaced one is kept, so that it does not come back at once.
CREATE TABLE daily_problems (
    id TEXT PRIMARY KEY,
    grade TEXT NOT NULL,
    day TEXT NOT NULL,                 -- YYYY-MM-DD (Gregorian)
    question_id TEXT NOT NULL,
    problem_json TEXT NOT NULL,
    picked_at REAL NOT NULL,
    replaced_at REAL
);
CREATE UNIQUE INDEX idx_daily_problems_day ON daily_problems(grade, day) WHERE replaced_at IS NULL;

-- One answer per student and problem.
CREATE TABLE daily_answers (
    problem_id TEXT NOT NULL REFERENCES daily_problems(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    choice INTEGER NOT NULL,
    correct INTEGER NOT NULL,
    answered_at REAL NOT NULL,
    PRIMARY KEY (problem_id, student_id)
);
CREATE INDEX idx_daily_answers_student ON daily_answers(student_id);
