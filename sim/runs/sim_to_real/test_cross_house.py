import itertools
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
    return [(room, door) for _, room, door in X.count(trace, TOY, 0.35)]


def test_going_there_and_back_counts_every_door():
    assert rooms(walk(1, 3)) == [(0, False), (1, True)]
    assert rooms(walk(1, 5, 1)) == [(0, False), (1, True), (2, True), (1, True), (0, True)]


def test_dithering_in_a_doorway_is_not_a_door():
    assert rooms(walk(1, 2.3, 1.9, 2.3, 1.9, 2.4, 1)) == [(0, False)]


def test_a_planted_lie_through_the_wall_is_caught():
    with pytest.raises(ValueError, match="through a wall"):
        rooms(np.array([[1.0, 1.0], [3.0, 1.0], [3.2, 1.0]]))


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
    row = {"path": "0.00>2 3.10>1 7.90~4 9.00>2", "hits": "1.00 8.00", "stuck": "0110000001"}
    row["path"] = row["path"].replace("0.00>", "0.00~")
    assert X.by(row, 5) == X.Seen(2, 1, False, 1, 2)
    assert X.by(row, 10) == X.Seen(3, 2, True, 2, 3)


def test_every_player_starts_the_same_trip_and_a_trip_repeats(tmp_path):
    job = (43_900, 8, ("random", "simple", "careful", "look", "wall"), ("today", "second"), 1, str(tmp_path))
    first = X.one_home(job)
    assert first == X.one_home(job)
    assert len({t.start for t in first}) == 1 and len({t.met for t in first}) == 2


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
    way, leg = X.pick(ring, 3.0, -np.pi / 2, knobs)
    assert abs(X.wrap(way - np.pi / 2)) < 0.2 and leg > 1
    way, _ = X.pick(ring, 3.0, np.pi / 2, knobs)
    assert abs(X.wrap(way + np.pi / 2)) < 0.2


def test_every_idea_starts_where_today_starts_and_flies_its_own_way(tmp_path):
    trips = X.one_home((43_901, 9, ("look",), tuple(X.SENSES), 5, str(tmp_path)))
    assert len({t.start for t in trips}) == 1 and len({t.metres for t in trips}) > 7


def test_the_pilot_that_is_told_everything_gets_through_doors(tmp_path):
    trips = [X.one_home((seed, 9, ("told",), ("small reflex",), 10, str(tmp_path)))[0] for seed in (43_900, 43_905)]
    assert min(X.by(t._asdict(), 10).doors for t in trips) >= 2


def test_gains_are_trip_by_trip_against_the_same_home():
    def row(seed, senses, doors, hard=0):
        path = "0.00~0" + "".join(f" {k + 1}.00>{k + 1}" for k in range(doors))
        return {"home": "level 7", "seed": str(seed), "player": "look", "senses": senses, "path": path, "hits": " ".join(["1.00"] * hard), "stuck": "0" * 10}

    rows = [row(s, "today", s % 2) for s in range(20)] + [row(s, "8x8", s % 2 + 1, hard=2) for s in range(20)] + [row(s, "turn", (s + 1) % 2) for s in range(20)]
    lines = {line.split("|")[2].strip(): line for line in X.gains(rows, 10, "look", "today").splitlines()[2:]}
    assert "+1.00 (+1.00 to +1.00)" in lines["8x8"] and "| 2.00 |" in lines["8x8"] and "+2.00 (" in lines["8x8"] and lines["8x8"].endswith("yes |")
    assert "+0.00 (" in lines["turn"] and lines["turn"].endswith("no |")
    assert "today" not in lines
