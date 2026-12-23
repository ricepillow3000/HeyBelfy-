import json
import math

import numpy as np
import pytest

import belfy_env as E
import homes
import people

H = pytest.importorskip("home_day", reason="CI has no numba or training library")


class HandPilot:
    """NOT REAL: a hand-written pilot, so the day's rules can be checked without her trained brain file."""

    def predict(self, obs, deterministic=True):
        ahead, left = obs[-31:][4:6]
        if not ahead and not left:
            left, ahead = obs[-31:][25:27]
        turn = math.atan2(left, ahead)
        return (E.FORWARD if abs(turn) < 0.2 else E.LEFT if turn > 0 else E.RIGHT), None


@pytest.fixture(scope="module")
def table(tmp_path_factory):
    return H.visit_table(tmp_path_factory.mktemp("brain") / "table.json")


@pytest.fixture(scope="module")
def home():
    home = homes.make_home(10_000, 0)
    x, y = np.array(home["size"]) / 2
    home["nest"] = [0.5, 0.5]
    person = {"pose": "stand", "at": [x, y], "turn": -math.pi / 2, "lift": 0.0, "rect": people._box("stand", [x, y], -math.pi / 2), "room": 0}
    return {**home, "people": [person]}


def fly(home, table, word, **kw):
    said = {"feeling": word, "doing": "facing", "score": 1.0}
    return H.Day(HandPilot(), home, lambda day, who: said, table, ["sad"], **kw).run()


def whats(day):
    return [e["what"] for e in day["events"]]


def test_sad_ends_in_a_soft_touch(home, table):
    day = fly(home, table, "sad", battery=0.25)
    touch = next(e for e in day["events"] if e["what"] == "nudge")
    assert 0 < touch["data"]["speed"] <= E.GENTLE_SPEED
    assert H.lies(day) == []


def test_not_sure_does_not_touch(home, table):
    day = fly(home, table, "no_face", battery=0.25)
    assert "look" in whats(day) and "nudge" not in whats(day)
    assert next(e for e in day["events"] if e["what"] == "decide")["data"]["label"] == "not_sure"


def test_a_low_battery_ends_at_the_dock_and_charges_full(home, table):
    day = fly(home, table, "neutral", battery=0.21)
    at = next(e for e in day["events"] if e["what"] == "dock")["step"]
    assert math.dist(day["path"][at][:2], home["nest"]) < E.GOAL_RADIUS
    assert day["battery"][at] < H.LOW and max(day["battery"][at:]) == 1.0
    assert H.lies(day) == []


def test_a_fish_makes_her_chirp(home, table):
    day = fly(home, table, "neutral", battery=0.21, fish=50)
    assert [(e["step"], e["what"]) for e in day["events"] if e["what"] in ("fish", "chirp")] == [(50, "fish"), (50, "chirp")]


def test_a_wrong_read_is_acted_on_and_said_out_loud(home, table):
    day = fly(home, table, "neutral", battery=0.21)
    assert "wrong" in next(e for e in day["events"] if e["what"] == "decide")["why"]


def test_lies_catches_an_event_that_does_not_match_the_path(home, table):
    day = json.loads(json.dumps(fly(home, table, "sad", battery=0.21)))
    for e in day["events"]:
        if e["what"] in ("nudge", "dock"):
            e["step"] = 0
    day["path"][0][:2] = [-9, -9]
    assert {line.split()[0] for line in H.lies(day)} >= {"dock"}


def test_every_list_has_one_row_per_step(home, table):
    day = fly(home, table, "sad", battery=0.21)
    assert len(day["path"]) == len(day["battery"]) == len(day["people"][0]["path"])


def test_the_pretend_reader_errs_at_the_measured_rates():
    eyes = H.PretendEyes(0)
    said = [eyes.word("sad") for _ in range(4000)]
    assert abs(said.count("sad") / 4000 - 44 / 127) < 0.03
