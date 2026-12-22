-- Mock exams are contests over the whole exam syllabus (see application/school/readiness.py).
ALTER TABLE contests ADD COLUMN kind TEXT NOT NULL DEFAULT 'contest' CHECK (kind IN ('contest', 'mock'));
CREATE INDEX idx_contest_answers_student ON contest_answers(student_id, practice);
