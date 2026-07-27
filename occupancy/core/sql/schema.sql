-- schema.sql — building occupancy tracker
-- People are separate from the cards they carry, so a lost/reissued card
-- never splits a person's history. Events key on person_id (robust across
-- card swaps) and also record which physical card_uid was tapped (for audit).

CREATE TABLE IF NOT EXISTS people (
    person_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    -- 0 = left the organisation. A soft flag, not a delete: their event history
    -- survives for reports and muster lists. See admin page.
    active    INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS cards (
    card_uid  TEXT PRIMARY KEY,                 -- the UID read over SPI
    person_id INTEGER NOT NULL REFERENCES people(person_id),
    active    INTEGER NOT NULL DEFAULT 1         -- 0 = deactivated / lost
);

CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id INTEGER NOT NULL REFERENCES people(person_id),
    card_uid  TEXT NOT NULL,                     -- which card was tapped
    direction TEXT NOT NULL CHECK (direction IN ('IN','OUT')),
    -- how the event was created: a real card tap, or the nightly auto-checkout.
    source    TEXT NOT NULL DEFAULT 'CARD' CHECK (source IN ('CARD','AUTO')),
    ts        TEXT NOT NULL                      -- ISO timestamp
);

CREATE INDEX IF NOT EXISTS idx_events_person ON events(person_id, id);
CREATE INDEX IF NOT EXISTS idx_cards_active  ON cards(active);
