CREATE TABLE IF NOT EXISTS demo_manifest (
    fixture TEXT PRIMARY KEY,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE textures (
    texture TEXT PRIMARY KEY,
    workshop TEXT NOT NULL,
    family TEXT NOT NULL CHECK(family IN ('laid','wove','flecked')),
    roughness INTEGER NOT NULL CHECK(roughness BETWEEN 1 AND 5),
    weight INTEGER NOT NULL CHECK(weight>0),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'displayed' CHECK(state IN ('displayed','withdrawn')),
    UNIQUE(workshop,texture)
);
