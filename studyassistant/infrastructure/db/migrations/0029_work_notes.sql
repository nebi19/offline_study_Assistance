-- A teacher's short note to one student about one piece of class work (see application/school/answers.py).
CREATE TABLE work_notes (
    assignment_id TEXT NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    staff_id TEXT REFERENCES staff(id) ON DELETE SET NULL,
    text TEXT NOT NULL,
    written_at REAL NOT NULL,
    PRIMARY KEY (assignment_id, student_id)
);
CREATE INDEX idx_work_notes_student ON work_notes(student_id);
