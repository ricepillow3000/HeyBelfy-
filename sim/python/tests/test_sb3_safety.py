import gymnasium as gym
import numpy as np
import pytest

env_checker = pytest.importorskip("stable_baselines3.common.env_checker", reason="CI has no training library")
vec_env = pytest.importorskip("stable_baselines3.common.vec_env", reason="CI has no training library")

import homes
from belfy_env import BlankRoomEnv
from lessons import LESSONS

STEPS = 1500


def gentle_flying_env():
    lesson = next(l for l in LESSONS if l.name == "gentle_flying")
    return BlankRoomEnv(n_boxes=lesson.n_boxes, **lesson.env_kwargs)


def house_env():
    home = homes.make_home(homes.FIRST_TRAIN_SEED, 3)
    layout = {"seed": home["seed"], "size": home["size"], "boxes": homes.boxes(home).tolist(), "nest": home["nest"]}
    return BlankRoomEnv(homes=[layout], path_progress=True)


class NanObs(gym.Wrapper):
    def step(self, action):
        obs, *rest = self.env.step(action)
        return np.full_like(obs, np.nan), *rest


def random_walk(make_env):
    venv = vec_env.VecCheckNan(vec_env.DummyVecEnv([make_env]), raise_exception=True)
    venv.seed(0)
    venv.action_space.seed(0)
    venv.reset()
    return sum(venv.step(np.array([venv.action_space.sample()]))[2][0] for _ in range(STEPS))


@pytest.mark.parametrize("make_env", [gentle_flying_env, house_env])
def test_env_passes_the_sb3_checker(make_env):
    env_checker.check_env(make_env())


@pytest.mark.parametrize("make_env", [gentle_flying_env, house_env])
def test_random_steps_through_resets_never_make_nan_or_inf(make_env):
    assert random_walk(make_env) >= 1


def test_house_env_is_a_real_training_house():
    env = house_env()
    env.reset(seed=0)
    home = homes.make_home(homes.FIRST_TRAIN_SEED, 3)
    assert not env.held_out
    assert np.array_equal(env.room, home["size"]) and len(env.boxes)


def test_the_check_catches_a_nan_observation():
    with pytest.raises(ValueError, match="found nan"):
        random_walk(lambda: NanObs(gentle_flying_env()))
