-- Gradebook: assessment plans, marks, quizzes that count, and submit/lock.

-- The plan is shared by every class of a grade, so results are comparable.
CREATE TABLE assessment_components (
    id TEXT PRIMARY KEY,
    subject_id TEXT NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    grade TEXT NOT NULL,
    term_id TEXT NOT NULL REFERENCES terms(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    name TEXT NOT NULL,
    weight REAL NOT NULL CHECK (weight > 0 AND weight <= 100),
    max_mark REAL NOT NULL CHECK (max_mark > 0)
);
CREATE INDEX idx_components_plan ON assessment_components(term_id, grade, subject_id);

CREATE TABLE marks (
    component_id TEXT NOT NULL REFERENCES assessment_components(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    score REAL NOT NULL CHECK (score >= 0),
    source TEXT NOT NULL CHECK (source IN ('manual', 'quiz')),
    entered_by TEXT REFERENCES staff(id),
    updated_at REAL NOT NULL,
    PRIMARY KEY (component_id, student_id)
);
CREATE INDEX idx_marks_student ON marks(student_id);

-- App quizzes a teacher counts toward a component, for their class.
CREATE TABLE component_quizzes (
    component_id TEXT NOT NULL REFERENCES assessment_components(id) ON DELETE CASCADE,
    assignment_id TEXT NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
    PRIMARY KEY (component_id, assignment_id)
);

-- One class's marks for a subject and term. No row means open.
CREATE TABLE mark_sheets (
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    subject_id TEXT NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    term_id TEXT NOT NULL REFERENCES terms(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('open', 'submitted', 'locked')),
    changed_by TEXT REFERENCES staff(id),
    changed_at REAL NOT NULL,
    PRIMARY KEY (class_section_id, subject_id, term_id)
);
