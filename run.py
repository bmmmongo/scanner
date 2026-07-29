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

if __name__ == "__main__":
    init_db()
    start_scheduler()
    
    app = create_app()
    app.run(host="0.0.0.0", port=5002, debug=False, use_reloader=False)