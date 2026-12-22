import numpy as np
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


def test_face_cutoff_is_the_biggest_step_of_0_05_that_keeps_every_score():
    assert accuracy.pick_face_cutoff([0.93, 0.857, 0.9]) == pytest.approx(0.85)
    assert accuracy.pick_face_cutoff([0.9, 0.95]) == pytest.approx(0.9)
    assert accuracy.pick_face_cutoff([0.99, 0.99, 0.86]) == pytest.approx(0.85)


def test_face_cutoff_needs_scores():
    with pytest.raises(ValueError):
        accuracy.pick_face_cutoff([])


def test_best_score_is_the_highest_score_not_the_biggest_box():
    rows = np.zeros((2, 15))
    rows[0, 2:4], rows[0, 14] = 100, 0.3
    rows[1, 2:4], rows[1, 14] = 10, 0.86
    assert accuracy.best_score(rows) == pytest.approx(0.86)


def test_feel_limit_is_the_one_that_gets_the_most_calibration_photos_right():
    turns = [0.1, 0.2, 0.3, 1.0, 1.2, 1.5]
    rights = [True, True, True, False, False, False]
    truths = ["happy", "happy", "happy", "neutral", "neutral", "neutral"]
    assert accuracy.pick_feel_limit(turns, rights, truths) == pytest.approx(0.4)


def test_feel_limit_counts_a_true_neutral_photo_as_right_beyond_the_limit():
    turns = [0.2, 1.5, 1.6]
    rights = [True, True, False]
    truths = ["happy", "neutral", "neutral"]
    assert accuracy.pick_feel_limit(turns, rights, truths) == pytest.approx(0.3)


def test_feel_limit_tie_goes_to_the_smaller_limit():
    assert accuracy.pick_feel_limit([0.5], [True], ["happy"]) == pytest.approx(0.6)
    assert accuracy.pick_feel_limit([0.5], [False], ["neutral"]) == pytest.approx(0.1)
