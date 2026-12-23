import json
import math
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]

import balance
import body

RADIUS = 0.3487


def test_five_cm_under_the_seam_the_skin_leans_16_and_a_half_degrees():
    out, lean = balance.skin(RADIUS, 0.05)
    assert out == pytest.approx(0.3414, abs=0.0005)
    assert lean == pytest.approx(16.5, abs=0.1)


def test_her_balloon_is_42_cm_thick():
    assert 2 * balance.half_thick(RADIUS) == pytest.approx(0.418, abs=0.001)


def test_even_weight_hangs_level_and_extra_weight_dips_its_own_side():
    ring = [(5, 0.34, 0, 0.05), (5, -0.34, 0, 0.05), (5, 0, 0.34, 0.05), (5, 0, -0.34, 0.05)]
    assert balance.tilt(ring) == pytest.approx((0, 0))
    nose, side = balance.tilt([*ring, (1, 0.34, 0, 0.05)])
    assert nose == pytest.approx(math.degrees(math.atan(0.34 / (21 * 0.05)))) and side == pytest.approx(0)
    nose, side = balance.tilt([*ring, (1, 0, 0.34, 0.05)])
    assert nose == pytest.approx(0) and side > 0


def test_weight_above_the_middle_flips_her():
    with pytest.raises(ValueError, match="flip"):
        balance.tilt([(5, 0.34, 0, -0.05), (5, -0.34, 0, -0.05)])


def test_clay_under_her_belly_makes_the_same_dip_smaller():
    parts = [(20, -0.34, 0, 0.05), (21, 0.34, 0, 0.05)]
    assert balance.tilt([*parts, (16, 0, 0, 0.209)])[0] < balance.tilt(parts)[0] / 2


def test_clay_at_the_clay_spot_hangs_her_level():
    parts = [(20, -0.34, 0.05, 0.05), (25, 0.34, 0, 0.07)]
    forward, left = balance.clay_spot(parts, 16)
    assert forward < 0 and left < 0
    assert balance.tilt([*parts, (16, forward / 100, left / 100, 0.209)]) == pytest.approx((0, 0), abs=0.001)


def test_the_report_puts_the_clay_on_her_high_side():
    said = balance.report()
    dips = re.findall(r"no clay: nose \S+ deg (down|up), (left|right) side", said)
    clay = re.findall(r"cm (back|forward) and \S+ cm (left|right) of her belly", said)
    high = {"down": "back", "up": "forward", "left": "right", "right": "left"}
    assert clay and all(spot == (high[nose], high[side]) for (nose, side), spot in zip(dips, clay))


def test_every_weighed_part_in_body_json_has_a_place_on_her():
    values = body.load()
    for end, grams in zip((0, 1), body.parts_g(values)):
        assert sum(part[0] for part in balance.places(values, end)) == pytest.approx(grams)


def test_the_places_match_mjs_drawing():
    where = {p["name"]: p["around_deg"] for p in json.loads((HERE / "layout.json").read_text(encoding="utf-8"))["parts"]}
    assert where["pico"] == 0 and abs(where["battery"]) == 180
    assert where["sensor2"] > 0 > where["switch"]
    assert where["motor_front_left"] == -where["motor_front_right"] and where["motor_back_left"] == -where["motor_back_right"]


def test_her_flap_stays_out_of_sensor_2_where_mj_drew_it_but_not_at_45_degrees():
    values, drawn = body.load(), next(p["around_deg"] for p in balance.LAYOUT["parts"] if p["name"] == "sensor2")
    assert values["sensor2_left_deg"] == drawn == 28, "the sim's sensor 2 and MJ's drawing should point the same way"
    assert balance.flap_gap(values, drawn) > values["sensor_fov_deg"] / 2
    assert balance.flap_gap(values, 45) < values["sensor_fov_deg"] / 2


def test_the_widest_safe_spot_for_sensor_2_is_a_little_past_the_drawing():
    assert 28 < balance.widest_sensor_spot(body.load()) < 36


def test_the_laptop_page_says_where_sensor_2_really_points():
    points = f"one points {body.load()['sensor2_left_deg']} degrees to her left"
    assert points in (HERE / "LAPTOP.md").read_text(encoding="utf-8"), f"LAPTOP.md should say {points!r}, like body.json"
