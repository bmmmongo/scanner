"""
Presence board feature — the live board, enrollment, tap recording, /api.

    routes.py   the Blueprint: /, /enroll, /api/*
    service.py  record_tap(), enroll(), current_state()
    templates/  board/index.html, board/enroll.html

service.py imports no Flask. hardware/reader.py imports record_tap() from it to
get the tap logic without dragging a web server onto the Pi.
"""

from .routes import bp

__all__ = ["bp"]
