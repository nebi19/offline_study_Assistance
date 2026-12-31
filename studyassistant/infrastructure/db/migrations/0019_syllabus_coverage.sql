-- Syllabus coverage (see domain/school/coverage.py).
-- Dates are Gregorian ISO dates, like the other tables.
CREATE TABLE coverage_taught (
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    section_id TEXT NOT NULL,                -- textbook section
    taught_on TEXT NOT NULL,
    marked_by TEXT NOT NULL REFERENCES staff(id),
    marked_at REAL NOT NULL,
    PRIMARY KEY (class_section_id, section_id)
);
-- Only units given their own finish date; the rest of the plan is worked out.
CREATE TABLE coverage_finish_dates (
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    unit_id TEXT NOT NULL,
    finish_on TEXT NOT NULL,
    PRIMARY KEY (class_section_id, unit_id)
);
