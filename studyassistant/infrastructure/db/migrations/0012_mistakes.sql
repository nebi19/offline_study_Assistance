-- The exercise as the student saw it, kept only for a signed-in student's answer
-- that the calculator or the teacher's answer key marked wrong, so the student
-- can try it again later ("Try again" on their page). Textbook text only.
ALTER TABLE exercise_attempts ADD COLUMN exercise_json TEXT;
CREATE INDEX idx_exercise_attempts_student ON exercise_attempts(student_id, exercise_key);
