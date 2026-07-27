"""
Settings and paths — the one place that knows where things live on disk.

Paths are anchored to this file, not the shell's current directory, so the app
behaves the same however you launch it.
"""

import os
from pathlib import Path

# .../scanner/occupancy/core/config.py
CORE_DIR = Path(__file__).resolve().parent      # .../occupancy/core
PACKAGE_DIR = CORE_DIR.parent                   # .../occupancy
BASE_DIR = PACKAGE_DIR.parent                   # .../scanner (project root)

# SQL lives with the code that runs it.
SQL_DIR = CORE_DIR / "sql"
SCHEMA_PATH = SQL_DIR / "schema.sql"
REPORTS_PATH = SQL_DIR / "reports.sql"

# OCCUPANCY_DB lets tests (or a deployment) point at a different file without
# touching code. The database itself stays at the project root, outside the
# package — it's data, not source, and .gitignore excludes it.
DB_PATH = Path(os.environ.get("OCCUPANCY_DB", BASE_DIR / "occupancy.db"))
