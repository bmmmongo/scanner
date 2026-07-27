"""
Admin feature — managing people and the cards they carry.

    routes.py   the Blueprint, mounted at /admin
    service.py  rename, deactivate, reissue cards, delete
    templates/  admin/index.html

Depends on core only. Nothing in board/ imports from here, and nothing here
imports from board/ — the two features are independent.
"""

from .routes import bp

__all__ = ["bp"]
