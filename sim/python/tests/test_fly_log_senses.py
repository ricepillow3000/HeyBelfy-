import gymnasium as gym
import numpy as np

import fly_log
import gate
import homes


class StillBrain:
    def __init__(self, senses, stack):
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (gate.LOOK[senses] * stack,))

    def predict(self, obs, deterministic=True):
        assert obs.shape == self.observation_space.shape
        return np.array(0), None


def test_a_v2_brain_flies_a_home_with_its_own_senses():
    log = fly_log.fly(StillBrain("v2", 4), homes.make_home(10_000, 7))
    assert len(log["steps"]) > 1
