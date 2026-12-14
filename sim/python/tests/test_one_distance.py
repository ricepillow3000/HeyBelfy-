import numpy as np

from belfy_env import BlankRoomEnv
from lessons import LESSONS


class NoCache(BlankRoomEnv):
    def step(self, action):
        self._last = None
        return super().step(action)


def test_a_step_measures_the_nest_distance_once():
    env = BlankRoomEnv(n_boxes=3, **LESSONS[2].env_kwargs)
    env.reset(seed=0)
    env.step(1)
    calls = []
    measure = env._goal_distance
    env._goal_distance = lambda: calls.append(1) or measure()
    for i in range(10):
        env.step(i % 3)
    assert len(calls) == 10


def test_the_saved_distance_never_changes_a_reward():
    for index in (1, 2, 3):
        kwargs = LESSONS[index].env_kwargs
        fast, slow = BlankRoomEnv(n_boxes=3, **kwargs), NoCache(n_boxes=3, **kwargs)
        rng = np.random.default_rng(index)
        fast.reset(seed=index)
        slow.reset(seed=index)
        for _ in range(1000):
            action = int(rng.integers(5))
            a = fast.step(action)
            b = slow.step(action)
            assert np.allclose(a[1], b[1], rtol=0, atol=1e-12)
            assert a[2:4] == b[2:4]
            if a[2] or a[3]:
                seed = int(rng.integers(10**6))
                fast.reset(seed=seed)
                slow.reset(seed=seed)
