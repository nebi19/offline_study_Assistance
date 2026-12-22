-- Tutoring groups: a teacher's own groups next to the classes the school gives them.
--
-- A group is a class section of kind 'tutoring', so class work, quizzes, live
-- quizzes and student sign-in work for it unchanged. Its members come from
-- tutoring_members instead of enrollments: a school student keeps their one
-- class for the year and can also be in groups. School lists, marks, report
-- cards and the at-risk list only look at kind 'class'.
ALTER TABLE class_sections ADD COLUMN kind TEXT NOT NULL DEFAULT 'class' CHECK (kind IN ('class', 'tutoring'));
ALTER TABLE class_sections ADD COLUMN owner_staff_id TEXT REFERENCES staff(id) ON DELETE CASCADE;
ALTER TABLE class_sections ADD COLUMN title TEXT NOT NULL DEFAULT '';
ALTER TABLE class_sections ADD COLUMN join_code TEXT;
CREATE UNIQUE INDEX unique_join_code ON class_sections(join_code) WHERE join_code IS NOT NULL;

CREATE TABLE tutoring_members (
    group_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    roster_no INTEGER NOT NULL CHECK (roster_no BETWEEN 1 AND 999),
    joined_at REAL NOT NULL,
    PRIMARY KEY (group_id, student_id)
);
CREATE INDEX idx_tutoring_members_student ON tutoring_members(student_id);

-- A learner a tutor added who is not a student of this school. Never listed with the school's students.
ALTER TABLE students ADD COLUMN guest_of TEXT REFERENCES staff(id) ON DELETE SET NULL;

-- Whether teachers may run groups, and whether with students from their own classes.
ALTER TABLE school ADD COLUMN tutoring_allowed INTEGER NOT NULL DEFAULT 0;
ALTER TABLE school ADD COLUMN tutoring_own_students INTEGER NOT NULL DEFAULT 0;
