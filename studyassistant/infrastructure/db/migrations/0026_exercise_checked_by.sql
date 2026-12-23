-- Who decided an exercise answer: calculator, teacher (answer key) or model.
-- A "wrong" from the AI model alone is not counted against a student.
-- Kept in its own column because given_json is emptied when records grow old.
ALTER TABLE exercise_attempts ADD COLUMN checked_by TEXT;
UPDATE exercise_attempts SET checked_by = CASE WHEN json_valid(given_json) THEN json_extract(given_json, '$.checked_by') END
 WHERE given_json IS NOT NULL;
-- exercise_json was only kept for answers that were surely wrong.
UPDATE exercise_attempts SET checked_by = 'calculator' WHERE checked_by IS NULL AND exercise_json IS NOT NULL;
