import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[1] / "python" / "tests")]
import belfy_env as E
import mapper
import split
from lidar import lidar
from random_worlds import FIRST, gap_to, random_boxes, random_room, random_spot, rngs

RAYS, REACH = 36, 6.0
MOVES = [E.FORWARD] * 5 + [E.IDLE, E.BACK, E.LEFT, E.RIGHT]


def scan(pos, heading, room, boxes, rays=RAYS):
    return lidar(pos, heading, room, boxes, rays, REACH) * REACH


def random_flat(rng, pieces=5):
    room = random_room(rng) + rng.integers(0, 80, 2) / 20
    return room, random_boxes(rng, room, pieces)


def stroll(rng, room, boxes, looks):
    pos = random_spot(rng, room, boxes)
    for _ in range(looks):
        turn = rng.uniform(-np.pi, np.pi)
        step = pos + rng.uniform(0.05, 0.4) * np.array([np.cos(turn), np.sin(turn)])
        if (step > E.RADIUS).all() and (step < room - E.RADIUS).all() and gap_to(boxes, step).min() >= E.RADIUS:
            pos = step
        yield pos, rng.uniform(-np.pi, np.pi)


def into_solid(points, room, boxes):
    walls = np.concatenate([points, room - points], axis=1).min(1)
    pieces = [np.maximum(b[:2] - points, points - b[2:]).max(1) for b in boxes]
    return np.minimum.reduce([walls, *pieces])


def middles(m, kind):
    return m.origin + (np.argwhere(m.grid == kind) + 0.5) * mapper.CELL


def test_only_real_walls_and_furniture_ever_stay_as_walls_in_her_map_however_people_walk():
    walls = 0
    for seed, rng in rngs(60):
        room, boxes = random_flat(rng)
        crowd = rng.uniform(0.3, room - 0.9, (3, 2))
        path = list(stroll(rng, room, boxes, 25))
        m = mapper.FeelerMap(path[0][0])
        for pos, heading in path:
            crowd = np.clip(crowd + rng.uniform(-0.15, 0.15, crowd.shape), 0, room - 0.6)
            here = np.hstack([crowd, crowd + 0.6])[gap_to(np.hstack([crowd, crowd + 0.6]), pos) > E.RADIUS]
            alone, seen = scan(pos, heading, room, boxes), scan(pos, heading, room, np.vstack([boxes, here]))
            m.see(pos, heading, seen, REACH, people=seen < alone)
        off = into_solid(middles(m, mapper.WALL), room, boxes)
        assert off.max() <= mapper.CELL, f"seed {seed}: a wall in her map is {off.max():.2f} m from anything solid. room {room.tolist()} boxes {boxes.tolist()}"
        walls += len(off)
    assert walls > 3000


def test_the_map_is_the_same_however_often_it_had_to_grow(monkeypatch):
    grew = 0
    for seed, rng in rngs(30):
        room, boxes = random_flat(rng)
        path = list(stroll(rng, room, boxes, 15))
        maps = []
        for half in (2.0, 12.0):
            monkeypatch.setattr(mapper, "HALF", half)
            m = mapper.FeelerMap(path[0][0])
            for pos, heading in path:
                m.see(pos, heading, scan(pos, heading, room, boxes), REACH)
            maps.append(m)
        small, big = maps
        at = np.round((small.origin - big.origin) / mapper.CELL).astype(int)
        inside = big.grid[at[0]:at[0] + small.n[0], at[1]:at[1] + small.n[1]]
        assert np.array_equal(inside, small.grid) and (big.grid != mapper.UNKNOWN).sum() == (small.grid != mapper.UNKNOWN).sum(), f"seed {seed}: growing moved or lost {np.sum(inside != small.grid)} squares"
        grew += small.n[0] > 80
    assert grew > 20


def test_with_close_rays_the_floor_she_calls_open_is_never_inside_anything():
    for seed, rng in rngs(60):
        room, boxes = random_flat(rng)
        pos, heading = random_spot(rng, room, boxes), rng.uniform(-np.pi, np.pi)
        m = mapper.FeelerMap(pos)
        m.see(pos, heading, scan(pos, heading, room, boxes, 360), REACH)
        deep = -into_solid(middles(m, mapper.OPEN), room, boxes)
        assert deep.max() <= mapper.CELL, f"seed {seed}: a square {deep.max():.2f} m inside something is called open. room {room.tolist()} boxes {boxes.tolist()} from {pos.tolist()}"


def test_a_made_up_wall_she_looks_straight_through_goes_away_and_real_ones_stay():
    turned = np.arange(RAYS) * 2 * np.pi / RAYS
    made_up = 0
    for seed, rng in rngs(60):
        room, boxes = random_flat(rng)
        pos, heading = random_spot(rng, room, boxes), rng.uniform(-np.pi, np.pi)
        true, m = scan(pos, heading, room, boxes), mapper.FeelerMap(pos)
        wrong = np.where(rng.random(RAYS) < 0.2, true * rng.uniform(0.05, 0.95, RAYS), true)
        for _ in range(rng.integers(1, 9)):
            m.see(pos, heading, wrong, REACH)
        out = np.stack([np.cos(heading + turned), np.sin(heading + turned)], 1)
        fake = middles(m, mapper.WALL)
        fake = fake[into_solid(fake, room, boxes) > mapper.CELL] - pos
        along, aside = fake @ out.T, np.abs(fake @ np.stack([-out[:, 1], out[:, 0]]))
        through = fake[((aside < 0.01) & (along > 0) & (along < true - mapper.CELL)).any(1)] + pos
        made_up += len(through)
        for _ in range(mapper.CAP):
            m.see(pos, heading, true, REACH)
        kept = [p.round(2).tolist() for p in through if m.grid[m.cell(p)] == mapper.WALL]
        assert not kept, f"seed {seed}: from {pos.tolist()} the made up walls at {kept} are still there after {mapper.CAP} clean looks"
        ends = pos + (true + mapper.CELL / 2)[:, None] * out
        lost = [k for k in range(RAYS) if true[k] < REACH - 1e-6 and m.grid[m.cell(ends[k])] != mapper.WALL]
        assert not lost, f"seed {seed}: the real walls seen by rays {lost} are gone from her map"
    assert made_up > 100


def test_with_her_look_ahead_rule_she_meets_every_flat_wall_gently_from_any_angle(monkeypatch):
    monkeypatch.setattr(split, "LIDAR_RAYS", RAYS)
    monkeypatch.setattr(split, "LIDAR_RANGE", REACH)
    bumps = 0
    for seed, rng in rngs(120):
        room, boxes = random_flat(rng, 8)
        env = split.SafeEnv(n_boxes=0)
        env.reset(seed=FIRST)
        env.govern, env.room, env.boxes, env.pos = "ahead", room, boxes, random_spot(rng, room, boxes)
        env.heading, env.goal, env.max_steps, env._trail = rng.uniform(-np.pi, np.pi), np.array([-9.0, -9.0]), 10 ** 9, [env.pos.copy()]
        env.vel, env.felt = np.zeros(2), np.zeros((0, 2))
        start = f"room {room.tolist()} boxes {boxes.tolist()} from {env.pos.tolist()} facing {env.heading}"
        for k, move in enumerate(np.repeat(rng.choice(MOVES, 50), 4)):
            touched = env.step(move)[4]["wall_hit"]
            corner = any(np.abs(n).max() < 1 - 1e-9 for n in env._contacts(env.pos).values())
            assert corner or not env.bump or env.hit_speed <= E.GENTLE_SPEED, f"seed {seed} step {k}: she hit a flat wall at {env.hit_speed:.3f} m/s. {start}"
            bumps += touched
    assert bumps > 1000


def test_any_trip_gets_the_fair_clock_of_its_own_house():
    class Still:
        observation_space = type("Space", (), {"shape": (E.LOOK["v2"],)})

        def predict(self, obs, deterministic):
            return E.IDLE, None

    for seed, rng in rngs(25):
        size = (rng.integers(60, 280, 2) / 20).tolist()
        nest = rng.uniform(0.5, np.array(size) - 0.5)
        home = {"seed": seed, "size": size, "walls": [], "furniture": [], "decor": [], "start": (nest + rng.uniform(-0.1, 0.1, 2)).tolist(), "nest": nest.tolist()}
        clock, fair = split.fly(Still(), home)["clock"], 400 * (0.5 / 0.3) * np.hypot(*size) / np.hypot(4, 4)
        assert abs(clock - fair) <= 0.5, f"seed {seed}: a {size} m house gets {clock} steps, fair is {fair:.1f}"
