import numpy as np
import pytest

import belfy_env
from belfy_env import BlankRoomEnv

STEPS = 400


def _run(n_boxes, room_sizes, seed, monkeypatch=None):
    env = BlankRoomEnv(n_boxes=n_boxes, path_progress=True, room_sizes=room_sizes)
    if monkeypatch:
        clear = belfy_env._clear
        monkeypatch.setattr(belfy_env, "_clear", lambda p, q, boxes, room: clear(p, q, env.boxes, room))
    trace = [env.reset(seed=seed)[0]]
    for k, action in enumerate(np.random.default_rng(seed).integers(0, 5, STEPS)):
        obs, reward, done, cut, _ = env.step(int(action))
        trace.append((obs, reward))
        if done or cut:
            trace.append(env.reset(seed=seed + k + 1)[0])
    return trace


def _same(a, b):
    if isinstance(a, tuple):
        return np.array_equal(a[0], b[0]) and a[1] == b[1]
    return np.array_equal(a, b)


@pytest.mark.parametrize("n_boxes", [3, 6])
@pytest.mark.parametrize("room_sizes", [False, True])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_dropping_far_boxes_changes_nothing(monkeypatch, n_boxes, room_sizes, seed):
    culled = _run(n_boxes, room_sizes, seed)
    full = _run(n_boxes, room_sizes, seed, monkeypatch)
    assert len(culled) == len(full)
    assert all(_same(a, b) for a, b in zip(culled, full))


@pytest.mark.parametrize("radius", [0.15, 0.30])
def test_only_boxes_within_reach_go_to_clear(monkeypatch, radius):
    monkeypatch.setattr(belfy_env, "RADIUS", radius)
    env = BlankRoomEnv(path_progress=True)
    env.reset(seed=0)
    env.pos = np.array([2.0, 2.0])
    seen = []
    clear = belfy_env._clear

    def spy(p, q, boxes, room):
        seen.append((np.hypot(*(q - p).T).max(initial=0), len(boxes)))
        return clear(p, q, boxes, room)

    monkeypatch.setattr(belfy_env, "_clear", spy)
    env._goal_distance()
    reach = seen[-1][0] + 2 * radius
    env.boxes = np.array([[2 + reach - 0.01, 1.9, 3.5, 2.1], [2 + reach + 0.01, 1.8, 3.5, 2.2], [3.0, 3.0, 3.5, 3.5]])
    env._goal_distance()
    assert seen[-1][1] == 1
    env.boxes = env.boxes[1:]
    env._goal_distance()
    assert seen[-1][1] == 0
