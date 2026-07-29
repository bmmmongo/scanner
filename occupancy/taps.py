"""
Domain logic — what a tap means and how occupancy is derived.

Deliberately free of any Flask import. The web layer calls into here, and so
will the hardware daemon on the Pi:

    from occupancy.taps import record_tap

That import pulls in SQLite and nothing else — no web server tags along.
"""

from datetime import datetime

from .db import connect


def record_tap(card_uid):
    """
    The seam: every tap in the system funnels through this function.

    The on-screen virtual reader calls it now; the real RC522 daemon will call
    it later with a UID read over SPI. Returns a plain dict so the caller
    decides what to do with the outcome — the web layer turns it into JSON,
    the daemon might blink an LED.
    """
    # Coerce to str so every caller stores the UID in one canonical format.
    # The hardware library hands back an int; a URL hands back a string.
    card_uid = str(card_uid)

    conn = connect()
    card = conn.execute(
        """SELECT p.person_id, p.name
             FROM cards c JOIN people p ON c.person_id = p.person_id
            WHERE c.card_uid = ? AND c.active = 1""",
        (card_uid,),
    ).fetchone()

    if card is None:
        conn.close()
        return {"status": "unknown", "card_uid": card_uid}

    # Order by id, not ts: id is the autoincrement, so "highest" is
    # unambiguously the latest insert even if two taps share a second.
    last = conn.execute(
        "SELECT direction FROM events WHERE person_id = ? ORDER BY id DESC LIMIT 1",
        (card["person_id"],),
    ).fetchone()
    new_dir = "OUT" if (last and last["direction"] == "IN") else "IN"

    conn.execute(
        """
        INSERT INTO events(person_id, card_uid, direction, source, ts)
        VALUES (?, ?, ?, 'CARD', ?)
        """,
        (
            card["person_id"],
            card_uid,
            new_dir,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()
    return {"status": "ok", "name": card["name"], "direction": new_dir}


def enroll(name, card_uid):
    """Map a card UID to a new person. Returns False if the UID is taken."""
    conn = connect()
    exists = conn.execute(
        "SELECT 1 FROM cards WHERE card_uid = ?", (card_uid,)
    ).fetchone()
    if exists:
        conn.close()
        return False
    cur = conn.execute("INSERT INTO people(name) VALUES (?)", (name,))
    conn.execute(
        "INSERT INTO cards(card_uid, person_id) VALUES (?, ?)", (card_uid, cur.lastrowid)
    )
    conn.commit()
    conn.close()
    return True


def _clock(ts):
    """Trim an ISO timestamp down to HH:MM for display."""
    return ts.split("T")[1][:5] if "T" in ts else ts


def current_state():
    """Everything the dashboard needs, in one dict."""
    conn = connect()

    # Who's in now: for each person take their latest event; keep the INs.
    # Occupancy is derived from history, never stored as a flag.
    present = conn.execute(
        """SELECT p.name, e.ts
             FROM events e
             JOIN (SELECT person_id, MAX(id) mid FROM events GROUP BY person_id) l
               ON e.person_id = l.person_id AND e.id = l.mid
             JOIN people p ON p.person_id = e.person_id
            WHERE e.direction = 'IN'
            ORDER BY e.id DESC""",
    ).fetchall()
    present_names = {r["name"] for r in present}

    badges = conn.execute(
        """SELECT c.card_uid, p.name
             FROM cards c JOIN people p ON c.person_id = p.person_id
            WHERE c.active = 1
            ORDER BY p.name""",
    ).fetchall()

    feed = conn.execute(
        """SELECT p.name, e.direction, e.source, e.ts, e.card_uid
            FROM events e JOIN people p ON p.person_id = e.person_id
            ORDER BY e.id DESC LIMIT 20""",
    ).fetchall()
    conn.close()

    return {
        "count": len(present),
        "present": [{"name": r["name"], "since": _clock(r["ts"])} for r in present],
        "badges": [
            {
                "uid": r["card_uid"],
                "name": r["name"],
                "present": r["name"] in present_names,
            }
            for r in badges
        ],
        "feed": [
            {
                "name": r["name"],
                "direction": r["direction"],
                "time": _clock(r["ts"]),
                "source": r["source"],
                "uid": r["card_uid"],
            }
            for r in feed
        ],
    }

def auto_checkout_present_people():
    timestamp = datetime.now().isoformat(timespec="seconds")
    conn = connect()

    try:
        conn.execute("BEGIN IMMEDIATE")

        present = conn.execute(
            """
            SELECT e.person_id, e.card_uid, p.name
            FROM events e
            JOIN (
                SELECT person_id, MAX(id) AS latest_id
                FROM events
                GROUP BY person_id
            ) latest
              ON e.person_id = latest.person_id
             AND e.id = latest.latest_id
            JOIN people p
              ON p.person_id = e.person_id
            WHERE e.direction = 'IN'
            ORDER BY p.name
            """
        ).fetchall()

        conn.executemany(
            """
            INSERT INTO events(
                person_id,
                card_uid,
                direction,
                source,
                ts
            )
            VALUES (?, ?, 'OUT', 'AUTO', ?)
            """,
            [
                (
                    person["person_id"],
                    person["card_uid"],
                    timestamp,
                )
                for person in present
            ],
        )

        conn.commit()

        return {
            "status": "ok",
            "checked_out": len(present),
            "names": [person["name"] for person in present],
            "timestamp": timestamp,
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def _completed_visit(check_in_event, check_out_event):
    check_in = datetime.fromisoformat(check_in_event["ts"])
    check_out = datetime.fromisoformat(check_out_event["ts"])

    duration_minutes = int(
        (check_out - check_in).total_seconds() // 60
    )

    return {
        "person_id": check_in_event["person_id"],
        "name": check_in_event["name"],
        "date": check_in.date().isoformat(),
        "check_in": check_in.isoformat(),
        "check_out": check_out.isoformat(),
        "duration_minutes": duration_minutes,
        "checkout_source": check_out_event["source"],
        "status": "COMPLETED",
    }

def _in_progress_visit(check_in_event):
    check_in = datetime.fromisoformat(check_in_event["ts"])

    return {
        "person_id": check_in_event["person_id"],
        "name": check_in_event["name"],
        "date": check_in.date().isoformat(),
        "check_in": check_in.isoformat(),
        "check_out": None,
        "duration_minutes": None,
        "checkout_source": None,
        "status": "IN_PROGRESS",
    }

def get_visits():
    conn = connect()

    try:
        events = conn.execute(
            """
            SELECT e.id, e.person_id, p.name, e.direction, e.source, e.ts
            FROM events e
            JOIN people p
              ON p.person_id = e.person_id
            ORDER BY e.id
            """
        ).fetchall()
    finally:
        conn.close()

    open_visits = {}
    visits = []

    for event in events:
        person_id = event["person_id"]

        if event["direction"] == "IN":
            open_visits[person_id] = event
            continue

        if event["direction"] == "OUT":
            check_in_event = open_visits.pop(person_id, None)

            if check_in_event is None:
                continue

            visits.append(
                _completed_visit(
                    check_in_event,
                    event,
                )
            )

    for check_in_event in open_visits.values():
        visits.append(_in_progress_visit(check_in_event))

    return sorted(
        visits,
        key=lambda visit: visit["check_in"],
        reverse=True,
    )
