-- "New since your last visit" on the student's home page (see domain/school/my_progress.py).
-- One row per student and class or tutoring group: each has its own news.
CREATE TABLE student_last_seen (
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    news_since REAL NOT NULL,          -- what happened after this is new during this visit
    opened_at REAL NOT NULL,           -- when the home page was last opened
    PRIMARY KEY (student_id, class_section_id)
);
