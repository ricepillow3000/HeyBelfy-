import math
import pathlib
import re
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body")]

import balance
import body
import flap_ideas
import flight
from flap_ideas import (
    ARM_AT,
    BUILD_FIRST,
    IDEAS,
    TODAY,
    motor_share,
    push,
    row,
    stick,
    top_speed,
)


def test_her_flaps_here_use_the_chips_own_numbers():
    chip = (HERE.parents[2] / "hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino").read_text(encoding="utf-8")
    said = {name: float(re.search(rf"{name} = ([\d.]+)", chip)[1]) for name in ("FLAP_HZ", "POWER_SHARE", "REAR_LAG", "SERVO_SWING_US")}
    assert (TODAY.hz, TODAY.fast, flight.REAR_LAG, TODAY.swing) == pytest.approx((said["FLAP_HZ"], said["POWER_SHARE"], said["REAR_LAG"], said["SERVO_SWING_US"] / 10))


def test_the_push_standing_still_matches_a_sum_done_by_hand():
    size = balance.LAYOUT["flap"]
    near, far = size["starts_m"], size["starts_m"] + size["long_m"]
    fast, slow = (2 * math.radians(40) * 1.2 / share for share in (0.35, 0.65))
    one_flap = 0.5 * 1.2 * 1.2 * size["tall_m"] * (far**3 - near**3) / 3 * (0.35 * fast**2 - 0.65 * slow**2)
    straight = math.sin(math.radians(50)) * math.sin(math.radians(40)) / math.radians(40)
    assert push(TODAY, 0) == pytest.approx(4 * one_flap * straight, rel=0.01)


def test_the_rear_flaps_push_a_quarter_stroke_after_the_front_ones_like_in_the_other_simulator():
    times, pushes, _ = row(TODAY, np.zeros(1))
    other = np.array([flight.flaps(np.zeros((1, 3)), np.zeros((1, 3)), np.ones((1, 4)), t, flight.BELFY)[0][0, 0] for t in times[:800]])
    assert np.abs(pushes[:800, 0] - other).max() < 0.1 * np.abs(other).max()


def test_the_motors_have_speed_to_spare():
    assert motor_share(TODAY) == pytest.approx(0.44, abs=0.005)
    assert motor_share(TODAY._replace(fast=0.25)) == pytest.approx(0.62, abs=0.005)
    assert max(map(motor_share, IDEAS.values())) < 0.8


def test_say_back_and_she_goes_back():
    for flap in IDEAS.values():
        assert push(flap, 0, way=-1) == pytest.approx(-push(flap, 0), rel=0.02)
    assert flight.fly(np.array([[-1, -1]]), 10)["x"][0, -1] < -0.05


def test_the_flap_to_build_first_is_faster_and_stays_out_of_her_sensors_view(monkeypatch):
    values = body.load()
    monkeypatch.setitem(balance.LAYOUT, "flap", {**balance.LAYOUT["flap"], "long_m": BUILD_FIRST.long})
    assert balance.flap_gap(values, values["sensor2_left_deg"]) > values["sensor_fov_deg"] / 2 + 5
    assert top_speed(BUILD_FIRST) > 1.25 * top_speed(TODAY)


def test_even_strokes_do_not_push_a_stiff_flap():
    assert push(TODAY._replace(fast=0.5), 0) == pytest.approx(0, abs=0.00002)


def test_top_speed_is_where_push_meets_drag():
    speed = top_speed(TODAY)
    assert push(TODAY, speed) == pytest.approx(flight.BELFY["drag"][0] * speed, rel=0.03)


def test_a_hanging_stick_settles_where_the_push_runs_out_and_half_a_turn_fits_in_the_clip():
    settled, half_turn = stick(TODAY)
    weak = TODAY._replace(swing=0.6 * TODAY.swing)
    assert abs(push(weak, settled, at=ARM_AT)) < 0.03 * push(weak, 0, at=ARM_AT)
    assert 38 < half_turn < 46 < flap_ideas.CLIP
