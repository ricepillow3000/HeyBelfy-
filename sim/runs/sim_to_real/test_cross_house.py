import itertools
import json
import math
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import cross_house as X

WALLS = [[2, 0, 2.1, 0.5], [2, 1.4, 2.1, 2], [4, 0, 4.1, 0.5], [4, 1.4, 4.1, 2]]
TOY = X.Plan("toy", {"size": [6, 2], "boxes": WALLS}, [[[0, 0, 2, 2]], [[2.1, 0, 4, 2]], [[4.1, 0, 6, 2]]], [[2, 0.5, 2.1, 1.4], [4, 0.5, 4.1, 1.4]])


def walk(*xs, y=1.0):
    """Her middle going straight along y from each x to the next, 1.5 cm a look."""
    legs = [np.arange(a, b, 0.015 if b > a else -0.015) for a, b in itertools.pairwise(xs)]
    x = np.concatenate([*legs, [xs[-1]]])
    return np.stack([x, np.full(len(x), y)], 1)


def flown(at, way=0.0, reflex=0.0):
    return np.column_stack([at, np.broadcast_to(way, len(at)), np.broadcast_to(reflex, len(at)), np.zeros(len(at))])


def rooms(trace):
    return " ".join(how + str(room) for _, room, how in X.count(trace, TOY, 0.35))


def test_going_there_and_back_counts_every_door():
    assert rooms(walk(1, 3)) == "~0 >1"
    assert rooms(walk(1, 5, 1)) == "~0 >1 >2 >1 >0"


def test_dithering_in_a_doorway_is_not_a_door():
    assert rooms(walk(1, 2.3, 1.9, 2.3, 1.9, 2.4, 1)) == "~0"


def test_a_planted_lie_through_the_wall_is_caught():
    with pytest.raises(ValueError, match="through a wall"):
        rooms(np.array([[1.0, 1.0], [3.0, 1.0], [3.2, 1.0]]))


def test_starting_in_a_doorway_is_no_new_room():
    assert rooms(np.tile([2.04, 1.0], (50, 1))) == "~0" and rooms(walk(2.06, 3)) == rooms(walk(2.04, 3)) == "~1"


def test_a_wide_opening_is_told_apart_from_a_door():
    wide = TOY._replace(doors=[[2, 0.3, 2.1, 1.7], TOY.doors[1]], house={**TOY.house, "boxes": []})
    assert [how for _, _, how in X.count(walk(1, 5), wide, 0.35)] == ["~", "=", ">"]


def test_a_minute_on_one_spot_is_a_stuck_minute():
    look = X.TICK
    still = np.tile([1.0, 1.0], (round(120 / look), 1))
    moving = np.stack([1 + np.linspace(0, 0.8, round(60 / look)), np.ones(round(60 / look))], 1)
    assert X.stuck_minutes(np.vstack([still, moving])) == [True, True, False]


def test_why_a_trip_failed_names_the_planted_reason():
    doorway, side = walk(0.5, 1.5, 0.5), np.linspace(1.1, 0.4, 60)
    turned = np.column_stack([np.linspace(0.5, 0.5, 60), side])
    assert X.why(flown(doorway, reflex=(doorway[:, 0] > 1.45).astype(float)), TOY, 0.35) == "backed off"
    assert X.why(flown(doorway, way=math.pi, reflex=1.0), TOY, 0.35) == "missed it"
    assert X.why(flown(doorway), TOY, 0.35) == "missed it"
    assert X.why(flown(np.tile([0.6, 1.0], (2000, 1)), reflex=1.0), TOY, 0.35) == "stuck"
    assert X.why(flown(np.vstack([walk(0.5, 1.1, 0.5)] * 6)), TOY, 0.35) == "circled"
    assert X.why(flown(np.vstack([walk(0.5, 1.1, 0.5)] * 6), way=math.pi), TOY, 0.35) == "never went for it"
    assert X.why(flown(np.vstack([turned, turned[::-1]] * 6), way=-math.pi / 2), TOY, 0.35) == "never went for it"


def test_a_wall_in_front_of_the_door_means_she_isnt_pointing_at_it():
    log, door = flown(walk(0.5, 1.0)), np.array(TOY.doors[0], float)
    for walls, sees in ((WALLS, True), ([*WALLS, [1.6, 0.8, 1.7, 1.2]], False)):
        assert X.points_at(log, door, np.array([6.0, 2.0]), np.array(walls, float), np.zeros(4 + len(walls), bool)).all() == sees


def test_the_score_at_a_minute_counts_only_what_she_had_done_by_then():
    row = {"path": "0.00~2 3.10>1 4.20>2 4.50>1 7.90=4 9.00>4", "hits": "1.00 8.00", "stuck": "0110000001"}
    assert X.by(row, 4) == X.Seen(1, 0, False, 1, 1, 2)
    assert X.by(row, 5) == X.Seen(1, 0, True, 3, 1, 2)
    assert X.by(row, 10) == X.Seen(1, 1, True, 4, 2, 3)


def test_every_player_starts_the_same_trip_and_a_trip_repeats(tmp_path):
    job = (43_900, 8, ("random", "forward", "still", "simple", "careful", "look", "wall", "wall as it was", "hug", "door"), ("today", "second"), 1, str(tmp_path))
    first = X.one_home(job)
    assert first == X.one_home(job)
    assert len({t.start for t in first}) == 1 and len({t.met for t in first}) == 2


def test_a_belfy_who_never_moves_goes_nowhere(tmp_path):
    for seed, home in ((43_900, 7), (43_901, 9), (43_902, X.real_home.plans()[0].stem)):
        still = X.one_home((seed, home, ("still",), ("today",), 37, str(tmp_path)))[0]
        assert still.metres == 0 and X.by(still._asdict(), 37)[:4] == (0, 0, False, 0)


def test_the_quick_players_fly_the_race_players_trip(tmp_path):
    for drawn in (True, False):
        for name in ("forward", "still"):
            quick, slow = (X.start(X.practice(43_902, 9)._replace(drawn=drawn), 43_902, "today", str(tmp_path)) for _ in range(2))
            logs = X.fly_brain(quick, 43_902, name, "today", 10, X.START), X.fly_other(slow, None, 43_902, name, 10)
            assert np.array_equal(*logs)


def test_the_middle_body_is_the_same_every_trip_and_a_drawn_one_is_not(tmp_path):
    for middle, bodies in ((True, 1), (False, 3)):
        trips = [X.one_home((seed, 7, ("still",), ("today",), 1, str(tmp_path), middle))[0] for seed in (43_901, 43_902, 43_903)]
        assert len({tuple(t.start.split()[3:]) for t in trips}) == bodies and all(t.home.endswith("middle body") == middle for t in trips)


def test_each_mixed_wall_pilot_differs_from_the_others_by_one_part(tmp_path, monkeypatch):
    names = ("wall", "wall, new numbers", "wall, new settings", "wall as it was")

    def ends():
        return [X.one_home((43_904, 9, (name,), ("today",), 20, str(tmp_path)))[0][4:] for name in names]
    assert len(set(ends())) == 4
    kept = json.loads(X.TUNED.read_text(encoding="utf-8"))
    (tmp_path / "same.json").write_text(json.dumps({**kept, "wall, old body, today": kept["wall, today"]}), encoding="utf-8")
    monkeypatch.setattr(X, "TUNED", tmp_path / "same.json")
    new, numbers, settings, old = ends()
    assert new == numbers and settings == old and new != old


def test_the_morning_homes_are_new_and_the_race_homes_stay_the_same():
    race, morning = ({seed for seed, home in X.jobs(None, *said)} for said in ((700,), (0, 70_000, 800)))
    assert len(list(X.jobs(None, 700))) == 700 and race == {*range(40_700, 40_900), *range(41_700, 41_900), *range(42_700, 42_900)}
    assert morning == {*range(70_000, 70_800), *range(71_000, 71_800), *range(72_000, 72_800)} and X.practice(72_799, 9).rooms


def test_a_long_trip_begins_with_the_short_one(tmp_path):
    short, long = (X.one_home((43_900, 8, ("simple", "look"), ("today",), minutes, str(tmp_path))) for minutes in (10, 20))
    for a, b in zip(short, long):
        assert X.by(a._asdict(), 10) == X.by(b._asdict(), 10) and a.why == b.why


def test_she_can_start_in_both_real_apartments(tmp_path):
    stems = [plan.stem for plan in X.real_home.plans()]
    trips = [X.one_home((43_900, stem, ("random",), ("today",), 1, str(tmp_path)))[0] for stem in stems]
    assert len(stems) == 2 == len({t.home for t in trips}) and min(t.metres for t in trips) > 0


def test_sealed_and_race_homes_are_refused():
    for seed in (2000, 2199, 50_000, 59_999):
        with pytest.raises(SystemExit, match="not yours"):
            X.practice(seed, 7)


def test_eight_by_eight_sees_through_a_doorway_her_wide_beam_misses():
    room, boxes = np.array([6.0, 4.0]), np.array([[4, 0, 4.1, 1.55], [4, 2.45, 4.1, 4]], float)

    def reads(name, x):
        eyes = X.SENSES[name]
        return X.see(np.array([x, 2.0, 0, 0, 0, 0]), np.radians(np.array(eyes.aims, float)), math.radians(eyes.half), room, boxes, np.zeros(6, bool), 0.349)

    assert reads("today", 1.0)[0] < 2.8
    assert min(reads("8x8", 1.0)[3:5]) > X.SENSES["8x8"].far > max(reads("8x8", 1.8)[[0, 7]])


def test_she_picks_the_gap_she_fits_through_and_not_the_way_she_came():
    ring = np.full(X.BINS, 1.2)
    ring[15:22] = ring[51:58] = 3.0
    knobs = X.START.copy()
    knobs[X.KNOB_NAMES.index("wild")] = 0
    way, leg, gap = X.pick(ring, 3.0, -np.pi / 2, knobs)
    assert abs(X.wrap(way - np.pi / 2)) < 0.2 and leg > 1 and gap
    way, _, _ = X.pick(ring, 3.0, np.pi / 2, knobs)
    assert abs(X.wrap(way + np.pi / 2)) < 0.2
    assert not X.pick(np.full(X.BINS, 1.2), 3.0, 99, knobs)[2]


def test_every_idea_starts_where_today_starts_and_flies_its_own_way(tmp_path):
    trips = X.one_home((43_901, 9, ("look",), tuple(X.SENSES), 20, str(tmp_path)))
    assert len({t.start for t in trips}) == 1 and len({t.metres for t in trips}) > 7


def half_turn_s(seed, drawn, *minds):
    """How long half a turn takes the simulator's body, then how long each of these minds thinks it takes."""
    env = X.start(X.practice(43_900, 7)._replace(drawn=drawn), seed, "today", None)
    env.boxes, env.room, env.weak, env.air_now[0] = np.zeros((0, 4)), np.array([50.0, 50.0]), np.zeros(4, bool), 0
    env.now[:2] = 25.0
    p, c = env.physics, env.chip
    looks, turned = 0, 0.0
    while turned < math.pi:
        was = env.heading
        env.step(X.RIGHT)
        turned, looks = turned + abs(X.wrap(env.heading - was)), looks + 1
    took = [looks * X.TICK]
    for mind in ([p.spin_top, p.spin_up, p.thrust, p.drag, c.curve, c.fold], *minds):
        s, looks = np.append(np.zeros(X.ME), mind), 0
        while s[X.TURNED] < math.pi:
            X.feel(3.0, 3.0, 3.0, X.RIGHT if looks else -1, math.nan, s)
            looks += 1
        took.append(looks * X.TICK)
    return took


def test_the_pilot_turns_half_way_round_when_she_thinks_she_did(tmp_path, monkeypatch):
    path = X.judge.bodies(["front"], tmp_path)
    monkeypatch.setattr(X.judge, "bodies", lambda *_: path)
    real, timed, new, old = half_turn_s(43_900, False, X.MIDDLE, X.BEFORE)
    drawn = np.array([half_turn_s(seed, True) for seed in range(43_900, 43_940)])
    assert abs(new / real - 1) < 0.15 and abs(new / np.median(drawn[:, 0]) - 1) < 0.15 and abs(timed / real - 1) < 0.05
    assert np.abs(drawn[:, 1] / drawn[:, 0] - 1).max() < 0.1
    assert old / real < 0.6


def test_hug_turns_left_when_the_wall_goes_away_and_right_when_it_comes_close():
    def move(left):
        s = np.append(np.zeros(X.ME), X.MIDDLE)
        s[X.PHASE], s[X.SPEED] = X.GO, 0.05
        return X.wall_brain(3.0, left, True, s, X.START)

    assert (move(3.0), move(0.5), move(1.0)) == (X.LEFT, X.RIGHT, X.IDLE)


def test_her_reflex_only_shrinks_at_a_gap_she_has_seen(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "tuned", lambda name, senses: X.START)

    def metres(player):
        return [[t.path + t.why + str(t.metres) for t in X.one_home((seed, 8, (player,), (sense,), 37, str(tmp_path)))] for sense in ("today", "door reflex") for seed in range(43_901, 43_907)]

    wall, door = metres("wall"), metres("door")
    assert wall[:6] == wall[6:] and door[:6] != door[6:]


def test_the_pilot_that_is_told_everything_gets_through_doors(tmp_path):
    trips = [X.one_home((seed, 9, ("told",), ("small reflex",), 10, str(tmp_path)))[0] for seed in (43_900, 43_905)]
    assert min(X.by(t._asdict(), 10).doors for t in trips) >= 2


def test_gains_are_trip_by_trip_and_only_new_rooms_count():
    def row(seed, senses, rooms, hard=0, home="level 7"):
        path = "0.00~0" + "".join(f" {k + 1}.00>{room}" for k, room in enumerate(rooms))
        return {"home": home, "seed": str(seed), "player": "wall", "senses": senses, "path": path, "hits": " ".join(["1.00"] * hard), "stuck": "0" * 10}

    rows = [row(s, "today", [1, 0, 1, 0][:4 * (s % 2)]) for s in range(20)] + [row(s, "8x8", [1, 2][:s % 2 + 1], hard=2) for s in range(20)]
    rows += [row(s, "turn", [1][:(s + 1) % 2]) for s in range(20)] + [row(1, senses, [], home=home) for senses in ("today", "turn") for home in ("site1", "site2")]
    lines = {tuple(cell.strip() for cell in line.split("|")[1:3]): line for line in X.gains(rows, 10, "wall").splitlines()[2:]}
    better = lines["practice", "8x8"]
    assert "+1.00 (+1.00 to +1.00)" in better and "| 2.00 |" in better and "+2.00 (" in better and better.endswith("yes |")
    assert "+0.00 (" in lines["practice", "turn"] and lines["practice", "turn"].endswith("no |")
    assert {group for group, _ in lines} == {"practice", "site1", "site2"} and ("practice", "today") not in lines


def test_uneven_timing_holds_a_tenth_of_her_looks_and_never_past_the_next(tmp_path):
    slow, lands = X.uneven(5, 20_000, 0.122)
    assert abs(slow.mean() - 0.1) < 0.01 and 0.02 < lands.min() < 0.03 and 0.2 < lands.max() < X.TICK
    assert abs(lands.mean() - 0.122) < 0.002
