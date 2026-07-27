"""
Admin HTTP layer — managing people and cards.

A SECOND blueprint, mounted under /admin. Same pattern as routes.py: no logic
here, every route is a thin call into people.py. Keeping admin separate means
it can be locked down (or removed) as one unit later.

NOTE: there is no authentication on these routes. Anyone who can reach the app
can rename or delete people. Fine for a hardware-free demo on one machine; NOT
fine once this runs on a real network. See the auth card in the backlog.
"""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from .service import (
    add_card,
    deactivate_person,
    delete_person,
    list_people,
    reactivate_person,
    rename_person,
    set_card_active,
)

bp = Blueprint("admin", __name__, url_prefix="/admin", template_folder="templates")


@bp.route("/")
def index():
    return render_template("admin/index.html", people=list_people())


@bp.route("/person/<int:person_id>/rename", methods=["POST"])
def rename(person_id):
    new_name = request.form.get("name", "")
    if rename_person(person_id, new_name):
        flash(f"Renamed to {new_name.strip()}.", "ok")
    else:
        flash("A name is required.", "warn")
    return redirect(url_for("admin.index"))


@bp.route("/person/<int:person_id>/deactivate", methods=["POST"])
def deactivate(person_id):
    deactivate_person(person_id)
    flash("Marked as left. Their cards are off; history kept.", "ok")
    return redirect(url_for("admin.index"))


@bp.route("/person/<int:person_id>/reactivate", methods=["POST"])
def reactivate(person_id):
    reactivate_person(person_id)
    flash("Reactivated. Issue them a card to let them tap in.", "ok")
    return redirect(url_for("admin.index"))


@bp.route("/person/<int:person_id>/add-card", methods=["POST"])
def issue_card(person_id):
    uid = request.form.get("card_uid", "")
    if add_card(person_id, uid):
        flash(f"Card {uid.strip()} issued.", "ok")
    else:
        flash("That UID is blank or already in use.", "warn")
    return redirect(url_for("admin.index"))


@bp.route("/card/<card_uid>/toggle", methods=["POST"])
def toggle_card(card_uid):
    make_active = request.form.get("active") == "1"
    set_card_active(card_uid, make_active)
    flash(f"Card {card_uid} {'reactivated' if make_active else 'deactivated'}.", "ok")
    return redirect(url_for("admin.index"))


@bp.route("/person/<int:person_id>/delete", methods=["POST"])
def delete(person_id):
    # Typed confirmation, because this is irreversible and destroys history.
    if request.form.get("confirm", "").strip().upper() != "DELETE":
        flash('Type DELETE to confirm. Nothing was deleted.', "warn")
        return redirect(url_for("admin.index"))
    destroyed = delete_person(person_id)
    flash(f"Person erased permanently, along with {destroyed} event(s).", "warn")
    return redirect(url_for("admin.index"))
