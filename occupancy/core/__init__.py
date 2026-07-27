"""
Shared infrastructure — the things every feature needs and none of them owns.

    config.py   paths and settings
    db.py       SQLite connections, schema init, demo seed, migrations
    sql/        schema.sql, reports.sql

Features depend on core. Core never depends on a feature — that's what keeps
features independent of each other.
"""
