import numpy as np
import pytest

import belfy_env
from belfy_env import BlankRoomEnv


def _legal_points_reference(gx, gy, boxes, room=(belfy_env.ROOM, belfy_env.ROOM)):
    R = belfy_env.RADIUS
    free = (gx >= R) & (gx <= room[0] - R) & (gy >= R) & (gy <= room[1] - R)
    for x0, y0, x1, y1 in boxes:
        gap = np.hypot(np.maximum(np.maximum(x0 - gx, gx - x1), 0), np.maximum(np.maximum(y0 - gy, gy - y1), 0))
        free &= gap >= R - belfy_env.TOUCH
    return free


def _clear_reference(p, q, boxes, room=(belfy_env.ROOM, belfy_env.ROOM)):
    RADIUS, TOUCH = belfy_env.RADIUS, belfy_env.TOUCH
    d, r = q - p, RADIUS - TOUCH
    boxes = np.asarray(boxes, dtype=float).reshape(-1, 4)
    corners = boxes[:, [[0, 1], [0, 3], [2, 1], [2, 3]]]
    t = np.clip(((corners - p[..., None, None, :]) * d[..., None, None, :]).sum(-1) / np.maximum((d * d).sum(-1), 1e-18)[..., None, None], 0, 1)
    near = np.linalg.norm(p[..., None, None, :] + t[..., None] * d[..., None, None, :] - corners, axis=-1)
    clip = near < r
    s = np.where(clip, RADIUS - near, 0).max((-2, -1), initial=0)
    ok = clip.sum((-2, -1)) <= 1
    ok &= (clip | (near >= r + s[..., None, None])).all((-2, -1))
    wall = (r + s)[..., None]
    room = np.asarray(room)
    ok &= ((p >= wall) & (p <= room - wall) & (q >= wall) & (q <= room - wall)).all(-1)
    for k, (x0, y0, x1, y1) in enumerate(boxes):
        e = (r + np.where(clip[..., k, :].any(-1), 0, s))[..., None]
        for lo, hi in ((np.array([x0, y0]) - e * [1, 0], np.array([x1, y1]) + e * [1, 0]), (np.array([x0, y0]) - e * [0, 1], np.array([x1, y1]) + e * [0, 1])):
            with np.errstate(divide="ignore", invalid="ignore"):
                t0, t1 = (lo - p) / d, (hi - p) / d
            inside = (p >= lo) & (p <= hi)
            tin = np.where(d == 0, np.where(inside, -np.inf, np.inf), np.minimum(t0, t1)).max(-1)
            tout = np.where(d == 0, np.where(inside, np.inf, -np.inf), np.maximum(t0, t1)).min(-1)
            ok &= np.maximum(tin, 0) > np.minimum(tout, 1)
    return ok


def _reference(p, q, boxes, valid, room):
    return valid & _clear_reference(p, q, boxes, room)


def _rooms():
    for n_boxes in (3, 6):
        for room_sizes in (False, True):
            for seed in (0, 1, 2):
                env = BlankRoomEnv(n_boxes=n_boxes, path_progress=True, room_sizes=room_sizes)
                env.reset(seed=seed)
                yield env.goal, env.boxes, env.room


def _home_rooms():
    homes = pytest.importorskip("homes")
    for seed in (1, 2):
        for level in (0, 3, homes.LEVELS - 1):
            home = homes.make_home(seed, level)
            yield np.array(home["nest"], dtype=float), homes.boxes(home), np.array(home["size"], dtype=float)


def _links(boxes, room):
    rep, free = belfy_env._cell_reps(boxes, room)
    nx, ny = free.shape
    for di, dj in belfy_env._MOVES:
        src = (slice(max(-di, 0), nx - max(di, 0)), slice(max(-dj, 0), ny - max(dj, 0)))
        dst = (slice(max(di, 0), nx - max(-di, 0)), slice(max(dj, 0), ny - max(-dj, 0)))
        yield rep[src], rep[dst], free[src] & free[dst]


def test_every_link_clears_the_same_as_the_full_test():
    for _, boxes, room in _rooms():
        for p, q, valid in _links(boxes, room):
            assert np.array_equal(belfy_env._clear_many(p, q, boxes, valid, room), _reference(p, q, boxes, valid, room))


def _same_map(monkeypatch, goal, boxes, room):
    fast = belfy_env.path_distance_map(goal, boxes, room)
    monkeypatch.setattr(belfy_env, "_clear_many", _reference)
    monkeypatch.setattr(belfy_env, "_clear", _clear_reference)
    monkeypatch.setattr(belfy_env, "legal_points", _legal_points_reference)
    full = belfy_env.path_distance_map(goal, boxes, room)
    monkeypatch.undo()
    assert np.array_equal(fast[0], full[0])
    assert np.array_equal(fast[1], full[1])


def test_the_path_map_is_byte_identical(monkeypatch):
    for goal, boxes, room in _rooms():
        _same_map(monkeypatch, goal, boxes, room)


def test_the_path_map_is_byte_identical_in_homes(monkeypatch):
    for goal, boxes, room in _home_rooms():
        _same_map(monkeypatch, goal, boxes, room)


@pytest.mark.parametrize("radius", [0.15, 0.30])
def test_clear_matches_the_full_test_on_real_segments(monkeypatch, radius):
    monkeypatch.setattr(belfy_env, "RADIUS", radius)
    for _, boxes, room in [*_rooms(), *_home_rooms()]:
        p, q = (np.concatenate(a)[::97] for a in zip(*((a[v], b[v]) for a, b, v in _links(boxes, room))))
        assert np.array_equal(belfy_env._clear(p, q, boxes, room), _clear_reference(p, q, boxes, room))


@pytest.mark.parametrize("radius", [0.15, 0.30])
def test_legal_points_match_the_full_test(monkeypatch, radius):
    monkeypatch.setattr(belfy_env, "RADIUS", radius)
    rng = np.random.default_rng(0)
    for _, boxes, room in [*_rooms(), *_home_rooms()]:
        gx, gy = rng.uniform(0, room[0], 4000), rng.uniform(0, room[1], 4000)
        assert np.array_equal(belfy_env.legal_points(gx, gy, boxes, room), _legal_points_reference(gx, gy, boxes, room))
        assert np.array_equal(belfy_env.free_grid(boxes, room), _legal_points_reference(*np.meshgrid(*belfy_env._axes(room), indexing="ij"), boxes, room))


@pytest.mark.parametrize("make", [float, np.float64])
def test_legal_points_take_a_single_point(make):
    boxes = np.array([[1.0, 1.0, 2.0, 2.0]])
    for x, y in ((1.5, 1.5), (3.0, 3.0), (0.1, 3.0)):
        got = belfy_env.legal_points(make(x), make(y), boxes)
        assert got == _legal_points_reference(make(x), make(y), boxes)
