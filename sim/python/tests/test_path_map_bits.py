import numpy as np
import pytest

import belfy_env
from belfy_env import BlankRoomEnv


def _reference(p, q, boxes, valid, room):
    return valid & belfy_env._clear(p, q, boxes, room)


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


def _slow_floor(gx, gy, boxes, room):
    radius = belfy_env.RADIUS
    free = (gx >= radius) & (gx <= room[0] - radius) & (gy >= radius) & (gy <= room[1] - radius)
    for x0, y0, x1, y1 in boxes:
        free &= np.hypot(np.maximum(np.maximum(x0 - gx, gx - x1), 0), np.maximum(np.maximum(y0 - gy, gy - y1), 0)) >= radius - belfy_env.TOUCH
    return free


def _slow_spread(free, reached):
    while True:
        grown = reached.copy()
        grown[1:] |= reached[:-1]
        grown[:-1] |= reached[1:]
        grown[:, 1:] |= reached[:, :-1]
        grown[:, :-1] |= reached[:, 1:]
        grown &= free
        if np.array_equal(grown, reached):
            return reached
        reached = grown


def test_the_open_floor_and_what_she_can_reach_match_the_plain_loops():
    homes = pytest.importorskip("homes")
    rng = np.random.default_rng(0)
    for goal, boxes, room in [*_rooms(), *_home_rooms()]:
        axes = belfy_env._axes(room)
        grid = np.meshgrid(*axes, indexing="ij")
        free = belfy_env.free_grid(boxes, room)
        assert np.array_equal(free, _slow_floor(*grid, boxes, room))
        x, y = rng.uniform(0, room, size=(5000, 2)).T
        assert np.array_equal(belfy_env.legal_points(x, y, boxes, room), _slow_floor(x, y, boxes, room))
        for floor in (free, rng.random(free.shape) < 0.6):
            seeds = np.zeros_like(floor)
            seeds[tuple(int(np.argmin(np.abs(axis - c))) for axis, c in zip(axes, goal))] = True
            assert np.array_equal(homes.spread(floor, seeds), _slow_spread(floor, seeds & floor))
