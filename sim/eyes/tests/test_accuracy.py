import pytest

pytest.importorskip("cv2")

import accuracy


def test_poly_haven_photos_are_pinned_not_picked_from_a_live_list():
    ids = accuracy.POLYHAVEN_IDS
    assert isinstance(ids, tuple)
    assert len(set(ids)) == 25


def test_turn_limit_lands_between_the_facing_and_away_turns():
    limit = accuracy.pick_turn_limit([0.0, 0.1, 0.2], [0.6, 0.9])
    assert 0.2 < limit < 0.6


def test_turn_limit_ignores_photos_with_no_face():
    limit = accuracy.pick_turn_limit([0.0, 0.1, 0.2, None], [0.6, 0.9, None])
    assert 0.2 < limit < 0.6
