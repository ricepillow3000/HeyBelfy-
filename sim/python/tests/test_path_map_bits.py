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
