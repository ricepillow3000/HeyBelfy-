"""Rules nobody wrote down about her body, her practice homes and her pay. Each test tries to break one with made-up cases that lean to the nasty edges:
thin walls, doors a hair wider than she is, starts that already touch a corner, top speed, and bodies at the ends of their ranges. Still air only."""
import math
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import flock as F
from lidar import lidar

R, KNOB, EYE, AWAY = F.BODY_R, {name: k for k, name in enumerate(F.fast.KNOBS)}, F.BODY_R - 0.001, F.MAX_M
BODY = F.body.load()
PERFECT = {"sensor_noise_m": 0.0, "sensor_dropout": 0.0}
NO_DICE = {**PERFECT, "stop_mm": 0.0}
CASES = 300


def a_body(rng):
    ends = rng.integers(0, 3)
    drawn = [*F.shaken(rng), *F.fast.Trouble(), *F.chip(BODY, rng)] if ends else [*F.NOMINAL, *F.fast.Trouble(), *F.chip(BODY)]
    drawn[14], drawn[15] = 0.0, (0.0, 1.0, drawn[15])[rng.integers(3)]
    return np.array(drawn)


def a_place(rng):
    """A room with thin walls and small boxes, and half of the time a doorway 0.1 mm to 2 cm wider than she is."""
    size, boxes = rng.uniform(1.5, 4.0, 2), []
    if rng.random() < 0.5:
        x, thick, wide = rng.uniform(0.75, size[0] - 0.7), rng.choice((0.01, 0.1)), 2 * R + 10 ** rng.uniform(-4, -1.7)
        y = rng.uniform(0, size[1] - wide)
        boxes = [[x, 0, x + thick, y], [x, y + wide, x + thick, size[1]]]
    for corner in rng.uniform(0, size, (rng.integers(0, 4), 2)):
        boxes.append([*corner, *np.minimum(corner + rng.uniform(0.01, 0.8, 2), size)])
    return size, np.array(boxes, float).reshape(-1, 4)


def a_start(rng):
    """Where she starts: anywhere she fits, and most of the time pushed against the nearest thing, so she touches it."""
    while True:
        size, boxes = a_place(rng)
        for spot in rng.uniform(R, size - R, (20, 2)):
            if len(boxes) and rng.random() < 0.7:
                near = np.clip(spot, boxes[:, :2], boxes[:, 2:])
                near = near[np.hypot(*(near - spot).T).argmin()]
                gap = math.dist(near, spot)
                spot = near + (spot - near) / gap * R * (1 + 1e-12) if gap else spot
            if F.fast.fits(*spot, size, boxes, R):
                heading = rng.choice((rng.uniform(-4, 4), rng.integers(-2, 3) * math.pi / 2))
                way, speed = rng.uniform(-4, 4), rng.choice((0.0, 0.05, 0.6)) * rng.random()
                now = np.zeros(18)
                now[:6], now[14:18] = [*spot, speed * math.cos(way), speed * math.sin(way), heading, rng.uniform(-1, 1)], AWAY
                return size, boxes, now


def fly(size, boxes, now, moves, drawn, seed=0, **knobs):
    """Flies a copy of her with fast.py's own step, and gives her state after every look, her hard hits and her touches."""
    now, rng, looks, set_to = now.copy(), np.random.default_rng(seed), np.zeros(40, np.float32), np.array([{**BODY, **knobs}[k] for k in F.fast.KNOBS], float)
    none, path = (np.zeros((0, 2)), np.zeros(0, bool)), []
    for move in moves:
        _, hard, _, touches = F.fast.step(rng, int(move), now, size, boxes, *none, drawn, np.array([0, 0, 60, 60, 0, 0.0]), looks, set_to, np.zeros(4 + len(boxes), bool), True)
        path.append([*now, hard, touches])
    return np.array(path)


def cases(seed):
    for k in range(CASES):
        rng = np.random.default_rng([seed, k])
        yield k, rng, *a_start(rng), a_body(rng)


def test_she_never_goes_into_or_through_a_wall():
    touches = 0
    for k, rng, size, boxes, now, drawn in cases(1):
        path = fly(size, boxes, now, rng.integers(0, 5, 12), drawn, default_power=1.0, escape_power=1.0)
        touches += path[:, 19].sum()
        for a, b in zip(np.vstack([now[:2], path[:-1, :2]]), path[:, :2]):
            assert F.fast.fits(*b, size, boxes, R - 1e-6), (k, a, b)
            line = np.linspace(a, b, 9)[:, None]
            assert not ((line > boxes[:, :2]) & (line < boxes[:, 2:])).all(2).any(), (k, a, b)
    assert touches > CASES


def test_her_nose_reads_the_nearest_thing_in_its_cone_and_nothing_behind_it():
    for k, rng, size, boxes, now, drawn in cases(2):
        x, y, *_, heading = fly(size, boxes, now, rng.integers(0, 5, 3), drawn, **PERFECT)[-1][:5]
        read, half = F.fast.sight(x, y, heading, drawn[16], R, size, boxes, np.zeros(4 + len(boxes), bool)), drawn[16]
        eye = np.array([x, y]) + EYE * np.array([math.cos(heading), math.sin(heading)])
        spots = np.vstack([boxes[:, [0, 1]], boxes[:, [0, 3]], boxes[:, [2, 1]], boxes[:, [2, 3]], np.clip(eye, boxes[:, :2], boxes[:, 2:]), [[0, eye[1]], [size[0], eye[1]], [eye[0], 0], [eye[0], size[1]]]]) - eye
        off = (np.arctan2(spots[:, 1], spots[:, 0]) - heading + math.pi) % (2 * math.pi) - math.pi
        fan = [*np.linspace(-half, half, 41), *(o + d for o in off for d in (-1e-7, 0, 1e-7) if abs(o + d) <= half)]
        true = min(lidar(eye, heading + a, size, boxes, 1, 6.0)[0] * 6.0 for a in fan)
        assert read == pytest.approx(min(true - 0.001, AWAY), abs=1e-5), (k, x, y, heading)


def test_with_no_push_she_never_speeds_up_and_a_touch_never_adds_speed():
    touches = 0
    for k, _, size, boxes, now, drawn in cases(3):
        now[5] = 0
        path = fly(size, boxes, now, [0] * 12, drawn)
        speed = np.hypot(*np.vstack([now, path[:, :18]])[:, 2:4].T)
        assert (np.diff(speed) <= 1e-12).all() and not path[:, 5].any(), (k, speed)
        touches += path[:, 19].sum()
    assert touches > CASES / 4


def test_a_turned_or_mirrored_home_gives_the_turned_or_mirrored_trip():
    for k, rng, size, boxes, now, drawn in cases(4):
        (w, d), (x0, y0, x1, y1), moves, slow = size, boxes.T, rng.integers(0, 5, 10), BODY["slow_turn"]
        turned, mirrored = now.copy(), now.copy()
        turned[:5] = d - now[1], now[0], -now[3], now[2], now[4] + math.pi / 2
        mirrored[[1, 3, 4, 5]] = d - now[1], -now[3], -now[4], -now[5]
        path = fly(size, boxes, now, moves, drawn, **PERFECT)
        other = fly(np.array([d, w]), np.stack([d - y1, x0, d - y0, x1], 1), turned, moves, drawn, **PERFECT)
        assert other[:, [1, 0, 3, 2, 4, 5, 16, 18]] == pytest.approx(path[:, [0, 1, 2, 3, 4, 5, 16, 18]] * [1, -1, 1, -1, 1, 1, 1, 1] + [0, d, 0, 0, math.pi / 2, 0, 0, 0], abs=1e-6), k
        path = fly(size, boxes, now, moves, drawn, **NO_DICE)
        other = fly(size, np.stack([x0, d - y1, x1, d - y0], 1), mirrored, np.array([0, 1, 2, 4, 3])[moves], drawn, **{**NO_DICE, "slow_turn": -slow})
        assert other[:, [0, 1, 2, 3, 4, 5, 16, 18]] == pytest.approx(path[:, [0, 1, 2, 3, 4, 5, 16, 18]] * [1, -1, 1, -1, -1, -1, 1, 1] + [0, d, 0, 0, 0, 0, 0, 0], abs=1e-6), k


def a_home(rng):
    """Two or three rooms in a row, each with a doorway somewhere in its wall, 0.71 to 0.9 m wide."""
    high, x, rooms, doors, walls = rng.uniform(1.5, 3.0), 0.0, [], [], []
    for last in [False] * rng.integers(1, 3) + [True]:
        wide = rng.uniform(1.0, 2.5)
        rooms.append([x, 0, x + wide, high])
        x += wide
        if not last:
            gap = rng.choice((0.71, 0.8, 0.9))
            y = rng.uniform(0, high - gap)
            doors.append([x, y, x + 0.1, y + gap])
            walls += [[x, 0, x + 0.1, y], [x, y + gap, x + 0.1, high]]
            x += 0.1
    return {"seed": 46_500, "level": 1, "size": [x, high], "rooms": rooms, "doors": doors, "walls": walls, "furniture": [], "decor": []}


@pytest.fixture(scope="module")
def village():
    rng = np.random.default_rng(6)
    return F.pack([a_home(rng) for _ in range(60)])


def crowd(village, n, near=np.inf, facing=np.pi, **knobs):
    crew = F.Flock(village, n, 0)
    crew.begin(range(n), [k % len(village.size) for k in range(n)], near, facing)
    crew.drawn[:, 14] = 0
    for name, value in knobs.items():
        crew.knobs[:, KNOB[name]] = value
    return crew


def test_a_room_counts_once_when_all_of_her_is_in_and_circles_never_earn(village):
    crew, rng, n = crowd(village, CASES, near=2.0, facing=0.5, default_power=1.0), np.random.default_rng(7), CASES
    seen, best = np.zeros(n, int), lambda e: F.nearest(village, crew.home[e], crew.been[e], *crew.now[e, :2])[1]
    for step in range(60):
        been, start, way = crew.been.copy(), crew.now[:, :2].copy(), [best(e) for e in range(n)]
        crew.step(np.where(rng.random(n) < 0.7, 1, rng.integers(0, 5, n)))
        seen += crew.news
        assert [int(b).bit_count() - 1 for b in crew.been] == seen.tolist() and not (been & ~crew.been).any()
        for e in range(n):
            x, moved = crew.now[e, 0], math.dist(start[e], crew.now[e, :2]) + 0.03
            for k, (x0, _, x1, _) in enumerate(village.rects[crew.home[e], :village.n_rooms[crew.home[e]]]):
                new = crew.been[e] >> k & 1 and not been[e] >> k & 1
                assert not new or x0 + R - moved <= x <= x1 - R + moved, (step, e, x)
                assert crew.been[e] >> k & 1 or not x0 + R + 0.002 <= x <= x1 - R - 0.002, (step, e, x)
            if crew.been[e] == been[e] and math.isfinite(way[e]):
                assert crew.pay[e] + F.HIT * crew.hits[e] <= 0.2 * (way[e] - best(e)) + 1e-9, (step, e)
    assert seen.sum() > n / 2


def test_her_trip_never_depends_on_who_flies_beside_her(village):
    one, two, rng = crowd(village, 300, **NO_DICE), crowd(village, 300, **NO_DICE), np.random.default_rng(8)
    others = np.arange(300) % 2 == 1
    two.drawn[others], two.home[others], two.been[others] = two.drawn[0], two.home[0], two.been[0]
    two.now[others] = two.now[0]
    for _ in range(40):
        moves = rng.integers(0, 5, 300)
        one.step(moves)
        two.step(np.where(others, rng.integers(0, 5, 300), moves))
        for mine, theirs in ((one.now, two.now), (one.looks, two.looks), (one.pay, two.pay), (one.been, two.been)):
            assert (mine[~others] == theirs[~others]).all()


def test_a_trip_cut_in_two_goes_on_like_one_trip(village):
    whole, rng = crowd(village, 300), np.random.default_rng(9)
    moves = rng.integers(0, 5, (40, 300))
    for turn in moves[:20]:
        whole.step(turn)
    later = F.Flock(village, 300, 1)
    for name in ("home", "been", "ticks", "whole", "now", "drawn", "draft", "looks", "knobs"):
        getattr(later, name)[:] = getattr(whole, name)
    later.rng.bit_generator.state = whole.rng.bit_generator.state
    for turn in moves[20:]:
        whole.step(turn)
        later.step(turn)
        assert (whole.now == later.now).all() and (whole.pay == later.pay).all() and (whole.looks == later.looks).all()
