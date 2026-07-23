"""
Development entry point.

    python run.py   ->  open http://localhost:5000

This is the only file that starts a server. Everything else is importable
without side effects, which is what lets the tests and the Pi daemon reuse
the same code.
"""

from occupancy import create_app
from occupancy.db import init_db
from occupancy.scheduler import start_scheduler
import os


if __name__ == "__main__":
    init_db()
    app = create_app()

    debug = True

    # Werkzeug launches a parent and child process in debug mode.
    # Start the scheduler only in the child that runs the application.
    if not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        start_scheduler()

    app.run(host="0.0.0.0", port=5002, debug=debug,)