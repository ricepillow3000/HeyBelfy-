import json
import math
import sys

import numpy as np
import pytest
from test_blender_body import ROOT, glb_json

sys.path.insert(0, str(ROOT / "sim" / "runs" / "real_body"))
import balance
import body

COMMITTED = ROOT / "sim" / "godot" / "models" / "belfy_parts.glb"
LAYOUT = json.loads((ROOT / "sim" / "runs" / "real_body" / "layout.json").read_text(encoding="utf-8"))
SELLERS_MM = {"pico": (51, 21), "sensor1": (25.4, 25.4), "sensor2": (25.4, 25.4), "battery": (36, 17, 7.8), "booster": (17.8, 11.3, 5.6),
              "motor_front_left": (20, 17.3 + 3, 8.3), "flap_back_right": (100, 170)}


@pytest.fixture(scope="module")
def nodes():
    doc = glb_json(COMMITTED)
    found = {}
    for node in doc["nodes"]:
        corners = [doc["accessors"][p["attributes"]["POSITION"]] for p in doc["meshes"][node["mesh"]]["primitives"]]
        low, high = np.min([c["min"] for c in corners], axis=0), np.max([c["max"] for c in corners], axis=0)
        found[node["name"]] = (1000 * (high - low), node.get("translation", [0, 0, 0]))
    return found


def test_every_part_with_one_place_in_the_layout_is_in_the_model(nodes):
    bought = {p["name"] for p in LAYOUT["parts"] if not isinstance(p["around_deg"], str)} - {"turn_sensor"}
    assert bought | {"Body", "wire", "clay"} == set(nodes)


@pytest.mark.parametrize("name", SELLERS_MM)
def test_these_parts_are_the_size_on_their_pages(nodes, name):
    size = sorted(nodes[name][0])
    for side in SELLERS_MM[name]:
        assert min(abs(side - s) for s in size) < 0.12 * side, f"{name} is {size} mm, the page says {SELLERS_MM[name]}"


def test_her_balloon_is_a_blown_up_36_inch_round(nodes):
    assert sorted(nodes["Body"][0]) == pytest.approx([418, 697, 697], abs=2)


def test_parts_sit_where_the_layout_says_and_flaps_turn_on_their_own_motor(nodes):
    around = {p["name"]: p["around_deg"] for p in LAYOUT["parts"]}
    for name in ("sensor2", "battery", "booster", "motor_front_left", "motor_back_right"):
        x, _, back = nodes[name][1]
        assert math.degrees(math.remainder(math.atan2(-back, x) - math.radians(around[name]), math.tau)) == pytest.approx(0, abs=2)
    for corner in ("front_left", "front_right", "back_left", "back_right"):
        assert math.dist(nodes[f"flap_{corner}"][1], nodes[f"motor_{corner}"][1]) < 0.02


def test_balance_py_weighs_each_part_at_its_middle_in_the_model():
    doc = glb_json(COMMITTED)
    drawn = {}
    for node in doc["nodes"]:
        box = doc["accessors"][doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
        middle, (*axis, w) = np.add(box["min"], box["max"]) / 2, node.get("rotation", (0, 0, 0, 1))
        x, up, right = middle + 2 * np.cross(axis, np.cross(axis, middle) + w * middle) + node.get("translation", (0, 0, 0))
        drawn[node["name"]] = np.array([x, -right, -up])
    weighed = {p["name"]: np.array(place[1:]) for p, place in zip(LAYOUT["parts"], balance.places(body.load(), 0)) if p["name"] in drawn}
    off_mm = {name: round(1000 * math.dist(weighed[name], drawn[name]), 1) for name in weighed}
    assert max(off_mm.values()) < 1, f"balance.py weighs these this many mm from where the model draws them: {off_mm}"
    assert set(drawn) - set(weighed) == {"Body", "clay"}
