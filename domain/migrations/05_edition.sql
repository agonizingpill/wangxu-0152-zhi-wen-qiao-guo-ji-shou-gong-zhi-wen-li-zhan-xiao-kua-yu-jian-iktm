CREATE TABLE editions (
    edition TEXT PRIMARY KEY,
    language TEXT NOT NULL,
    minimum INTEGER NOT NULL,
    threshold REAL NOT NULL CHECK(threshold BETWEEN 0 AND 1),
    signature TEXT,
    score REAL,
    state TEXT NOT NULL DEFAULT 'serving' CHECK(state IN ('serving','stale')),
    release_number INTEGER NOT NULL DEFAULT 1
);
