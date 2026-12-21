import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import belfy_env as E
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import VecFrameStack
import split
from train_dqn import FlyEnv, PRACTICE, TRAIN, twin


def house_env():
    pool = [{**h, "boxes": split.homes.boxes(h).tolist()} for h in [split.homes.make_home(TRAIN.start, 7)]]
    return FlyEnv(n_boxes=0, senses="v2", homes=pool)


def test_the_q_brain_starts_flying_like_the_ppo_brain():
    env = VecFrameStack(make_vec_env(house_env, n_envs=1, seed=0), n_stack=4)
    ppo = PPO("MlpPolicy", env, seed=3, device="cpu")
    dqn = twin(ppo, env, seed=0, learning_starts=0)
    looks = np.random.default_rng(0).uniform(-1, 1, (500, *env.observation_space.shape)).astype(np.float32)
    assert np.array_equal(dqn.predict(looks, deterministic=True)[0], ppo.predict(looks, deterministic=True)[0])


def test_practice_homes_are_never_training_homes():
    assert not set(PRACTICE) & set(TRAIN) and TRAIN.start >= split.homes.FIRST_TRAIN_SEED


def test_a_house_trip_gets_a_fresh_map_and_fresh_feel():
    env = house_env()
    env.reset(seed=0)
    for _ in range(5):
        obs = env.step(E.FORWARD)[0]
    plan, felt = env.plan, len(env.felt)
    env.reset(seed=1)
    assert obs.shape == (31,) and env.plan is not plan and len(env.felt) == 0 < felt and "sight" not in vars(env)
