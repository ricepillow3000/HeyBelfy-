import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body")]

import balance
import body
import flap_ideas
import flight
from flap_ideas import ARM_AT, TODAY, push, row, top_speed


def test_a_stiff_flap_pushes_like_the_other_simulators():
    for speed in (0, 0.04, 0.08):
        assert push(TODAY, speed) == pytest.approx(flight.push(speed)[0], abs=0.0002)


def test_a_slow_pane_never_opens_and_acts_like_a_stiff_flap():
    glued = TODAY._replace(panes=1, opens=0)
    assert push(glued, 0.03) == pytest.approx(push(TODAY, 0.03), rel=0.02)


def test_folding_panes_push_harder_forward_and_cannot_back_her_up():
    folding = TODAY._replace(panes=3)
    assert push(folding, 0) > 1.2 * push(TODAY, 0)
    assert push(TODAY, 0, way=-1) == pytest.approx(-push(TODAY, 0), rel=0.02)
    assert push(folding, 0, way=-1) > 0.5 * push(TODAY, 0, way=-1)


def test_the_flap_to_build_first_is_faster_backs_up_and_stays_out_of_her_sensors_view(monkeypatch):
    first, values = flap_ideas.BUILD_FIRST, body.load()
    monkeypatch.setitem(balance.LAYOUT, "flap", {**balance.LAYOUT["flap"], "long_m": first.long})
    assert balance.flap_gap(values, values["sensor2_left_deg"]) > values["sensor_fov_deg"] / 2 + 5
    assert top_speed(first) > 1.25 * top_speed(TODAY)
    assert push(first, 0, way=-1) < push(TODAY, 0, way=-1)


def test_even_strokes_do_not_push_a_stiff_flap():
    assert push(TODAY._replace(fast=0.5), 0) == pytest.approx(0, abs=0.00002)


def test_top_speed_is_where_push_meets_drag():
    speed = top_speed(TODAY)
    assert push(TODAY, speed) == pytest.approx(flight.BELFY["drag"][0] * speed, rel=0.03)


def test_a_hanging_stick_settles_where_the_push_runs_out():
    times, _, speeds = row(TODAY, np.zeros(1), at=ARM_AT, mass=0.06, seconds=80)
    ends = np.interp(0, [push(TODAY, v, at=ARM_AT) for v in (0.1, 0)], [0.1, 0])
    settled = speeds[times > 70].mean()
    assert abs(push(TODAY, settled, at=ARM_AT)) < 0.03 * push(TODAY, 0, at=ARM_AT)
    assert settled == pytest.approx(ends, rel=0.15)
