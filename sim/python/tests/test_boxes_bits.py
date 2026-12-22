"""The box math runs over all boxes at once, and must match the plain one-box-at-a-time loops to the last bit."""
import numpy as np
import pytest

import belfy_env
from belfy_env import FEELER_ANGLES, FEELER_RANGE, RADIUS, TOUCH, BlankRoomEnv

NEAR_BY = [0.0, 1e-12, -1e-12, 1e-9, -1e-9, 5e-9, 1e-8, -1e-8, 1e-6, -1e-3, 0.01, 0.05, 0.2]


def ref_feelers(env):
    angles = env.heading + FEELER_ANGLES
    d = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    d[np.abs(d) < 1e-12] = 1e-12
    dist = np.full(len(d), FEELER_RANGE)
    for lo, hi, inside in [((0, 0), env.room, True)] + [(b[:2], b[2:], False) for b in env.boxes]:
        t1, t2 = (np.array(lo) - env.pos) / d, (np.array(hi) - env.pos) / d
        near = np.minimum(t1, t2).max(axis=1)
        far = np.maximum(t1, t2).min(axis=1)
        if inside:
            dist = np.minimum(dist, far)
        else:
            dist = np.where((near <= far) & (far >= 0) & (near >= 0), np.minimum(dist, near), dist)
    return dist / FEELER_RANGE


def ref_clearance(env):
    x, y = env.pos
    return min([x, env.room[0] - x, y, env.room[1] - y] + [env._gap(b, env.pos) for b in env.boxes]) - RADIUS


def ref_overlaps(env):
    return any(env._gap(b, env.pos) < RADIUS - TOUCH for b in env.boxes)


def ref_push(env):
    hit = False
    for x0, y0, x1, y1 in env.boxes:
        lo, hi = np.array([x0, y0]), np.array([x1, y1])
        away = env.pos - np.clip(env.pos, lo, hi)
        dist = np.linalg.norm(away)
        if dist >= RADIUS - TOUCH:
            continue
        if dist > 0:
            normal = away / dist
            env.pos = env.pos + normal * (RADIUS - dist)
            env.vel = env.vel - min(env.vel @ normal, 0.0) * normal
        else:
            ways = np.concatenate([env.pos - lo, hi - env.pos]) + RADIUS
            i = int(np.argmin(ways))
            axis = i % 2
            env.pos[axis] = lo[axis] - RADIUS if i < 2 else hi[axis] + RADIUS
            env.vel[axis] = 0.0
        hit = True
    return hit


def _envs():
    for n_boxes in (0, 3, 6):
        for room_sizes in (False, True):
            env = BlankRoomEnv(n_boxes=n_boxes, room_sizes=room_sizes, senses="v2", path_progress=True)
            env.reset(seed=n_boxes + 10 * room_sizes)
            yield env
    homes = pytest.importorskip("homes")
    for seed, level in [(0, 3), (1, 6), (2, 5)]:
        home = homes.make_home(seed, level)
        env = BlankRoomEnv(homes=[{**home, "boxes": homes.boxes(home).tolist()}], senses="v2", path_progress=True)
        env.reset(seed=seed)
        yield env


def _points(env, rng):
    room = env.room
    yield from rng.uniform(0, 1, size=(60, 2)) * room
    for box in env.boxes:
        x0, y0, x1, y1 = box
        yield (x0 + x1) / 2, (y0 + y1) / 2
        yield rng.uniform(x0, x1), rng.uniform(y0, y1)
        for gap in NEAR_BY:
            r = RADIUS - TOUCH + gap
            yield x1 + r, rng.uniform(y0, y1)
            yield x0 - r, rng.uniform(y0, y1)
            yield rng.uniform(x0, x1), y1 + r
            yield rng.uniform(x0, x1), y0 - r
            for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                a = rng.uniform(0, 2 * np.pi)
                yield cx + r * np.cos(a), cy + r * np.sin(a)


def _states():
    rng = np.random.default_rng(7)
    for env in _envs():
        for p in _points(env, rng):
            env.pos = np.array(p, dtype=float)
            env.heading = float(rng.uniform(-np.pi, np.pi))
            env.vel = rng.uniform(-0.3, 0.3, size=2)
            yield env


def test_feelers_match_the_loop():
    for env in _states():
        assert np.array_equal(env._feelers(), ref_feelers(env))


def test_clearance_and_overlap_match_the_loop():
    for env in _states():
        assert env._clearance() == ref_clearance(env)
        assert env._overlaps_a_box() == ref_overlaps(env)


def test_push_out_matches_the_loop():
    for env in _states():
        pos, vel = env.pos.copy(), env.vel.copy()
        got = env._push_out_of_boxes()
        after = env.pos.copy(), env.vel.copy()
        env.pos, env.vel = pos, vel
        want = ref_push(env)
        assert got == want
        assert np.array_equal(after[0], env.pos) and np.array_equal(after[1], env.vel)


@pytest.mark.parametrize("room_sizes", [False, True])
def test_a_run_is_the_same_with_the_loops(monkeypatch, room_sizes):
    def run():
        env = BlankRoomEnv(n_boxes=6, room_sizes=room_sizes, senses="v2", path_progress=True, zone_k=0.5)
        trace = [env.reset(seed=3)[0]]
        for k, action in enumerate(np.random.default_rng(3).integers(0, 5, 300)):
            obs, reward, done, cut, _ = env.step(int(action))
            trace.append((obs, reward))
            if done or cut:
                trace.append(env.reset(seed=4 + k)[0])
        return trace

    fast = run()
    for name, ref in [("_feelers", ref_feelers), ("_clearance", ref_clearance), ("_overlaps_a_box", ref_overlaps), ("_push_out_of_boxes", ref_push)]:
        monkeypatch.setattr(belfy_env.BlankRoomEnv, name, ref)
    slow = run()
    assert len(fast) == len(slow)
    for a, b in zip(fast, slow):
        if isinstance(a, tuple):
            assert np.array_equal(a[0], b[0]) and a[1] == b[1]
        else:
            assert np.array_equal(a, b)


class _NoBoxMath(np.ndarray):
    def __getitem__(self, key):
        raise AssertionError("box math ran with no boxes")


def test_no_boxes_means_no_box_math(monkeypatch):
    env = BlankRoomEnv(n_boxes=0, senses="v2", path_progress=True)
    env.reset(seed=1)
    env.boxes = np.zeros((0, 4)).view(_NoBoxMath)

    def no_gaps(*_):
        raise AssertionError("box math ran with no boxes")

    monkeypatch.setattr(belfy_env, "_gaps", no_gaps)
    walls_only = BlankRoomEnv(n_boxes=0, senses="v2", path_progress=True)
    walls_only.reset(seed=1)
    walls_only.pos, walls_only.heading = env.pos.copy(), env.heading
    assert env._clearance() == ref_clearance(walls_only)
    assert env._overlaps_a_box() is False
    assert env._push_out_of_boxes() is False
    assert np.array_equal(env._feelers(), ref_feelers(walls_only))
