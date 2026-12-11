CREATE TABLE IF NOT EXISTS trial_groups (
    trial_group TEXT PRIMARY KEY,
    language TEXT NOT NULL,
    query_phrase TEXT NOT NULL,
    base INTEGER NOT NULL DEFAULT 1,
    sheet_count INTEGER NOT NULL CHECK(sheet_count>0)
);

CREATE TABLE IF NOT EXISTS trial_sheets (
    trial_group TEXT NOT NULL REFERENCES trial_groups(trial_group),
    sheet_no INTEGER NOT NULL,
    language TEXT NOT NULL,
    query_phrase TEXT NOT NULL,
    placements TEXT NOT NULL,
    available TEXT NOT NULL,
    grade_snapshot TEXT NOT NULL,
    score REAL NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    opened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(trial_group, sheet_no)
);
