import hashlib

import numpy as np
import pytest

from belfy_env import LIDAR_RANGE, LIDAR_RAYS, LOOK, BlankRoomEnv
from lidar import lidar

BEFORE = {
    "v1": "0172e9132080db9576772d5174cc31d60fbfd6f5539af0cd8a30fb1f6bed4fdb",
    "v2": "494d529f7a68e13d61df1a4abb55398ecbffeee19c853f66c7fe96d4538748c6",
}


def flights(senses):
    for seed in range(5):
        env = BlankRoomEnv(n_boxes=3, senses=senses, room_sizes=True)
        obs, _ = env.reset(seed=seed)
        yield env, obs
        rng = np.random.default_rng(seed)
        for _ in range(60):
            obs, *_ = env.step(int(rng.integers(5)))
            yield env, obs


@pytest.mark.parametrize("senses", ["v1", "v2"])
def test_old_senses_are_byte_for_byte_the_same(senses):
    h = hashlib.sha256()
    for _, obs in flights(senses):
        h.update(obs.tobytes())
    assert h.hexdigest() == BEFORE[senses]


def test_v3_is_v2_plus_36_lidar_rays_out_to_6_m():
    assert (LIDAR_RAYS, LIDAR_RANGE) == (36, 6.0)
    assert LOOK["v3"] == LOOK["v2"] + 36 == 67
    for (env, obs), (_, old) in zip(flights("v3"), flights("v2")):
        assert obs.shape == (67,) and obs.dtype == np.float32 and env.observation_space.contains(obs)
        assert np.array_equal(obs[:31], old)
        want = lidar(env.pos, env.heading, env.room, env.boxes, 36, 6.0).astype(np.float32)
        assert np.array_equal(obs[31:], want)
