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
    # so the REFERENCES constraints in core/sql/schema.sql are actually enforced.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _ensure_column(conn, table, column, definition):
    """
    Add a column if it's missing. CREATE TABLE IF NOT EXISTS only creates whole
    tables, so a database made before a column existed never gains it. This is a
    poor man's migration — fine at this scale, but if the schema keeps evolving,
    move to a real migration tool rather than piling these up.
    """
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        conn.commit()


def init_db(seed=True):
    """Create tables if absent; seed demo data only on a fresh database."""
    fresh = not config.DB_PATH.exists()
    conn = connect()
    conn.executescript(config.SCHEMA_PATH.read_text())
    _ensure_column(conn, "people", "active", "INTEGER NOT NULL DEFAULT 1")
    _ensure_column(conn, "events", "source", "TEXT NOT NULL DEFAULT 'CARD'")
    if fresh and seed:
        for name, uid in SEED:
            cur = conn.execute("INSERT INTO people(name) VALUES (?)", (name,))
            conn.execute(
                "INSERT INTO cards(card_uid, person_id) VALUES (?, ?)",
                (uid, cur.lastrowid),
            )
        conn.commit()
    conn.close()
