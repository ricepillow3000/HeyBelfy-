import json
import math

import numpy as np
import pytest

import belfy_env as E
import homes
import people
import export_replay
from export_replay import replay
from fly_log import fly


class Forward:
    observation_space = E.BlankRoomEnv.observation_space

    def predict(self, obs, deterministic=True):
        return np.int64(E.FORWARD), None


HOME = homes.make_home(2001, 9)
LOG = fly(Forward(), HOME)
TRIP = replay(LOG)


def test_walls_and_furniture_stay_apart():
    assert TRIP["walls"] == HOME["walls"] and len(TRIP["walls"]) > 0
    assert [p["type"] for p in TRIP["furniture"]] == [p["type"] for p in HOME["furniture"]]
    assert all(set(p) >= {"type", "rect", "wall", "height"} for p in TRIP["furniture"])
    assert TRIP["decor"] == HOME["decor"]


def test_her_boxes_are_the_ones_she_flew_in():
    assert np.allclose(TRIP["boxes"], homes.boxes(HOME))
    assert TRIP["boxes"][:len(HOME["walls"])] == HOME["walls"]


def test_her_path_and_nest_are_the_logged_ones():
    assert TRIP["path"] == [s[:3] for s in LOG["steps"]]
    assert TRIP["nest"] == HOME["nest"] and TRIP["room"] == HOME["size"] and TRIP["landed"] == LOG["landed"]
    json.dumps(TRIP)


def test_a_stale_log_is_refused():
    with pytest.raises(ValueError, match="fly it again"):
        replay({**LOG, "size": [1.0, 1.0]})


def test_painted_walls_leave_rooms_and_doors_open():
    shell = [s[:4] for s in TRIP["shell"]]
    assert len(shell) >= len(TRIP["rooms"]) * 4 - len(TRIP["doors"]) * 2
    assert not any(homes._overlap(s, r) for s in shell for r in TRIP["rooms"] + TRIP["doors"])
    assert not any(homes._overlap(a, b) for i, a in enumerate(shell) for b in shell[i + 1:])


def test_the_godot_house_fixture_is_fresh():
    assert json.loads(export_replay.FIXTURE.read_text()) == export_replay.fixture(), "run `python export_replay.py --fixture` in sim/python"


def test_the_camera_side_walls_are_low():
    for x0, y0, x1, y1, height in TRIP["shell"]:
        south_of_a_room = any(homes._overlap([x0, y0, x1, y1], [r[0] - 0.1, r[1] - 0.1, r[2] + 0.1, r[1]]) for r in TRIP["rooms"])
        assert height == (export_replay.LOW_WALL if south_of_a_room else export_replay.WALL_HEIGHT)



def test_every_step_keeps_its_reward_level():
    assert len(LOG["levels"]) == len(LOG["steps"]) and all(lv in range(-2, 3) for lv in LOG["levels"])
    levels = [-2, -1, 0, 1, 2] * len(LOG["steps"])
    levels = levels[:len(LOG["steps"])]
    assert replay({**LOG, "levels": levels})["levels"] == levels


def test_an_old_log_without_levels_reads_as_all_neutral():
    old = {k: v for k, v in LOG.items() if k != "levels"}
    assert replay(old)["levels"] == [0] * len(LOG["steps"])


def test_the_people_she_flew_with_come_along_as_boxes_and_as_people():
    crowded = people.add(homes.make_home(2001, 10), 4)
    log = {**fly(Forward(), crowded), "people": crowded["people"]}
    trip = replay(log)
    assert trip["people"] == crowded["people"] and len(trip["people"]) == 4
    assert np.allclose(trip["boxes"], homes.boxes(crowded))
    assert trip["boxes"][-4:] == [p["rect"] for p in crowded["people"]]


def test_a_trip_with_no_people_key_keeps_the_old_shape():
    assert "people" not in TRIP
    assert replay({**LOG, "people": []})["people"] == []


def test_the_godot_people_fixture_is_fresh():
    assert json.loads(export_replay.PEOPLE_FIXTURE.read_text()) == export_replay.people_fixture(), "run `python export_replay.py --fixture` in sim/python"


def test_a_walking_trip_brings_every_walkers_spot_at_every_step():
    walking = people.walkers(homes.make_home(2001, 10), 4)
    walks = [[[1.0, 2.0, 0.0]] * 4, [[1.1, 2.0, math.pi / 2]] * 4]
    log = {"seed": 2001, "level": 10, "size": walking["size"], "landed": False, "steps": [[*walking["start"], 0.0, False]] * 2, "people": walking["people"]}
    assert replay({**log, "walks": walks})["walks"] == walks
    assert "walks" not in replay(log) and "walks" not in replay({**log, "walks": []}), "a trip with nobody walking has no walk"
    with pytest.raises(ValueError):
        replay({**log, "walks": walks[:1]})


def test_a_walking_trip_needs_one_spot_for_each_person_at_every_step():
    walking = people.walkers(homes.make_home(2001, 10), 4)
    log = {"seed": 2001, "level": 10, "size": walking["size"], "landed": False, "steps": [[*walking["start"], 0.0, False]] * 2, "people": walking["people"]}
    with pytest.raises(ValueError, match="spots"):
        replay({**log, "walks": [[[1.0, 2.0, 0.0]] * 4, [[1.0, 2.0, 0.0]] * 3]})
    with pytest.raises(ValueError, match="spots"):
        replay({**{k: v for k, v in log.items() if k != "people"}, "walks": [[[1.0, 2.0, 0.0]] * 4] * 2})


def test_only_standing_people_walk_in_a_trip():
    walking = people.walkers(homes.make_home(2001, 10), 4)
    seated = [{**walking["people"][0], "pose": "sit"}, *walking["people"][1:]]
    log = {"seed": 2001, "level": 10, "size": walking["size"], "landed": False, "steps": [[*walking["start"], 0.0, False]] * 2, "people": seated}
    with pytest.raises(ValueError, match="stand"):
        replay({**log, "walks": [[[1.0, 2.0, 0.0]] * 4] * 2})


def test_the_godot_walking_fixture_is_fresh():
    fresh = export_replay.walk_fixture()
    assert json.loads(export_replay.WALK_FIXTURE.read_text()) == fresh, "run `python export_replay.py --fixture` in sim/python"
    assert fresh["walks"][0] != fresh["walks"][-1]
