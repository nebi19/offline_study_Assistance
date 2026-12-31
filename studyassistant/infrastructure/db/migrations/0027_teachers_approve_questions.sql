-- The school may let its teachers approve questions for the question bank, not only academic leads.
ALTER TABLE school ADD COLUMN teachers_approve_questions INTEGER NOT NULL DEFAULT 0;
