CREATE TABLE judgments (
    judgment TEXT PRIMARY KEY,
    language TEXT NOT NULL,
    query_phrase TEXT NOT NULL,
    texture TEXT NOT NULL REFERENCES textures(texture),
    grade INTEGER NOT NULL CHECK(grade BETWEEN 0 AND 3),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'active' CHECK(state IN ('active','discarded')),
    UNIQUE(language,query_phrase,texture)
);
