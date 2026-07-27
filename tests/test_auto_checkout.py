"""
Tests for the nightly auto-checkout (the 9pm sweep).

Pure domain logic, no hardware and no clock involved — we call
auto_checkout_present_people() directly rather than waiting for 21:00, so the
behaviour is fully testable.
"""

import pytest

from occupancy.core import config, db
from occupancy.board.service import (
    auto_checkout_present_people,
    current_state,
    record_tap,
)

ALICE = "728311094501"
BOB = "551203847812"
CAROL = "998412300765"


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    yield


def test_checkout_empties_the_building(fresh_db):
    record_tap(ALICE)
    record_tap(BOB)
    assert current_state()["count"] == 2

    result = auto_checkout_present_people()

    assert result["checked_out"] == 2
    assert current_state()["count"] == 0


def test_checkout_only_touches_people_who_are_in(fresh_db):
    record_tap(ALICE)          # in
    record_tap(BOB)            # in
    record_tap(BOB)            # ...and out again
    record_tap(CAROL)          # in

    result = auto_checkout_present_people()

    # Alice and Carol were in; Bob had already left.
    assert result["checked_out"] == 2
    assert sorted(result["names"]) == ["Alice Chen", "Carol Diaz"]


def test_auto_checkout_is_tagged_AUTO_not_CARD(fresh_db):
    record_tap(ALICE)                      # a CARD tap
    auto_checkout_present_people()         # an AUTO checkout

    conn = db.connect()
    rows = conn.execute(
        "SELECT direction, source FROM events WHERE person_id = 1 ORDER BY id"
    ).fetchall()
    conn.close()

    assert (rows[0]["direction"], rows[0]["source"]) == ("IN", "CARD")
    assert (rows[1]["direction"], rows[1]["source"]) == ("OUT", "AUTO")


def test_checkout_on_an_empty_building_is_a_no_op(fresh_db):
    result = auto_checkout_present_people()
    assert result["checked_out"] == 0
    assert result["names"] == []


def test_person_can_tap_back_in_after_auto_checkout(fresh_db):
    record_tap(ALICE)
    auto_checkout_present_people()
    # Next morning: their card still works and toggles from the AUTO 'OUT'.
    assert record_tap(ALICE)["direction"] == "IN"
    assert current_state()["count"] == 1


def test_auto_checkout_shows_in_the_feed_with_its_source(fresh_db):
    record_tap(ALICE)
    auto_checkout_present_people()
    top = current_state()["feed"][0]
    assert top["direction"] == "OUT"
    assert top["source"] == "AUTO"
