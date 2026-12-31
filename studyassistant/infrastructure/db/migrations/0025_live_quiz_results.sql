-- Results of finished live class quizzes (see application/school/live_results.py).
-- The game itself is played in memory; when it finishes (or the teacher ends it
-- early) one copy is written here, so students can look back at their answers
-- and teachers at which questions were hard. Written once per game (id is the
-- in-memory game's id), so saving twice changes nothing.
CREATE TABLE live_game_results (
    id TEXT PRIMARY KEY,
    class_section_id TEXT NOT NULL REFERENCES class_sections(id) ON DELETE CASCADE,
    host_staff_id TEXT REFERENCES staff(id) ON DELETE SET NULL,
    class_label TEXT NOT NULL,
    unit_id TEXT NOT NULL,
    unit_label TEXT NOT NULL,
    seconds INTEGER NOT NULL,              -- time to answer one question
    started_at REAL NOT NULL,
    finished_at REAL NOT NULL,
    ended_early INTEGER NOT NULL DEFAULT 0,
    questions_json TEXT NOT NULL           -- the questions asked: question, options, answer_index, explanation
);
CREATE INDEX idx_live_game_results_class ON live_game_results(class_section_id, finished_at);

-- One row per player. student_id is NULL for players who joined without signing in.
-- A student's rows go with the student.
CREATE TABLE live_game_players (
    game_id TEXT NOT NULL REFERENCES live_game_results(id) ON DELETE CASCADE,
    player_id TEXT NOT NULL,
    student_id TEXT REFERENCES students(id) ON DELETE CASCADE,
    name TEXT NOT NULL,                    -- as shown on the board
    points INTEGER NOT NULL,
    rank INTEGER NOT NULL,
    correct INTEGER NOT NULL,
    PRIMARY KEY (game_id, player_id)
);
CREATE INDEX idx_live_game_players_student ON live_game_players(student_id);

-- What each player answered. Questions a player did not answer have no row.
CREATE TABLE live_game_answers (
    game_id TEXT NOT NULL,
    player_id TEXT NOT NULL,
    question_no INTEGER NOT NULL,          -- 0-based, as in questions_json
    choice INTEGER NOT NULL,
    correct INTEGER NOT NULL,
    points INTEGER NOT NULL,
    seconds REAL,                          -- time taken to answer
    PRIMARY KEY (game_id, player_id, question_no),
    FOREIGN KEY (game_id, player_id) REFERENCES live_game_players(game_id, player_id) ON DELETE CASCADE
);
