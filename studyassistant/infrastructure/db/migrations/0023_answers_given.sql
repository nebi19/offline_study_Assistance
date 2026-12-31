-- What the student answered, so past work can be looked at again (see domain/school/my_work.py).
-- Kept for signed-in students only; NULL for everything answered before this was added.
ALTER TABLE quiz_answers ADD COLUMN chosen INTEGER;            -- the option's place; -1 when left empty
-- The exercise as the student saw it, their answer, and what the check said (JSON).
-- exercise_json stays apart: it marks the sure mistakes that "Try again" lists.
ALTER TABLE exercise_attempts ADD COLUMN given_json TEXT;
CREATE INDEX idx_quiz_attempts_student ON quiz_attempts(student_id, submitted_at);
CREATE INDEX idx_exercise_attempts_student_at ON exercise_attempts(student_id, checked_at);
-- The contests a student took part in, whatever class they were in then.
CREATE INDEX idx_contest_entries_student ON contest_entries(student_id);
