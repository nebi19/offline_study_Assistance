-- Work for some students of a class only (practice set from the mastery grid).
-- An assignment with no rows here is for the whole class, as before.
CREATE TABLE assignment_students (
    assignment_id TEXT NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    PRIMARY KEY (assignment_id, student_id)
);
CREATE INDEX idx_assignment_students_student ON assignment_students(student_id);

-- 1-to-5 peer groups: a leader and up to five classmates who study together.
CREATE TABLE peer_groups (
    id TEXT PRIMARY KEY,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    leader_student_id TEXT REFERENCES students(id) ON DELETE SET NULL,
    created_by TEXT NOT NULL REFERENCES staff(id),
    created_at REAL NOT NULL,
    UNIQUE (class_section_id, number)
);

-- The leader is a member too. A student is in at most one group of a class.
CREATE TABLE peer_group_members (
    group_id TEXT NOT NULL REFERENCES peer_groups(id) ON DELETE CASCADE,
    class_section_id TEXT NOT NULL,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    PRIMARY KEY (class_section_id, student_id)
);
CREATE INDEX idx_peer_group_members_group ON peer_group_members(group_id);
