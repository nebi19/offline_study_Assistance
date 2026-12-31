-- Daily lesson plans: one textbook section, one period, four stages.
CREATE TABLE lesson_plans (
    id TEXT PRIMARY KEY,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    unit_id TEXT NOT NULL,
    section_id TEXT NOT NULL,
    title TEXT NOT NULL,
    created_by TEXT NOT NULL REFERENCES staff(id),
    period_minutes INTEGER NOT NULL DEFAULT 40,
    lesson_on TEXT,                          -- Gregorian ISO date, like the other tables
    objectives_json TEXT NOT NULL DEFAULT '[]',
    materials_json TEXT NOT NULL DEFAULT '[]',
    steps_json TEXT NOT NULL DEFAULT '[]',
    assessment_json TEXT NOT NULL DEFAULT '[]',
    homework TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'ready' CHECK (state IN ('writing', 'ready', 'failed')),
    message TEXT NOT NULL DEFAULT '',
    written_by_ai INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE INDEX idx_lesson_plans_class ON lesson_plans(class_section_id, lesson_on);
CREATE INDEX idx_lesson_plans_author ON lesson_plans(created_by, created_at);
