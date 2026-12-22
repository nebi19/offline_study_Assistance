-- Class contests: the same problems for one or more classes in a fixed time window
-- (see domain/school/contests.py). Problems are copies of bank questions.
CREATE TABLE contests (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_by TEXT REFERENCES staff(id) ON DELETE SET NULL,
    starts_at REAL NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 5 AND 180),
    exam_mode INTEGER NOT NULL DEFAULT 0,
    problems_json TEXT NOT NULL,
    created_at REAL NOT NULL,
    ended_early_at REAL
);

CREATE TABLE contest_classes (
    contest_id TEXT NOT NULL REFERENCES contests(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    PRIMARY KEY (contest_id, class_section_id)
);
CREATE INDEX idx_contest_classes_class ON contest_classes(class_section_id);

-- Who opened the contest (they appear in the standings) and from which class.
CREATE TABLE contest_entries (
    contest_id TEXT NOT NULL REFERENCES contests(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL,
    entered_at REAL NOT NULL,
    PRIMARY KEY (contest_id, student_id)
);

-- One official answer per problem during the contest; practice answers afterwards.
CREATE TABLE contest_answers (
    contest_id TEXT NOT NULL REFERENCES contests(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    problem_no INTEGER NOT NULL,
    practice INTEGER NOT NULL DEFAULT 0,
    choice INTEGER NOT NULL,
    correct INTEGER NOT NULL,
    answered_at REAL NOT NULL,
    PRIMARY KEY (contest_id, student_id, problem_no, practice)
);
