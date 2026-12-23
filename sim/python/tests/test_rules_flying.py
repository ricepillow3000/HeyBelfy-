import os
import pathlib
import subprocess
import sys
from dataclasses import replace
from itertools import pairwise

import numpy as np
import pytest

import belfy_env as E
import homes
from lessons import LESSONS
from random_worlds import FIRST, gap_to, random_room, random_spot, random_world, rngs, tell

MOVES = [E.FORWARD] * 5 + [E.IDLE, E.BACK, E.LEFT, E.RIGHT]


def random_moves(rng, count):
    return np.repeat(rng.choice(MOVES, count // 4), 4)


def test_whatever_she_does_she_is_never_inside_a_box_or_a_wall():
    for seed, rng in rngs(90):
        env = random_world(rng)
        start = tell(env)
        for k, move in enumerate(random_moves(rng, 100)):
            env.step(move)
            boxes, walls = gap_to(env.boxes, env.pos).min() - E.RADIUS, min(*env.pos, *(env.room - env.pos)) - E.RADIUS
            assert boxes >= -2 * E.TOUCH and walls >= -2 * E.TOUCH, f"seed {seed} step {k}: {-min(boxes, walls):.2e} m inside. It began at {start}"


def test_pushing_slanted_into_any_face_she_keeps_sliding_sideways():
    for seed, rng in rngs(120):
        env = random_world(rng)
        env.room = np.array([60.0, 60.0])
        side, slant = rng.integers(4), rng.uniform(np.radians(5), np.radians(80)) * rng.choice([-1, 1])
        out = np.array([(1, 0), (0, 1), (-1, 0), (0, -1)][side], float)
        along = np.array([-out[1], out[0]])
        middle, half = rng.uniform(29, 31, 2), np.where(out != 0, rng.uniform(0.1, 1.0), 20.0)
        env.boxes = np.array([[*(middle - half), *(middle + half)]])
        env.pos = middle + out * (half + E.RADIUS + rng.uniform(0, 0.2))
        env.heading, env.vel, env.goal = side * np.pi / 2 + np.pi + slant, np.zeros(2), np.array([1.0, 1.0])
        start, where, touched = tell(env), [], 0
        for _ in range(80):
            touched += env.step(E.FORWARD)[4]["wall_hit"]
            where.append(env.pos @ along)
        steady = min(abs(np.sin(slant)) * E.THRUST * (1 / E.DRAG - E.DT), E.MAX_SPEED)
        speed = abs(where[-1] - where[-21]) / (20 * E.DT)
        assert touched and speed > 0.9 * steady, f"seed {seed}: slant {np.degrees(slant):.0f} deg, she slides {speed:.3f} m/s and {steady:.3f} is free. It began at {start}"


@pytest.mark.parametrize("senses", ["v1", "v2"])
def test_the_nest_direction_is_a_full_arrow_that_points_at_the_nest_from_any_distance(senses):
    slot = {"v1": 6, "v2": 4}[senses]
    env = E.BlankRoomEnv(senses=senses)
    env.reset(seed=FIRST)
    for seed, rng in rngs(1500):
        turn, far = rng.uniform(-np.pi, np.pi), 10 ** rng.uniform(-6, np.log10(1.9))
        env.pos, env.heading = rng.uniform(0.5, 3.5, 2), rng.uniform(-np.pi, np.pi)
        env.goal = env.pos + far * np.array([np.cos(turn), np.sin(turn)])
        ahead, left = env._obs()[slot:slot + 2]
        want = np.cos(turn - env.heading), np.sin(turn - env.heading)
        assert np.allclose((ahead, left), want, atol=1e-5), f"seed {seed}: {far:.2e} m from the nest the arrow is {ahead, left}, not {want}"


def path_world(room, boxes, goal):
    env = E.BlankRoomEnv(path_progress=True)
    env.reset(seed=FIRST)
    env.room, env.boxes, env.goal = np.array(room), np.array(boxes), np.array(goal)
    env._dmap = E.path_distance_map(env.goal, env.boxes, env.room)
    return env


def walk_to_nest(env, spot):
    env.pos = np.array(spot)
    return env._goal_distance()


def clear_hop(env, p, q):
    line = p + np.linspace(0, 1, 6)[:, None] * (q - p)
    return (line >= E.RADIUS).all() and (line <= env.room - E.RADIUS).all() and min(gap_to(env.boxes, s).min() for s in line) >= E.RADIUS


def test_one_small_hop_never_makes_the_walk_to_the_nest_jump_or_beat_the_straight_line():
    cell, hops = E.ROOM / 80, 0
    for seed, rng in rngs(25):
        env = random_world(rng, path_progress=True)
        env._dmap = E.path_distance_map(env.goal, env.boxes, env.room)
        for _ in range(4):
            p, turn = random_spot(rng, env.room, env.boxes), rng.uniform(-np.pi, np.pi)
            before = walk_to_nest(env, p)
            for _ in range(30):
                turn += rng.normal(0, 0.4)
                q = p + rng.uniform(0.005, 0.05) * np.array([np.cos(turn), np.sin(turn)])
                if not clear_hop(env, p, q):
                    turn = rng.uniform(-np.pi, np.pi)
                    continue
                after, hop, hops = walk_to_nest(env, q), np.linalg.norm(q - p), hops + 1
                assert abs(after - before) <= hop + cell, f"seed {seed}: a {hop:.3f} m hop from {p.tolist()} moved the walk {before:.3f} to {after:.3f} m. {tell(env)}"
                assert after >= np.linalg.norm(q - env.goal) - 1e-9, f"seed {seed}: the walk {after:.3f} m beats the straight line. {tell(env)}"
                p, before = q, after
    assert hops > 1800


def lane(rng, gap):
    room, flip, r = random_room(rng), rng.random() < 0.5, E.RADIUS
    w, h = room[::-1] if flip else room
    x0 = rng.uniform(1.2, w - 1.7)
    x1, y, top = x0 + rng.uniform(0.05, 0.4), rng.uniform(1.3, h - 1.3), h - 2 * r - 0.05
    boxes = [[x0, 0.0, x1, y - gap / 2], [x0, y + gap / 2, x1, top]]
    her, nest = ([rng.uniform(lo + r, hi - r), rng.uniform(r, top)] for lo, hi in ((0, x0), (x1, w)))
    through, over = [[x0, y], [x1, y]], [[x0, top], [x1, top]]
    wide_through, wide_over = [[x0 - r, y], [x1 + r, y]], [[x0 - r, top + r], [x1 + r, top + r]]
    if flip:
        boxes, her, nest = [[b[1], b[0], b[3], b[2]] for b in boxes], her[::-1], nest[::-1]
        through, over, wide_through, wide_over = ([p[::-1] for p in way] for way in (through, over, wide_through, wide_over))
    return room, boxes, her, nest, (through, wide_through), (over, wide_over)


def length(*stops):
    return sum(np.linalg.norm(np.subtract(a, b)) for a, b in pairwise(stops))


@pytest.mark.parametrize("radius", [0.30, 0.349])
def test_a_gap_is_a_shortcut_only_when_she_fits_through_it(radius, monkeypatch):
    monkeypatch.setattr(E, "RADIUS", radius)
    for seed, rng in rngs(20):
        spare = -(10 ** rng.uniform(-3, -0.7)) if seed % 2 else rng.uniform(0.03, 0.2)
        room, boxes, her, nest, through, over = lane(rng, 2 * radius + spare)
        walk = walk_to_nest(path_world(room, boxes, nest), her)
        ways = [over, through] if spare > 0 else [over]
        least = min(length(her, *tight, nest) for tight, _ in ways) - max(spare, 0)
        most = min(length(her, *wide, nest) for _, wide in ways) * 1.03 + 0.05
        assert least - 1e-6 <= walk <= most, (
            f"seed {seed}: a {2 * radius + spare:.4f} m gap for her {2 * radius:.3f} m body, walk {walk:.3f} m, not {least:.3f} to {most:.3f} m. room {room.tolist()} boxes {boxes} her {her} nest {nest}")


def test_the_walk_never_jumps_as_she_slips_through_a_gap_with_3_cm_or_more_to_spare():
    for seed, rng in rngs(20):
        spare = rng.uniform(0.03, 0.05)
        room, boxes, _, nest, (_, (a, b)), _ = lane(rng, 2 * E.RADIUS + spare)
        env, a, along = path_world(room, boxes, nest), np.array(a), np.subtract(b, a)
        far, p, before = np.linalg.norm(along), None, None
        for s in np.arange(-0.25, far + 0.25, 0.02):
            q = a + s * along / far + rng.uniform(-0.45, 0.45) * spare * along[::-1] / far
            after = walk_to_nest(env, q)
            if p is not None and clear_hop(env, p, q):
                assert abs(after - before) <= np.linalg.norm(q - p) + E.ROOM / 80, f"seed {seed}: one hop from {p.tolist()} to {q.tolist()} moved the walk {before:.3f} to {after:.3f} m. {tell(env)}"
            p, before = q, after


@pytest.mark.parametrize("lesson", [*LESSONS, replace(LESSONS[1], name="crowded", n_boxes=8)], ids=lambda l: l.name)
def test_every_practice_room_of_every_lesson_has_a_way_to_the_nest(lesson):
    env = E.BlankRoomEnv(n_boxes=lesson.n_boxes, **{**lesson.env_kwargs, "path_progress": True})
    for seed, _ in rngs(30 if lesson.n_boxes else 5):
        env.reset(seed=seed)
        away = np.hypot(*(env._dmap[1] - env.pos).transpose(2, 0, 1))
        spots = np.isfinite(env._dmap[0]) & (away < 0.15)
        assert E._clear(env.pos, env._dmap[1][spots], env.boxes, env.room).any(), f"seed {seed}: no walk to the nest. {tell(env)}"


def surfaces(env, p):
    walls = [(p[0], (1, 0)), (env.room[0] - p[0], (-1, 0)), (p[1], (0, 1)), (env.room[1] - p[1], (0, -1))]
    found = {f"wall {k}": np.array(n, float) for k, (gap, n) in enumerate(walls) if gap <= E.RADIUS + E.TOUCH}
    for k, (box, gap) in enumerate(zip(env.boxes, gap_to(env.boxes, p))):
        if gap <= E.RADIUS + E.TOUCH:
            found[f"box {k}"] = (p - np.clip(p, box[:2], box[2:])) / gap
    return found


def test_a_bump_is_felt_exactly_when_she_newly_touches_something_fast_enough():
    bumps = 0
    for seed, rng in rngs(120):
        env, touching = random_world(rng), {}
        start = tell(env)
        for k, move in enumerate(random_moves(rng, 100)):
            heading = env.heading + {E.LEFT: 1, E.RIGHT: -1}.get(move, 0) * E.TURN_RATE * E.DT
            push = {E.FORWARD: 1, E.BACK: -1}.get(move, 0) * E.THRUST * E.DT
            going = env.vel * (1 - E.DRAG * E.DT) + push * np.array([np.cos(heading), np.sin(heading)])
            going *= min(1.0, E.MAX_SPEED / max(np.linalg.norm(going), 1e-12))
            now = surfaces(env, env.pos + going * E.DT)
            into = max((-(going @ now[s]) for s in now.keys() - touching.keys()), default=0.0)
            env.step(move)
            assert bool(env.bump) == (into >= E.BUMP_MIN_SPEED_CHANGE), f"seed {seed} step {k}: bump {env.bump} but she met something new at {into:.3f} m/s. It began at {start}"
            touching, bumps = now, bumps + env.bump
    assert bumps > 150


def test_every_room_gets_steps_in_proportion_to_its_size():
    env = E.BlankRoomEnv(room_sizes=True)
    for seed, _ in rngs(300):
        env.reset(seed=seed)
        fair = 400 * (0.5 / 0.3) * np.hypot(*env.room) / np.hypot(4, 4)
        assert abs(env.max_steps - fair) <= 0.5, f"seed {seed}: a {env.room.tolist()} m room gets {env.max_steps} steps, fair is {fair:.1f}"


def test_every_house_gets_steps_in_proportion_to_its_size_and_a_fresh_memory():
    for seed, rng in rngs(8):
        home = homes.make_home(seed, int(rng.integers(homes.LEVELS)))
        env = E.BlankRoomEnv(senses="v2", homes=[{"seed": seed, "size": home["size"], "boxes": homes.boxes(home), "nest": home["nest"]}])
        for trip in range(4):
            look, _ = env.reset(seed=seed + trip)
            fair = 400 * (0.5 / 0.3) * np.hypot(*home["size"]) / np.hypot(4, 4)
            assert abs(env.max_steps - fair) <= 0.5, f"seed {seed}: {home['size']} m house gets {env.max_steps} steps, fair is {fair:.1f}"
            seen = look[6] < 1
            assert seen or look[25:28].tolist() == [0.0, 0.0, 1.0], f"seed {seed} trip {trip}: she remembers a nest she never saw, {look[25:28]}"
            for _ in range(int(rng.integers(30))):
                env.step(E.FORWARD)


def test_the_nest_is_seen_only_in_range_with_a_clear_line():
    count = {True: 0, False: 0}
    for seed, rng in rngs(200):
        env = random_world(rng, senses="v2")
        for _ in range(10):
            env.pos, env.goal, env.nest_seen_at = random_spot(rng, env.room, env.boxes), rng.uniform(0.05, env.room - 0.05), None
            env._remember_nest()
            look, far = env._obs(), np.linalg.norm(env.goal - env.pos)
            line = env.pos + np.linspace(0, 1, 500)[:, None] * (env.goal - env.pos)
            crossed = [max((np.minimum(line - b[:2], b[2:] - line).min(1))) for b in env.boxes]
            if abs(max(crossed)) < 0.01:
                continue
            want = bool(far <= E.FEELER_RANGE and max(crossed) < 0)
            seen, remembered = look[4:7].tolist() != [0.0, 0.0, 1.0], look[25:28].tolist() != [0.0, 0.0, 1.0]
            assert seen == remembered == want, f"seed {seed}: nest {far:.2f} m away, clear line {max(crossed) < 0}, seen {seen}, remembered {remembered}. {tell(env)}"
            count[want] += 1
    assert min(count.values()) > 300


def test_a_setting_read_at_import_does_not_change_when_it_is_set_later():
    code = ("import os, sys; os.environ.pop('SIGHT_RANGE', None); os.environ.update(dict(p.split('=') for p in sys.argv[1:2])); import belfy_env as E;"
            "os.environ['SIGHT_RANGE'] = '9'; print(E.SIGHT_RANGE, E.BlankRoomEnv(senses='v2').sight)")
    python = pathlib.Path(E.__file__).parent
    for word in ("SIGHT_RANGE=3.5", "SIGHT_RANGE=0.25"):
        out = subprocess.run([sys.executable, "-c", code, word], cwd=python, capture_output=True, text=True, env=os.environ, check=True).stdout.split()
        assert set(map(float, out)) == {float(word.split("=")[1])}, f"{word} before import and 9 after it gave {out}"
