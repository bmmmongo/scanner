"""
The occupancy application package.

    config.py     paths and settings
    db.py         SQLite connections + schema init
    taps.py       domain logic — record_tap(), current_state()
    routes.py     HTTP routes (Blueprint)
    templates/    board.html, enroll.html
    static/       board.css, board.js

Importing this package gives you create_app() but never starts a server.
"""

from flask import Flask

from .routes import bp


def create_app():
    """
    App factory. Building the app inside a function (rather than at import
    time) means tests can spin up their own instance with different settings,
    and importing this package never has the side effect of creating a server.
    """
    app = Flask(__name__)  # templates/ and static/ resolve inside this package
    app.register_blueprint(bp)
    return app
