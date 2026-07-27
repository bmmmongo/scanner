"""
The occupancy application package, organised by feature.

    core/       shared infrastructure — config, db, sql
    board/      presence board: routes + logic + templates
    admin/      managing people: routes + logic + templates
    templates/  base.html, the shell both features extend
    static/     css/ and js/, shared

Each feature folder holds everything that feature needs. Adding one means
creating a folder and adding a line to `features` below — nothing else in the
project changes.

Importing this package gives you create_app() but never starts a server.
"""

import os

from flask import Flask

from .admin import bp as admin_bp
from .board import bp as board_bp

# Every feature blueprint in the app. Add new features here.
features = (board_bp, admin_bp)


def create_app():
    """
    App factory. Building the app inside a function (rather than at import
    time) means tests can spin up their own instance with different settings,
    and importing this package never has the side effect of creating a server.
    """
    app = Flask(__name__)  # finds the shared templates/ and static/ folders
    # Needed to sign the session cookie that carries flash messages. A random
    # dev default means restarting just clears old flashes; set SECRET_KEY in
    # the environment for anything real.
    app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))
    for bp in features:
        app.register_blueprint(bp)
    return app
