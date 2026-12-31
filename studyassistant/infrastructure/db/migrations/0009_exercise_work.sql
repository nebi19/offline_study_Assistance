-- Chosen textbook exercises as class work.
--
-- The exercises are copied into the assignment as the students saw them when it
-- was set, so the work stays the same if the textbook text is imported again.
-- A row with exercises is kind 'exercises' in the app. The kind column stays
-- 'section' for it: changing that column's CHECK would mean rebuilding a table
-- that gradebook rows cascade from.
ALTER TABLE assignments ADD COLUMN exercises_json TEXT NOT NULL DEFAULT '[]';

-- Which exercise was answered (see domain/school/learning.py: Exercise.key).
ALTER TABLE exercise_attempts ADD COLUMN exercise_key TEXT;
CREATE INDEX idx_exercise_attempts_key ON exercise_attempts(class_section_id, exercise_key);
