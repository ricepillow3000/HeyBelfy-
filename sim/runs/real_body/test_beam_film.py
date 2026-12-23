import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import beam_film
from real_body import DT, GENTLE


def test_letting_go_for_under_a_second_is_the_same_touch_and_one_hard_step_makes_it_hard():
    gap = round(1 / DT)
    hits = [0.0, 0.01, 0.0, GENTLE + 0.01, *[0.0] * (gap - 1), 0.002, *[0.0] * gap, 0.03, 0.0]
    assert beam_film.touches(hits) == [(1, 3 + gap, pytest.approx(GENTLE + 0.01)), (4 + 2 * gap, 4 + 2 * gap, 0.03)]


def test_the_pick_is_the_most_floor_with_no_hard_hit_and_a_true_file():
    rows = [{"seed": 1, "hard_hits": 0, "floor_seen_m2": 5.0, "lies": 0}, {"seed": 2, "hard_hits": 1, "floor_seen_m2": 9.0, "lies": 0},
            {"seed": 3, "hard_hits": 0, "floor_seen_m2": 8.0, "lies": 1}, {"seed": 4, "hard_hits": 0, "floor_seen_m2": 7.0, "lies": 0},
            {"seed": 5, "hard_hits": 0, "floor_seen_m2": 7.0, "lies": 0}]
    assert beam_film.pick(rows) == 4 and beam_film.pick(rows[1:3]) is None
