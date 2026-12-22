-- The daily register. A row for every student on a day the register was
-- taken, present ones too, so a day with no rows means "not taken".
CREATE TABLE attendance (
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    day TEXT NOT NULL,                              -- Gregorian ISO date
    status TEXT NOT NULL CHECK (status IN ('present', 'absent', 'late', 'excused')),
    note TEXT NOT NULL DEFAULT '',
    recorded_by TEXT REFERENCES staff(id),
    recorded_at REAL NOT NULL,
    PRIMARY KEY (class_section_id, day, student_id)
);
CREATE INDEX idx_attendance_student ON attendance(student_id, day);
