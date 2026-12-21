-- Small facts the app remembers about itself, e.g. when a backup was last copied to USB.
CREATE TABLE system_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at REAL NOT NULL
);
