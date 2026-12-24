import math
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "real_body"), str(HERE.parents[2] / "python")]

import flight
from real_body import BODY, RealBodyEnv


def test_a_ball_drags_half_its_own_air_along():
    assert flight.dragged_air(1, 0.9999)[:2] == pytest.approx((0.5, 0.5), abs=0.001)


def test_her_edge_drags_about_as_much_air_as_georgia_tech_measured_on_the_same_size_blimp():
    assert flight.dragged_air(flight.RADIUS, flight.HALF_THICK)[0] == pytest.approx(0.0466 / 0.1249, abs=0.03)


def test_georgia_techs_blimp_swings_every_1_4_seconds_and_dies_down_as_slowly_as_theirs():
    out = flight.fly(np.zeros((1, 2)), 20, flight.GEORGIA_TECH, lean=0.2)
    lean = out["nose_up"][0]
    tops = [i for i in range(1, len(lean) - 1) if lean[i - 1] < lean[i] >= lean[i + 1]]
    assert np.diff(out["t"][tops]).mean() == pytest.approx(1.39, rel=0.03)
    assert -np.polyfit(out["t"][tops], np.log(lean[tops]), 1)[0] == pytest.approx(0.0842, rel=0.25)


def test_one_gram_too_heavy_sinks_as_fast_as_georgia_techs_face_down_drop():
    out = flight.fly(np.zeros((1, 2)), 25, flight.GEORGIA_TECH, heavy_g=1)
    assert np.diff(out["z"][0])[-1] / flight.DT == pytest.approx(-0.00981 / 0.048, rel=0.02)


def test_with_no_push_and_still_air_she_stays_put():
    out = flight.fly(np.zeros((1, 2)), 30)
    assert abs(out["x"][0, -1]) + abs(out["y"][0, -1]) + abs(out["z"][0, -1]) < 1e-6


def test_swapping_left_and_right_flies_the_mirror_path():
    out = flight.fly(np.array([[0.9, 0.3], [0.3, 0.9]]), 20)
    assert out["x"][0] == pytest.approx(out["x"][1], abs=1e-6)
    assert out["y"][0] == pytest.approx(-out["y"][1], abs=1e-6)
    assert out["heading"][0, -1] < -0.1


def test_the_flaps_push_forward_and_push_less_the_faster_she_goes():
    pushes = [flight.push(speed)[0] for speed in (0, 0.05, 0.10)]
    assert pushes[0] > pushes[1] > 0 > pushes[2]


def test_steady_wind_carries_her_along_with_it():
    out = flight.fly(np.zeros((1, 2)), 70, wind=lambda t, p: np.array([[0.05, 0, 0]]))
    assert (out["x"][0, -1] - out["x"][0, -501]) / (500 * flight.DT) == pytest.approx(0.05, rel=0.02)


def test_a_gram_on_her_nose_tips_it_down():
    out = flight.fly(np.zeros((1, 2)), 30, nose_g=1)
    assert math.degrees(out["nose_up"][0, -500:].mean()) == pytest.approx(-math.degrees(math.atan(0.349 / (70 * 0.05))), rel=0.1)


def test_on_the_flat_simulators_assumptions_both_simulators_fly_the_same():
    env, moves = RealBodyEnv(), np.array([[0.6, 0.6], [0.8, 0.2], [-0.6, 0.6]])
    env.reset(seed=10000)
    env.room, env.boxes = np.array([200.0, 200.0]), np.zeros((0, 4))
    flat, out = flight.fly_flat(env, moves, 20, 15), flight.fly(moves, 20, flight.flat_guesses(BODY), 15)
    assert out["x"][:, -1] == pytest.approx(flat[:, 0], abs=0.04)
    assert out["y"][:, -1] == pytest.approx(flat[:, 1], abs=0.04)
    assert out["heading"][:, -1] == pytest.approx(flat[:, 3], abs=0.12)


def test_warmer_air_up_high_catches_her_when_she_is_a_little_heavy():
    out = flight.fly(np.zeros((1, 2)), 60, heavy_g=0.1, warmer_up=1)
    assert out["z"][0, -1] == pytest.approx(-0.1 / (flight.DISPLACED * 1000 / 295), rel=0.1)
