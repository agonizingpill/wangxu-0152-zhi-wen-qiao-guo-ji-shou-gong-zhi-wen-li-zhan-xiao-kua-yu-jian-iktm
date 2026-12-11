CREATE TABLE translations (
    term TEXT PRIMARY KEY,
    texture TEXT NOT NULL REFERENCES textures(texture),
    language TEXT NOT NULL CHECK(language IN ('fr','en','es')),
    phrase TEXT NOT NULL,
    confidence INTEGER NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'proposed' CHECK(status IN ('proposed','accepted','retracted')),
    UNIQUE(texture,language,phrase)
);
