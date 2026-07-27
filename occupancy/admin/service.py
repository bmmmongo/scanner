"""
People and card administration — the domain logic behind the admin page.

Separate from taps.py: that module is about presence, this one is about who
exists and which cards they carry. Like taps.py, it imports no Flask.

The guiding rule here: a person leaving is NOT a delete. Their events are the
building's history — reports, muster lists, hours worked. Deactivating hides
them from the live board while the history survives. delete_person() exists for
genuine erasure requests and says plainly what it destroys.
"""

from datetime import datetime

from ..core.db import connect


def list_people(include_inactive=True):
    """Everyone, with their cards and current in/out status, for the admin page."""
    conn = connect()
    people = conn.execute(
        """SELECT p.person_id, p.name, p.active,
                  (SELECT e.direction FROM events e
                    WHERE e.person_id = p.person_id
                    ORDER BY e.id DESC LIMIT 1) AS last_direction,
                  (SELECT COUNT(*) FROM events e
                    WHERE e.person_id = p.person_id) AS event_count
             FROM people p
            ORDER BY p.active DESC, p.name"""
    ).fetchall()

    cards = conn.execute(
        "SELECT card_uid, person_id, active FROM cards ORDER BY active DESC, card_uid"
    ).fetchall()
    conn.close()

    by_person = {}
    for c in cards:
        by_person.setdefault(c["person_id"], []).append(
            {"uid": c["card_uid"], "active": bool(c["active"])}
        )

    out = []
    for p in people:
        if not include_inactive and not p["active"]:
            continue
        out.append(
            {
                "person_id": p["person_id"],
                "name": p["name"],
                "active": bool(p["active"]),
                "present": p["last_direction"] == "IN",
                "event_count": p["event_count"],
                "cards": by_person.get(p["person_id"], []),
            }
        )
    return out


def rename_person(person_id, new_name):
    """
    Change a person's name.

    Cheap and safe: events key on person_id and join the name in at read time,
    so every past event, the board, and all reports pick up the new name at
    once. Nothing to migrate.
    """
    new_name = (new_name or "").strip()
    if not new_name:
        return False
    conn = connect()
    conn.execute(
        "UPDATE people SET name = ? WHERE person_id = ?", (new_name, person_id)
    )
    conn.commit()
    conn.close()
    return True


def _sign_out_if_present(conn, person_id):
    """Append an OUT event if this person's latest event was an IN."""
    last = conn.execute(
        "SELECT direction, card_uid FROM events WHERE person_id = ? ORDER BY id DESC LIMIT 1",
        (person_id,),
    ).fetchone()
    if last and last["direction"] == "IN":
        conn.execute(
            "INSERT INTO events(person_id, card_uid, direction, ts) VALUES (?,?,'OUT',?)",
            (
                person_id,
                last["card_uid"],
                datetime.now().isoformat(timespec="seconds"),
            ),
        )


def deactivate_person(person_id):
    """
    Mark someone as left: their cards stop working and they leave the board.

    Signs them out first if they're still showing as IN — otherwise they'd sit
    in the building forever. History is untouched.
    """
    conn = connect()
    _sign_out_if_present(conn, person_id)
    conn.execute("UPDATE people SET active = 0 WHERE person_id = ?", (person_id,))
    conn.execute("UPDATE cards SET active = 0 WHERE person_id = ?", (person_id,))
    conn.commit()
    conn.close()
    return True


def reactivate_person(person_id):
    """Undo a deactivation. Cards stay off — issue a fresh one deliberately."""
    conn = connect()
    conn.execute("UPDATE people SET active = 1 WHERE person_id = ?", (person_id,))
    conn.commit()
    conn.close()
    return True


def set_card_active(card_uid, active):
    """Deactivate a lost card, or bring one back. Never deletes the row."""
    conn = connect()
    conn.execute(
        "UPDATE cards SET active = ? WHERE card_uid = ?",
        (1 if active else 0, card_uid),
    )
    conn.commit()
    conn.close()
    return True


def add_card(person_id, card_uid):
    """
    Issue another card to an existing person — the card-reissue flow.

    This is what the people/cards split was for: the new card points at the same
    person_id, so their history stays in one piece.
    """
    card_uid = (card_uid or "").strip()
    if not card_uid:
        return False
    conn = connect()
    exists = conn.execute(
        "SELECT 1 FROM cards WHERE card_uid = ?", (card_uid,)
    ).fetchone()
    if exists:
        conn.close()
        return False
    conn.execute(
        "INSERT INTO cards(card_uid, person_id, active) VALUES (?, ?, 1)",
        (card_uid, person_id),
    )
    conn.commit()
    conn.close()
    return True


def delete_person(person_id):
    """
    Permanently erase a person, their cards, and ALL their events.

    Destructive and irreversible. This is not the tool for someone leaving —
    use deactivate_person() for that. It exists for genuine erasure requests
    (GDPR right to be forgotten) and for cleaning up a mistaken enrollment.

    Returns the number of events destroyed, so the caller can report it.
    """
    conn = connect()
    n = conn.execute(
        "SELECT COUNT(*) c FROM events WHERE person_id = ?", (person_id,)
    ).fetchone()["c"]
    # Delete children first — the foreign keys point this way.
    conn.execute("DELETE FROM events WHERE person_id = ?", (person_id,))
    conn.execute("DELETE FROM cards WHERE person_id = ?", (person_id,))
    conn.execute("DELETE FROM people WHERE person_id = ?", (person_id,))
    conn.commit()
    conn.close()
    return n
