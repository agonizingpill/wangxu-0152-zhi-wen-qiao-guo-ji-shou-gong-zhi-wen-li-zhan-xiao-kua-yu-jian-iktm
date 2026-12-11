CREATE TABLE sheets (
    sheet TEXT PRIMARY KEY,
    texture TEXT NOT NULL REFERENCES textures(texture),
    maker TEXT NOT NULL,
    stock INTEGER NOT NULL CHECK(stock>=0),
    region TEXT NOT NULL,
    public_name TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'offered' CHECK(state IN ('offered','removed')),
    UNIQUE(maker,public_name)
);
