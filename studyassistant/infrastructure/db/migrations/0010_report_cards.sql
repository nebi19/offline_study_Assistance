-- What the homeroom teacher writes on a report card, per student and term.
-- The marks themselves come from the gradebook.
CREATE TABLE report_remarks (
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    term_id TEXT NOT NULL REFERENCES terms(id) ON DELETE CASCADE,
    conduct TEXT NOT NULL DEFAULT '',
    remark TEXT NOT NULL DEFAULT '',
    updated_by TEXT REFERENCES staff(id),
    updated_at REAL NOT NULL,
    PRIMARY KEY (class_section_id, student_id, term_id)
);
CREATE INDEX idx_report_remarks_student ON report_remarks(student_id);
