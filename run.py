"""
Development entry point.

    python run.py   ->  open http://localhost:5000

The only file that starts a server. Everything else is importable without side
effects, which is what lets the tests and the Pi daemon reuse the same code.
"""

import os

from occupancy import create_app
from occupancy.core.db import init_db
from occupancy.core.scheduler import start_scheduler

if __name__ == "__main__":
    init_db()

    DEBUG = True

    # The scheduler runs in-process, so it must start exactly once. With
    # debug=True Flask's reloader runs the app in TWO processes (a watcher +
    # the worker); only the worker sets WERKZEUG_RUN_MAIN=true. Starting the
    # scheduler only in the worker keeps dev auto-reload AND avoids two
    # schedulers checking everyone out twice at 21:00. With debug off there's
    # one process and `not DEBUG` starts it there.
    if not DEBUG or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        start_scheduler()

    create_app().run(host="0.0.0.0", port=5000, debug=DEBUG)
