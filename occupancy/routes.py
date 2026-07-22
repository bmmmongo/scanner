"""
HTTP layer — URLs in, responses out.

Holds no business logic: every route is a thin call into taps.py. A Blueprint
groups routes so they can be registered onto an app later — roughly what
@RequestMapping on a @RestController does in Spring.
"""

from flask import Blueprint, jsonify, redirect, render_template, request, url_for

from .taps import current_state, enroll, record_tap

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("board.html")


@bp.route("/api/state")
def api_state():
    return jsonify(current_state())


@bp.route("/api/tap/<card_uid>", methods=["POST"])
def api_tap(card_uid):
    return jsonify(record_tap(card_uid))


@bp.route("/enroll", methods=["GET", "POST"])
def enroll_view():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        uid = request.form.get("card_uid", "").strip()
        if name and uid:
            enroll(name, uid)
        # POST-redirect-GET: a browser refresh shouldn't resubmit the form.
        return redirect(url_for("main.index"))
    return render_template("enroll.html")
