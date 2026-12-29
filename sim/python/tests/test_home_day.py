import copy
import json
import math
import types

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
    w, h = plain["size"]
    return {**trip, "nest": home["nest"], "rooms": [[0.0, 0.0, w / 2, h], [w / 2, 0.0, w, h]]}


def a_day(home, table, word, pilot=None, **kw):
    said = {"feeling": word, "doing": "facing", "score": None, "from": "NOT REAL: a test answer"}
    return H.Day(pilot or HandPilot(), home, lambda day, who: said, table, ["sad"] * len(home["people"]), house=house_of(home), **kw)


def fly(home, table, word, **kw):
    return a_day(home, table, word, **kw).run()


def whats(day):
    return [e["what"] for e in day["events"]]


def test_a_day_starts_with_no_old_spot_in_her_stuck_count(home, table):
    looks = []
    day = a_day(home, table, "sad")
    day.pilot = types.SimpleNamespace(predict=lambda obs, deterministic: (looks.append(obs[16]), (E.IDLE, None))[1])
    for _ in range(15):
        day.tick(day.nest)
    assert np.allclose(looks, np.arange(15) / E.STUCK_LOOKS), looks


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


def someone_in_the_way(day):
    (x, y, *_), (px, py, *_) = spot(day, "look")
    e = first(day, "look")
    day["people"][1 - e["data"]["person"]]["path"][e["step"]][:2] = (x + px) / 2, (y + py) / 2


def a_wall_on(day, at):
    day["house"]["boxes"].append([at[0] - 0.02, at[1] - 0.02, at[0] + 0.02, at[1] + 0.02])
    day["house"]["walls"].append(day["house"]["boxes"][-1])


def out_of_the_room(day):
    for k in range(401):
        day["path"][k][0] *= 1 - min(k, 400 - k) / 200


def walks_one_meter_off(day):
    for row in day["walks"]:
        row[0][0] += 1


def the_same_nudge_twice(day):
    again = copy.deepcopy(first(day, "nudge"))
    day["events"].insert(day["events"].index(first(day, "nudge")) + 1, {**again, "step": again["step"] + 1})


def sold_as_real(day):
    for e in day["events"]:
        if e["what"] == "look":
            e["data"]["eyes"]["from"], e["data"]["picture"] = "sim/eyes on a Blender picture", "look1.png"


def no_dock(day):
    day["events"] = [e for e in day["events"] if e["what"] != "dock"]


def no_rooms(day):
    day["events"] = [e for e in day["events"] if e["what"] != "room"]


def no_drain(day):
    for k in range(100, first(day, "dock")["step"] + 1):
        day["battery"][k] = day["battery"][99]


def cut_short(day):
    day["power"], day["walks"] = day["power"][:50], day["walks"][:50]


def one_meter_off(boxes):
    for box in boxes:
        box[0], box[2] = box[0] + 1, box[2] + 1


def always(day, name, value):
    day[name] = [value] * len(day[name])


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
    "someone stands between them": ("person 1 is in the way", someone_in_the_way),
    "she flies through a wall": ("she is inside a wall", lambda d: a_wall_on(d, d["path"][len(d["path"]) // 2])),
    "she glides out of the room": ("she is inside a wall", out_of_the_room),
    "she flies through a person": ("she is inside a person", lambda d: d["path"].__setitem__(30, [*d["people"][0]["path"][30][:2], 0.0, 0.0])),
    "a person stands in a wall": ("person 0 is inside a wall", lambda d: a_wall_on(d, d["people"][0]["path"][50])),
    "the film's walks are 1 m off": ("the walks", walks_one_meter_off),
    "the rows are cut short": ("rows", cut_short),
    "a choice her table didn't make": ("her table", lambda d: every(d, "decide", choice="wait_and_watch")),
    "a mood name the face didn't give": ("her table", lambda d: every(d, "decide", label="busy")),
    "a wrong count since her last visit": ("her table", lambda d: first(d, "decide")["data"].update(bucket="visited_last_look")),
    "her choice is about someone else": ("decide", lambda d: first(d, "decide")["data"].update(person=1 - first(d, "decide")["data"]["person"])),
    "a look with no choice": ("look", lambda d: d["events"].remove(first(d, "decide"))),
    "the nudge is missing": ("no nudge", lambda d: d["events"].remove(first(d, "nudge"))),
    "the same nudge twice": ("not picked come over", the_same_nudge_twice),
    "pretend eyes sold as real": ("look: real eyes", sold_as_real),
    "a pretend look with a picture": ("look: pretend eyes", lambda d: first(d, "look")["data"].update(picture="look1.png")),
    "another true mood": ("look: the mood", lambda d: first(d, "look")["data"].update(true_mood="happy")),
    "the look sentence says 3 m": ("the sentence", lambda d: first(d, "look").update(why="person 0 is 3.00 m away and faces her")),
    "the choice sentence says it was right": ("the sentence", lambda d: first(d, "decide").update(why="her eyes said happy, and she was right")),
    "the room events are gone": ("rooms", no_rooms),
    "the dock event is gone": ("dock", no_dock),
    "the file says she never landed": ("landed", lambda d: d.update(landed=False)),
    "the charge takes 5 minutes": ("charging: it takes", lambda d: first(d, "charging")["data"].update(minutes=5.0)),
    "the battery stops draining": ("her battery goes", no_drain),
    "her nose jumps": ("her fins", lambda d: d["path"][30].__setitem__(2, d["path"][30][2] + 1)),
    "every flap is forward": ("her fins", lambda d: always(d, "power", [0.6, 0.6])),
    "her speed is made up": ("the file says she moves", lambda d: d["path"][30].__setitem__(3, 5.0)),
    "a standing person marked as walking": ("person 0 is marked", lambda d: d["people"][0]["path"][30].__setitem__(3, "walk")),
    "the fish and the chirp come early": ("we asked for a fish", lambda d: [first(d, what).update(step=40) for what in ("fish", "chirp")]),
    "a chirp with no fish": ("no fish", lambda d: d["events"].remove(first(d, "fish"))),
    "the chirp is one long buzz": ("chirp: these", lambda d: first(d, "chirp")["data"].update(hz=[100], ms=[9000])),
    "a touch hides how fast it got": ("her touches", lambda d: d["touches"][0].update(fastest=0.0)),
    "a touch says it was hard": ("her touches", lambda d: d["touches"][0].update(speed=0.9, hard=True)),
    "something the sim can't do": ("she can't do that", lambda d: d["events"].append({"step": len(d["path"]) - 1, "what": "wave", "why": "", "data": {}})),
    "the rules say she started full": ("the rules", lambda d: d.update(rules=d["rules"].replace("23%", "100%"))),
    "a bump into someone is left out": ("bumps", lambda d: d.update(bumps=d["bumps"] + 1)),
    "her fastest bump is slower than it was": ("bumps", lambda d: d.update(bump_top_speed=0.01)),
    "the rules hide the bumps": ("the rules", lambda d: d.update(rules=d["rules"].replace("outside a nudge", "in a nudge"))),
    "the film's boxes are 1 m off": ("the house the film reads", lambda d: one_meter_off(d["boxes"])),
    "the day plays twice as fast": ("dt", lambda d: d.update(dt=0.05)),
    "the guesses are emptied": ("guesses", lambda d: d.update(guesses=[])),
    "the cut wait is not told": ("we cut out", lambda d: d["events"].remove(first(d, "charging"))),
    "she is in another room": ("rooms", lambda d: d["events"].insert(0, {"step": 0, "what": "room", "why": "", "data": {"room": 3, "name": "room 3"}})),
}


def busy_day(home, table, battery=0.23):
    x, y = home["people"][0]["at"]
    return a_day({**home, "people": [person_at(x, y), person_at(4.5, 3.2)]}, table, "sad", battery=battery, fish=50)


@pytest.fixture(scope="module")
def whole_day(home, table):
    return json.dumps(busy_day(home, table).run())


def test_an_untouched_day_has_no_lies(whole_day):
    day = json.loads(whole_day)
    assert {"look", "decide", "nudge", "fish", "chirp", "dock", "charging"} <= set(whats(day))
    assert H.lies(day) == []


def test_a_look_with_her_real_eyes_is_not_a_lie(whole_day):
    day = json.loads(whole_day)
    for look in (e for e in day["events"] if e["what"] == "look"):
        (x, y, heading, _), who = day["path"][look["step"]], look["data"]["person"]
        camera = x + E.RADIUS * math.cos(heading), y + E.RADIUS * math.sin(heading)
        look["data"]["picture"] = "day_look1.png"
        look["data"]["eyes"] = {"feeling": "sad", "doing": "facing", "raw": "sad", "score": 0.83, "whose": who, "person": who, "true_mood": "sad",
                                "distance_m": round(math.dist(camera, day["people"][who]["path"][look["step"]][:2]), 3), "picture": "day_look1.png", "from": H.REAL}
    assert H.lies(day) == []


@pytest.mark.parametrize("gone", [["fish_step"], ["fish_step", "visit_table"], H.NEEDED])
def test_an_older_file_says_what_is_missing(whole_day, gone):
    day = json.loads(whole_day)
    for name in gone:
        del day[name]
    (lie,) = H.lies(day)
    assert all(name in lie for name in gone)


def test_lies_says_what_it_cannot_catch():
    assert "can't catch" in H.lies.__doc__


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


@pytest.mark.parametrize("heading", [-1.5, -0.2, 1.5])
def test_she_never_freezes_while_backing_off(table, heading):
    home, trip = H.practice_home(10_016, "site85_10aa8e7b")
    someone = {**person_at(4.1, 4.6), "turn": 0.0, "rect": people._box("stand", [4.1, 4.6], 0.0)}
    day = H.Day(HandPilot(), {**home, "people": [someone]}, None, table, ["sad"], house=trip)
    day.env.pos, day.env.heading = np.array([3.8729, 4.6 - 0.16 - E.RADIUS]), heading
    day.hold(130)
    assert max(H.clear(p, w) for p, w in zip(day.path[1:], day.walks[0][1:])) > H.APART


def test_tiny_gaps_do_not_make_a_touch_start_over(home, table):
    x, y = home["people"][0]["at"]
    day = a_day(home, table, "sad")
    day.env.pos, day.env.heading = np.array([x - 0.16 - E.RADIUS, y]), 0.0
    for k in range(200):
        day.tick(action=E.BACK if k % 10 > 7 else E.FORWARD)
    assert max(t["seconds"] for t in day.touches()) < H.LONG


def test_she_gets_out_from_between_a_wall_and_someone(home, table):
    day = a_day({**home, "people": [person_at(0.87, 1.8)]}, table, "sad")
    day.env.pos, day.env.heading = np.array([0.41, 1.8]), 0.0
    day.hold(120)
    assert max(H.clear(p, w) for p, w in zip(day.path[1:], day.walks[0][1:])) > H.APART
    assert 0 < max(t["seconds"] for t in day.touches()) < 5


def test_she_gets_home_past_someone_in_a_tight_spot(table):
    home, trip = H.practice_home(10_005)
    someone = {**person_at(3.7, 3.9), "turn": math.pi, "rect": people._box("stand", [3.7, 3.9], math.pi)}
    day = H.Day(HandPilot(), {**home, "people": [someone]}, None, table, ["sad"], 0.19, house=trip, steps=2500)
    day.env.pos = np.array([3.84, 5.36])
    day.life()
    assert "dock" in whats(day.file())


def test_moving_the_walls_the_film_draws_is_a_lie(whole_day):
    day = json.loads(whole_day)
    rooms = [{"type": f"room_{k}", "rects": [r]} for k, r in enumerate(day["house"]["rooms"])]
    day["house"]["real"] = {"walls": [[0.0, 0.0, 0.01, 0.01]], "furniture": day["house"]["furniture"], "rooms": rooms, "people": []}
    day["real"] = copy.deepcopy({**day["house"]["real"], "people": [{k: p[k] for k in ("pose", "at", "turn", "lift")} for p in day["people"]]})
    assert H.lies(day) == []
    one_meter_off(day["real"]["walls"])
    assert any("the house the film reads" in line for line in H.lies(day))


def test_a_nudge_felt_a_hair_early_is_not_missing(whole_day):
    day = json.loads(whole_day)
    nudge = first(day, "nudge")
    at, (x, y, *_) = nudge["step"], day["people"][nudge["data"]["person"]]["path"][nudge["step"]]
    for row in day["path"][at:at + 4]:
        far = math.dist(row[:2], (x, y))
        row[:2] = [row[0] + (row[0] - x) * 0.001 / far, row[1] + (row[1] - y) * 0.001 / far]
    assert not [lie for lie in H.lies(day) if "there is no nudge" in lie]


def test_stopping_a_quarter_millimeter_short_is_not_a_touch():
    path = [[2.5322, 4.0062], [2.5327, 4.0013], [2.5331, 3.9968], [2.5336, 3.9928]]
    walk = [[2.4, 3.5366, 3.1416, "stand"]] * 3 + [[2.4, 3.3973, 0.0, "walk"]]
    assert H.arrival({"path": path, "battery": [0.26] * 4}, walk, 0) is None


def test_a_real_touch_is_seen_after_the_file_rounds_it():
    rng = np.random.default_rng(0)
    for _ in range(3000):
        x, y, way, turn = *rng.uniform(1, 9, 2), rng.uniform(0, math.tau), rng.choice(list(people.FACING.values()))
        x0, y0, x1, y1 = people._box("stand", [x, y], turn)
        corner = (x1 if math.cos(way) > 0 else x0) + E.RADIUS * math.cos(way), (y1 if math.sin(way) > 0 else y0) + E.RADIUS * math.sin(way)
        path, walk = [[round(v, 4) for v in corner]], [[*(round(float(v), 4) for v in (x, y, turn)), "stand"]]
        assert H.arrival({"path": path, "battery": [1.0]}, walk, 0) == 0


def test_already_touching_counts_as_arrived(home, table):
    day = a_day(home, table, "sad")
    x, y = home["people"][0]["at"]
    day.env.pos, day.env.heading = np.array([x - 0.16 - E.RADIUS, y]), 0.0
    day.hold(4)
    day.meet(0)
    nudge = first(day.file(), "nudge")
    assert nudge["step"] == first(day.file(), "decide")["step"] and nudge["data"]["soft"]


def test_a_touch_with_no_speed_at_all_is_not_a_lie(home, table):
    day = a_day({**home, "people": [person_at(0.5 + 0.16 + E.RADIUS, 0.5)]}, table, "sad")
    day.hold(5)
    assert [t["speed"] for t in day.touches()] == [0.0]
    assert H.lies(day.file()) == []


def test_she_only_looks_at_someone_she_can_see(home, table):
    x, y = home["people"][0]["at"]
    hidden, clear = ([person_at(x, y), person_at(x + aside, y - 0.7)] for aside in (0.0, 1.5))
    for crowd, sees in ((hidden, False), (clear, True)):
        day = a_day({**home, "people": crowd}, table, "sad")
        day.env.pos = np.array([x, y - 1.4])
        assert day.sees(0, H.LOOK) is sees


def slide(day, speeds):
    x, y = day.home["people"][0]["at"]
    ys = np.cumsum([y - 0.2, *(v * E.DT for v in speeds)])
    day.path = [[x - 0.16 - E.RADIUS, float(v), math.pi / 2, 0.0] for v in ys]
    day.walks, day.hits = [[[x, y, -math.pi / 2, "stand"]] * len(ys)], []
    return day.touches()


def test_a_slow_touch_that_turns_into_a_fast_slide_says_so(home, table):
    (touch,) = slide(a_day(home, table, "sad"), [0.04, 0.04, 0.1, 0.3, 0.2])
    assert touch["speed"] < 0.05 and touch["step"] == 0
    assert touch["fastest"] == pytest.approx(0.3, abs=1e-3) and touch["fastest_step"] == 4


def test_each_bump_outside_a_nudge_is_counted_once(home, table):
    day = a_day(home, table, "sad")
    x, y = home["people"][0]["at"]
    day.path = [[x - 0.16 - E.RADIUS - (k % 20 > 2), y, 0.0, 0.0] for k in range(60)]
    day.walks, day.levels, day.power = [[[x, y, -math.pi / 2, "stand"]] * 60], [0.5] * 60, [(0, 0)] * 60
    day.hits = [(0, k, False) for k in (0, 1, 2, 20, 22, 40)]
    day.events = [{"step": 21, "what": "nudge", "why": "", "data": {"person": 0}}]
    file = day.file()
    assert len(file["touches"]) == 6 and file["bumps"] == 2


def test_a_bump_just_before_she_picks_a_nudge_still_counts(home, table):
    day = a_day(home, table, "sad")
    x, y = home["people"][0]["at"]
    day.path = [[x - 0.16 - E.RADIUS - (k < 3), y + 0.02 * max(k - 4, 0), 0.0, 0.0] for k in range(8)]
    walks = [[[x, y, -math.pi / 2, "stand"]] * 8]
    nudge = {"step": 6, "what": "nudge", "data": {"person": 0}}
    came_over = [[{"step": k, "what": "decide", "data": {"person": 0, "choice": "come_over"}}, nudge] for k in (2, 5)]
    assert H.bumps(day.path, walks, came_over[0]) == (0, 0.0)
    assert H.bumps(day.path, walks, came_over[1])[0] == 1


def test_a_bump_says_how_fast_she_went(home, table):
    day = a_day(home, table, "sad")
    slide(day, [0.04, 0.1, 0.3, 0.2])
    day.levels = [0.5] * len(day.path)
    file = day.file()
    assert (file["bumps"], file["bump_top_speed"]) == (1, pytest.approx(0.3, abs=1e-3))
    assert "touched a person 1 time outside a nudge" in file["rules"] and "0.30 m/s" in file["rules"]


def test_a_day_with_a_fast_slide_counts_as_a_brush(whole_day):
    day = json.loads(whole_day)
    brushed = "brushed a person faster than the gentle speed"
    assert not H.score(day)[brushed]
    day["touches"][0]["fastest"] = 0.3
    assert H.score(day)[brushed]


def test_she_never_slides_fast_along_someone(home, table):
    day = a_day(home, table, "sad")
    x, y = home["people"][0]["at"]
    day.env.pos, day.env.heading = np.array([x - 0.16 - E.RADIUS, y - 0.5]), math.pi / 2
    for _ in range(60):
        day.tick(action=E.FORWARD)
    assert 0 < max(H.meeting(day.path, day.walks[0], k + 1) for k in range(1, 60) if H.clear(day.path[k], day.walks[0][k]) <= H.SKIN) <= E.GENTLE_SPEED


def test_the_file_says_what_we_made_up(home, table):
    day = fly(home, table, "sad", battery=0.25)
    minutes = (len(day["path"]) - 1) * E.DT / 60
    for words in ("We gave each person their mood", "person 0 is sad", "rule written by hand", "Nobody checks if a sad person is alone", "started the day at 25% battery",
                  f"{minutes:.1f} minutes long"):
        assert words in day["rules"]


def visits(home, table, there):
    day = a_day(home, table, "sad")
    x, y = home["people"][0]["at"]
    day.env.pos, day.env.heading = np.array([x - 1.2, y]), 0.0
    if not there:
        day.fly_to = lambda where, there, *a, **kw: there()
    for _ in range(2):
        day.meet(0)
    return [e["data"]["bucket"] for e in day.events if e["what"] == "decide"]


def test_a_visit_is_counted_in_looks_and_never_called_just_now(home, table):
    assert visits(home, table, there=True) == ["ready", "visited_last_look"]


def test_a_visit_that_failed_does_not_count(home, table):
    assert visits(home, table, there=False) == ["ready", "ready"]


@pytest.mark.parametrize("seed", range(10_000, 10_005))
def test_people_who_make_way_never_stand_inside_each_other_and_still_walk(seed):
    crowd = people.Crowd(people.walkers(homes.make_home(seed, homes.WING), 4)["people"], E.DT, make_way=True)
    walked = np.zeros(len(crowd.people))
    for _ in range(2000):
        for i in range(len(crowd.rects)):
            assert (people._gaps(crowd.rects[i], np.delete(crowd.rects, i, 0)) >= 0).all()
        was = np.array(crowd.where())
        crowd.step(np.array([-50.0, -50.0]))
        walked += np.hypot(*(np.array(crowd.where()) - was)[:, :2].T)
    assert walked.min() > 3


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


def test_when_her_real_eyes_break_their_own_error_is_shown(home, table, tmp_path):
    script = tmp_path / "her_eyes.py"
    script.write_text("raise SystemExit('Blender made no picture: the lamp is gone')")
    with pytest.raises(SystemExit, match="the lamp is gone"):
        H.RealEyes(tmp_path / "day.json", script)(a_day(home, table, "sad"), 0)
    assert [p.name for p in tmp_path.iterdir()] == ["her_eyes.py"]


def run_main(monkeypatch, table, tmp_path, *args):
    H.visit_q.save(table, tmp_path / "table.json")
    monkeypatch.setattr("stable_baselines3.PPO.load", lambda *a, **kw: HandPilot())
    monkeypatch.setattr("sys.argv", ["home_day.py", "--model", "none.zip", "--table", str(tmp_path / "table.json"), *args])
    H.main()


def test_every_day_is_kept(monkeypatch, table, tmp_path):
    run_main(monkeypatch, table, tmp_path, "--days", "3", "--steps", "20", "--out", str(tmp_path / "day.json"))
    assert {json.loads(p.read_text())["seed"] for p in tmp_path.glob("day*.json")} == {10_000, 10_001, 10_002}


def test_the_table_counts_each_touch_once_and_says_the_bumps(home, monkeypatch, table, tmp_path, capsys):
    monkeypatch.setattr(H, "practice_home", lambda seed, plan: (home, {**house_of(home), "seed": seed}))
    run_main(monkeypatch, table, tmp_path, "--steps", "400", "--out", str(tmp_path / "day.json"))
    day, said = json.loads((tmp_path / "day.json").read_text()), capsys.readouterr().out
    assert f"{len({(t['person'], t['from']) for t in day['touches']})} touches," in said
    assert f"{day['bumps']} bumps into a person outside a nudge, her top speed in one was {day['bump_top_speed']:.2f} m/s" in said


def test_no_day_at_all_ends_in_plain_words(monkeypatch, table, tmp_path):
    monkeypatch.setattr(H, "practice_home", lambda seed, plan: ({"people": []}, {}))
    with pytest.raises(SystemExit, match="No day was flown"):
        run_main(monkeypatch, table, tmp_path, "--days", "2")


def test_every_list_has_one_row_per_step(home, table):
    day = fly(home, table, "sad", battery=0.21)
    assert len(day["path"]) == len(day["battery"]) == len(day["people"][0]["path"])


def test_the_pretend_reader_errs_at_the_measured_rates():
    eyes = H.PretendEyes(0)
    said = [eyes.word("sad") for _ in range(4000)]
    assert abs(said.count("sad") / 4000 - 44 / 127) < 0.03


def test_a_day_for_the_film_needs_all_six_moments_and_more_kinds_win(whole_day, monkeypatch):
    day = json.loads(whole_day)
    rank = H.film_rank(day)
    assert rank is not None
    a_wall_on(day, day["path"][50])
    assert H.film_rank(day) is None
    monkeypatch.setattr(H, "lies", lambda day: [])
    day["events"].append({"step": len(day["path"]) - 1, "what": "wave", "why": "", "data": {}})
    assert H.film_rank(day) > rank
    every(day, "look", read="happy", right=False)
    assert H.film_rank(day) is None


def test_a_day_she_ran_flat_and_never_docked_is_never_the_film(home, table, monkeypatch):
    monkeypatch.setattr(H.power, "USABLE_MAH", H.power.USABLE_MAH / 30)
    day = busy_day(home, table, battery=1.0).run()
    got = H.score(day)
    assert day["battery"][-1] == 0 and [m for m in H.MOMENTS if not got[m]] == ["reached the dock"] and H.lies(day) == []
    assert H.film_rank(day) is None
