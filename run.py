"""
Development entry point.

    python run.py   ->  open http://localhost:5000

This is the only file that starts a server. Everything else is importable
without side effects, which is what lets the tests and the Pi daemon reuse
the same code.
"""

from occupancy import create_app
from occupancy.core.db import init_db

if __name__ == "__main__":
    init_db()
    create_app().run(host="0.0.0.0", port=5000, debug=True)
