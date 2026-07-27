"""
Tests for people and card administration.

The important ones here assert the design rule: deactivating a leaver must
preserve their events, while delete_person is the only thing allowed to
destroy them.
"""

import pytest

from occupancy.core import config, db
from occupancy.admin.service import (
    add_card,
    deactivate_person,
    delete_person,
    list_people,
    reactivate_person,
    rename_person,
    set_card_active,
)
from occupancy.board.service import current_state, record_tap

ALICE_UID = "728311094501"
BOB_UID = "551203847812"


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    yield


def _person(name):
    return next(p for p in list_people() if p["name"] == name)


def _event_count(person_id):
    conn = db.connect()
    n = conn.execute(
        "SELECT COUNT(*) c FROM events WHERE person_id = ?", (person_id,)
    ).fetchone()["c"]
    conn.close()
    return n


# --- renaming -------------------------------------------------------------

def test_rename_updates_the_name_everywhere(fresh_db):
    record_tap(ALICE_UID)
    alice = _person("Alice Chen")

    assert rename_person(alice["person_id"], "Alice Okonkwo") is True

    # The board joins the name in at read time, so past events follow along.
    assert [p["name"] for p in current_state()["present"]] == ["Alice Okonkwo"]
    assert _person("Alice Okonkwo")["event_count"] == 1


def test_rename_rejects_a_blank_name(fresh_db):
    alice = _person("Alice Chen")
    assert rename_person(alice["person_id"], "   ") is False
    assert _person("Alice Chen")["name"] == "Alice Chen"


# --- leaving (soft) -------------------------------------------------------

def test_deactivating_keeps_the_event_history(fresh_db):
    record_tap(ALICE_UID)
    record_tap(ALICE_UID)
    alice = _person("Alice Chen")
    before = _event_count(alice["person_id"])

    deactivate_person(alice["person_id"])

    # Nothing destroyed — the whole point of a soft leave.
    assert _event_count(alice["person_id"]) >= before


def test_deactivating_signs_them_out_of_the_building(fresh_db):
    record_tap(ALICE_UID)  # Alice is IN
    assert current_state()["count"] == 1

    deactivate_person(_person("Alice Chen")["person_id"])

    # Otherwise she'd sit in the building forever.
    assert current_state()["count"] == 0


def test_a_leavers_card_stops_working(fresh_db):
    deactivate_person(_person("Alice Chen")["person_id"])
    assert record_tap(ALICE_UID)["status"] == "unknown"


def test_a_leaver_disappears_from_the_reader_badges(fresh_db):
    deactivate_person(_person("Alice Chen")["person_id"])
    names = {b["name"] for b in current_state()["badges"]}
    assert "Alice Chen" not in names
    assert "Bob Osei" in names


def test_reactivating_restores_the_person(fresh_db):
    alice = _person("Alice Chen")
    deactivate_person(alice["person_id"])
    reactivate_person(alice["person_id"])
    assert _person("Alice Chen")["active"] is True


# --- cards ----------------------------------------------------------------

def test_deactivating_one_card_leaves_the_person_alone(fresh_db):
    set_card_active(ALICE_UID, False)
    assert record_tap(ALICE_UID)["status"] == "unknown"
    assert _person("Alice Chen")["active"] is True


def test_reissuing_a_card_keeps_one_unified_history(fresh_db):
    """The whole reason people and cards are separate tables."""
    record_tap(ALICE_UID)          # in on the old card
    record_tap(ALICE_UID)          # out on the old card
    alice = _person("Alice Chen")

    set_card_active(ALICE_UID, False)                  # old card lost
    assert add_card(alice["person_id"], "999888777") is True
    record_tap("999888777")                            # in on the new card

    # Same person, one continuous history — not a second "person".
    assert _event_count(alice["person_id"]) == 3
    assert [p["name"] for p in current_state()["present"]] == ["Alice Chen"]


def test_cannot_issue_a_uid_that_is_already_in_use(fresh_db):
    alice = _person("Alice Chen")
    assert add_card(alice["person_id"], BOB_UID) is False


# --- permanent deletion ---------------------------------------------------

def test_delete_person_erases_them_and_their_events(fresh_db):
    record_tap(ALICE_UID)
    record_tap(ALICE_UID)
    alice = _person("Alice Chen")

    destroyed = delete_person(alice["person_id"])

    assert destroyed == 2
    assert all(p["name"] != "Alice Chen" for p in list_people())
    assert record_tap(ALICE_UID)["status"] == "unknown"


def test_delete_leaves_everyone_else_untouched(fresh_db):
    record_tap(BOB_UID)
    delete_person(_person("Alice Chen")["person_id"])
    assert current_state()["count"] == 1
    assert _person("Bob Osei")["event_count"] == 1
