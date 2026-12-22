-- Questions for the teacher (see domain/school/class_questions.py).
-- Questions answered together share answer_id and carry the same answer, so
-- deleting a student also removes every copy of an answer that was only theirs.
CREATE TABLE class_questions (
    id TEXT PRIMARY KEY,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    student_id TEXT REFERENCES students(id) ON DELETE CASCADE,   -- NULL: forgotten after the retention period
    unit_id TEXT NOT NULL,
    section_id TEXT,
    text TEXT NOT NULL,
    asked_at REAL NOT NULL,
    answer_id TEXT,                                              -- NULL: waiting
    answer TEXT,
    whole_class INTEGER,
    answered_by TEXT REFERENCES staff(id) ON DELETE SET NULL,
    answered_at REAL
);
CREATE INDEX idx_class_questions_class ON class_questions(class_section_id, asked_at);
CREATE INDEX idx_class_questions_student ON class_questions(student_id);
CREATE INDEX idx_class_questions_answer ON class_questions(answer_id);
