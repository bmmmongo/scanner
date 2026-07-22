"""
Settings and paths — the one place that knows where things live on disk.

Paths are anchored to the project root, not the shell's current directory, so
the app behaves the same however you launch it.
"""

import os
from pathlib import Path

# .../project/occupancy/config.py -> parents[1] is the project root.
BASE_DIR = Path(__file__).resolve().parents[1]
SQL_DIR = BASE_DIR / "sql"

SCHEMA_PATH = SQL_DIR / "schema.sql"

# OCCUPANCY_DB lets tests (or a deployment) point at a different file without
# touching code. Falls back to a db next to the project.
DB_PATH = Path(os.environ.get("OCCUPANCY_DB", BASE_DIR / "occupancy.db"))
