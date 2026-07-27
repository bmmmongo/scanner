"""
Tests for the tap logic — the rules the whole system rests on.

Each test gets a throwaway database via the fresh_db fixture, so they never
touch your real occupancy.db and never depend on each other's order.

    pytest            (from the project root)
"""

import pytest

from occupancy.core import config, db
from occupancy.board.service import current_state, enroll, record_tap

ALICE = "728311094501"
BOB = "551203847812"


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    """Point the app at an empty database in a temp folder, seeded with people."""
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    yield


def test_first_tap_signs_a_person_in(fresh_db):
    result = record_tap(ALICE)
    assert result["status"] == "ok"
    assert result["name"] == "Alice Chen"
    assert result["direction"] == "IN"


def test_second_tap_signs_the_same_person_out(fresh_db):
    record_tap(ALICE)
    assert record_tap(ALICE)["direction"] == "OUT"


def test_taps_keep_toggling(fresh_db):
    directions = [record_tap(ALICE)["direction"] for _ in range(4)]
    assert directions == ["IN", "OUT", "IN", "OUT"]


def test_unknown_card_is_rejected_and_records_nothing(fresh_db):
    result = record_tap("000000000000")
    assert result["status"] == "unknown"
    assert current_state()["count"] == 0


def test_occupancy_is_derived_from_the_latest_event(fresh_db):
    record_tap(ALICE)
    record_tap(BOB)
    record_tap(ALICE)  # Alice leaves again

    state = current_state()
    assert state["count"] == 1
    assert [p["name"] for p in state["present"]] == ["Bob Osei"]


def test_history_is_append_only(fresh_db):
    """Four taps must leave four rows — nothing is overwritten."""
    for _ in range(2):
        record_tap(ALICE)
        record_tap(BOB)

    conn = db.connect()
    total = conn.execute("SELECT COUNT(*) c FROM events").fetchone()["c"]
    conn.close()
    assert total == 4


def test_uid_type_does_not_matter(fresh_db):
    """The reader hands back an int; the web hands back a str. Both must work."""
    record_tap(int(ALICE))
    assert record_tap(str(ALICE))["direction"] == "OUT"


def test_enroll_adds_a_working_card(fresh_db):
    assert enroll("Frankie Lee", "111222333444") is True
    assert record_tap("111222333444")["name"] == "Frankie Lee"


def test_enroll_rejects_a_duplicate_uid(fresh_db):
    assert enroll("Impostor", ALICE) is False


def test_badges_reflect_who_is_present(fresh_db):
    record_tap(ALICE)
    badges = {b["name"]: b["present"] for b in current_state()["badges"]}
    assert badges["Alice Chen"] is True
    assert badges["Bob Osei"] is False
