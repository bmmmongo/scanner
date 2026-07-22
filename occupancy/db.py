"""
Storage layer — connections and schema setup.

Knows about SQLite. Knows nothing about Flask, HTTP, or the UI.
"""

import sqlite3

from . import config

# Demo people + cards, seeded only into a brand-new database.
# UIDs are strings of integers — the same form SimpleMFRC522.read() returns —
# so the real reader daemon will match these without changes.
SEED = [
    ("Alice Chen", "728311094501"),
    ("Bob Osei", "551203847812"),
    ("Carol Diaz", "998412300765"),
    ("Dan Reyes", "310928475610"),
    ("Erin Walsh", "874016529233"),
]


def connect():
    """Open a connection with the settings every caller needs."""
    # Read config.DB_PATH at call time, not import time, so tests can point it
    # somewhere else before the first connection is made.
    conn = sqlite3.connect(config.DB_PATH)
    # Rows behave like dicts: row["name"] instead of row[0].
    conn.row_factory = sqlite3.Row
    # SQLite ships with foreign-key enforcement OFF; switch it on per connection
    # so the REFERENCES constraints in sql/schema.sql are actually enforced.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(seed=True):
    """Create tables if absent; seed demo data only on a fresh database."""
    fresh = not config.DB_PATH.exists()
    conn = connect()
    conn.executescript(config.SCHEMA_PATH.read_text())
    if fresh and seed:
        for name, uid in SEED:
            cur = conn.execute("INSERT INTO people(name) VALUES (?)", (name,))
            conn.execute(
                "INSERT INTO cards(card_uid, person_id) VALUES (?, ?)",
                (uid, cur.lastrowid),
            )
        conn.commit()
    conn.close()
