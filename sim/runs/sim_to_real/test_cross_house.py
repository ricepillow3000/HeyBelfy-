import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import cross_house as X

TOY = X.Plan("toy", {}, [[[0, 0, 2, 2]], [[2.1, 0, 4, 2]], [[4.1, 0, 6, 2]]], [[2, 0.5, 2.1, 1.4], [4, 0.5, 4.1, 1.4]])


def walk(*xs):
    """Her middle going straight along y = 1 from each x to the next, 3 cm a look."""
    legs = [np.arange(a, b, 0.03 if b > a else -0.03) for a, b in zip(xs, xs[1:])]
    x = np.concatenate([*legs, [xs[-1]]])
    return np.stack([x, np.ones(len(x))], 1)


def test_going_there_and_back_counts_rooms_doors_and_coming_home():
    assert X.count(walk(1, 3), TOY, 0.35)[:3] == (2, 1, False)
    assert X.count(walk(1, 5), TOY, 0.35)[:3] == (3, 2, False)
    assert X.count(walk(1, 5, 1), TOY, 0.35)[:3] == (3, 4, True)


def test_dithering_in_a_doorway_is_not_a_door():
    assert X.count(walk(1, 2.3, 1.9, 2.3, 1.9, 2.4, 1), TOY, 0.35)[:3] == (1, 0, False)


def test_a_planted_lie_through_the_wall_is_caught():
    with pytest.raises(ValueError, match="through a wall"):
        X.count(np.array([[1.0, 1.0], [3.0, 1.0], [3.2, 1.0]]), TOY, 0.35)


def test_a_minute_on_one_spot_is_a_stuck_minute():
    look = X.TICK
    still = np.tile([1.0, 1.0], (round(120 / look), 1))
    moving = np.stack([1 + np.linspace(0, 0.8, round(60 / look)), np.ones(round(60 / look))], 1)
    assert X.count(np.vstack([still, moving]), TOY, 0.35)[3] == 2


def test_every_player_starts_the_same_trip_and_a_trip_repeats(tmp_path):
    job = (43_900, 8, ("random", "simple"), ("today",), ("middle", "drawn"), 30, str(tmp_path))
    first = X.one_home(job)
    assert first == X.one_home(job)
    for body in ("middle", "drawn"):
        assert len({t.met for t in first if t.body == body}) == 1
    assert len({t.met for t in first}) == 2


def test_sealed_and_race_homes_are_refused():
    for seed in (2000, 2199, 50_000, 59_999):
        with pytest.raises(SystemExit, match="not yours"):
            X.practice(seed, 7)
