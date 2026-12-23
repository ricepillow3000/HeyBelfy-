import json
import math

import numpy as np
import pytest

import belfy_env as E
import export_replay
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


def person_at(x, y):
    return {"pose": "stand", "at": [x, y], "turn": -math.pi / 2, "lift": 0.0, "rect": people._box("stand", [x, y], -math.pi / 2), "room": 0}


@pytest.fixture(scope="module")
def home():
    home = homes.make_home(10_000, 0)
    x, y = np.array(home["size"]) / 2
    home["nest"] = [0.5, 0.5]
    return {**home, "people": [person_at(x, y)]}


def house_of(home):
    plain = homes.make_home(10_000, 0)
    trip = export_replay.replay({"seed": 10_000, "level": 0, "size": plain["size"], "landed": False, "steps": [[*home["nest"], 0.0, False]]})
    return {**trip, "nest": home["nest"]}


def a_day(home, table, word, pilot=None, **kw):
    said = {"feeling": word, "doing": "facing", "score": 1.0}
    return H.Day(pilot or HandPilot(), home, lambda day, who: said, table, ["sad"] * len(home["people"]), house=house_of(home), **kw)


def fly(home, table, word, **kw):
    return a_day(home, table, word, **kw).run()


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


def first(day, what):
    return next(e for e in day["events"] if e["what"] == what)


def spot(day, what):
    e = first(day, what)
    return day["people"][e["data"]["person"]]["path"][e["step"]], day["path"][e["step"]]


def a_wall_between(day):
    (x, y, *_), (px, py, *_) = spot(day, "look")
    mx, my = (x + px) / 2, (y + py) / 2
    day["house"]["boxes"].append([mx - 0.02, my - 0.02, mx + 0.02, my + 0.02])


def turned_away(day):
    spot(day, "look")[0][2] += math.pi


def every(day, what, **data):
    for e in day["events"]:
        if e["what"] == what:
            e["data"].update(data)


def on_top_of_each_other(day):
    for a, b in zip(*(p["path"] for p in day["people"])):
        b[:] = a


def swapped(day):
    first(day, "nudge")["data"].update(person=1)


BREAKS = {
    "the nudge is 20 steps early": ("not touching", lambda d: first(d, "nudge").update(step=first(d, "nudge")["step"] - 20)),
    "the nudge is given to the other person": ("not touching", swapped),
    "the look is 20 steps early": ("look", lambda d: first(d, "look").update(step=first(d, "look")["step"] - 20)),
    "the look says 0.3 m less": ("m away", lambda d: first(d, "look")["data"].update(distance_m=first(d, "look")["data"]["distance_m"] - 0.3)),
    "the dock is 100 steps early": ("dock: she is", lambda d: first(d, "dock").update(step=first(d, "dock")["step"] - 100)),
    "charging away from her dock": ("charging: she is", lambda d: first(d, "charging").update(step=first(d, "nudge")["step"])),
    "a fish without its chirp": ("no chirp", lambda d: d["events"].remove(first(d, "chirp"))),
    "the person faces away": ("face away", turned_away),
    "a wall between them": ("a wall", a_wall_between),
    "a wrong read marked right": ("right is marked wrong", lambda d: every(d, "look", read="happy")),
    "a 1 m/s nudge called soft": ("she came at", lambda d: every(d, "nudge", speed=1.0)),
    "a soft nudge called hard": ("soft is marked wrong", lambda d: every(d, "nudge", soft=False)),
    "a nudge after give space": ("not picked come over", lambda d: every(d, "decide", choice="give_space")),
    "a 3 m jump": ("she jumps 3", lambda d: d["path"][20].__setitem__(0, d["path"][20][0] + 3)),
    "the battery fills away from her dock": ("her battery goes", lambda d: d["battery"].__setitem__(100, 1.0)),
    "the battery is under 0": ("her battery goes", lambda d: d["battery"].__setitem__(100, -0.1)),
    "the events run backwards": ("after a later event", lambda d: d["events"].reverse()),
    "two people stand inside each other": ("inside each other", on_top_of_each_other),
    "a touch is missing": ("her touches", lambda d: d["touches"].clear()),
    "a touch says it was shorter": ("her touches", lambda d: d["touches"][-1].update(seconds=0.1)),
    "she is in another room": ("room: she is not", lambda d: d["events"].insert(0, {"step": 0, "what": "room", "why": "", "data": {"room": 3, "name": "room 3"}})),
}


@pytest.fixture(scope="module")
def whole_day(home, table):
    x, y = home["people"][0]["at"]
    return json.dumps(fly({**home, "people": [person_at(x, y), person_at(4.5, 3.2)]}, table, "sad", battery=0.23, fish=50))


def test_an_untouched_day_has_no_lies(whole_day):
    day = json.loads(whole_day)
    assert {"look", "decide", "nudge", "fish", "chirp", "dock", "charging"} <= set(whats(day))
    assert H.lies(day) == []


@pytest.mark.parametrize("name", BREAKS)
def test_lies_catches(whole_day, name):
    day, (says, spoil) = json.loads(whole_day), BREAKS[name]
    spoil(day)
    assert any(says in line for line in H.lies(day))


def test_she_backs_off_after_a_touch(home, table):
    day = fly(home, table, "sad", battery=0.25)
    at = first(day, "nudge")["step"]
    gaps = [people._to_point(people._box("stand", w[:2], w[2]), p) - E.RADIUS for p, w in zip(day["path"], day["people"][0]["path"])]
    assert max(gaps[at:at + 50]) > 0.2
    assert max(t["seconds"] for t in day["touches"]) < 5


def test_she_backs_off_when_she_rests_against_someone(home, table):
    day = a_day(home, table, "sad")
    x, y = home["people"][0]["at"]
    day.env.pos, day.env.heading = np.array([x - 0.162 - E.RADIUS, y]), 0.0
    day.hold(100)
    assert 0 < max(t["seconds"] for t in day.touches()) < 5


def test_already_touching_counts_as_arrived(home, table):
    day = a_day(home, table, "sad")
    x, y = home["people"][0]["at"]
    day.env.pos, day.env.heading, day.env.in_contact = np.array([x - 0.16 - E.RADIUS, y]), 0.0, {4 + day.still}
    day.meet(0)
    nudge = first(day.file(), "nudge")
    assert nudge["step"] == first(day.file(), "decide")["step"] and nudge["data"]["soft"]


def test_two_people_at_home_never_stand_inside_each_other(table):
    home, trip = H.practice_home(10_000)
    day = H.Day(HandPilot(), home, None, table, ["sad", "sad"], house=trip)
    for _ in range(2500):
        day.crowd.step(np.array([-50.0, -50.0]))
        a, b = day.crowd.rects
        assert min(a[2], b[2]) <= max(a[0], b[0]) or min(a[3], b[3]) <= max(a[1], b[1])


def test_flying_into_another_room_is_an_event(table):
    home, trip = H.practice_home(10_000)
    day = H.Day(HandPilot(), home, None, table, ["sad", "sad"], house=trip)
    x0, y0, x1, y1 = home["rooms"][-1]
    day.env.pos = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    day.hold(2)
    assert [(e["what"], e["data"]["room"]) for e in day.events] == [("room", len(home["rooms"]) - 1)]


def test_the_film_can_read_the_day_file(home, table):
    day = json.loads(json.dumps(fly(home, table, "sad", battery=0.21)))
    steps = len(day["path"])
    assert len(day["power"]) == len(day["walks"]) == steps
    assert day["walks"] == [[p["path"][k][:3] for p in day["people"]] for k in range(steps)]
    assert {tuple(p) for p in day["power"]} <= {(0, 0), (0.6, 0.6), (-0.6, -0.6), (-0.6, 0.6), (0.6, -0.6)} and [0.6, 0.6] in day["power"]
    assert {"seed", "level", "landed", "room", "nest", "radius", "brain", "senses", "rooms", "doors", "shell", "furniture", "decor"} <= set(day)
    assert day["landed"] and day["radius"] == E.RADIUS
    assert day["boxes"] == day["house"]["boxes"] + [p["rect"] for p in day["people"]]
    assert all({"pose", "at", "turn", "lift"} <= set(p) for p in day["people"])
    assert "height" in day["left_out"] and "expression" in day["left_out"]


def test_real_eyes_says_which_file_is_missing(monkeypatch, capsys, tmp_path):
    gone = tmp_path / "her_eyes.py"
    monkeypatch.setattr("sys.argv", ["home_day.py", "--model", "none.zip", "--out", str(tmp_path / "day.json"), "--real-eyes", "--her-eyes", str(gone)])
    with pytest.raises(SystemExit):
        H.main()
    assert f"{gone} is not here" in capsys.readouterr().err


def test_every_list_has_one_row_per_step(home, table):
    day = fly(home, table, "sad", battery=0.21)
    assert len(day["path"]) == len(day["battery"]) == len(day["people"][0]["path"])


def test_the_pretend_reader_errs_at_the_measured_rates():
    eyes = H.PretendEyes(0)
    said = [eyes.word("sad") for _ in range(4000)]
    assert abs(said.count("sad") / 4000 - 44 / 127) < 0.03


def test_a_day_for_the_film_needs_all_six_moments_and_more_kinds_win(whole_day):
    day = json.loads(whole_day)
    assert H.film_rank(day) is None
    day["events"].insert(0, {"step": 0, "what": "room", "why": "", "data": {"room": 0, "name": "room 0"}})
    rank = H.film_rank(day)
    day["events"].append({"step": len(day["path"]) - 1, "what": "wave", "why": "", "data": {}})
    assert H.film_rank(day) > rank
    every(day, "look", read="happy", right=False)
    assert H.film_rank(day) is None
