import sys, pathlib
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import train_lidar
import belfy_env as E, homes, mapper
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecFrameStack

OLD = PPO.load(train_lidar.START, device="cpu")
STACK = OLD.observation_space.shape[0] // E.LOOK["v2"]


def v3_brain():
    env = VecFrameStack(DummyVecEnv([lambda: E.BlankRoomEnv(senses="v3")]), n_stack=STACK)
    new = PPO("MlpPolicy", env, device="cpu", policy_kwargs=OLD.policy_kwargs)
    train_lidar.warm_start(OLD, new)
    return new


def test_warm_start_flies_like_the_old_brain_whatever_the_lidar_says():
    new = v3_brain()
    rng = np.random.default_rng(0)
    old_obs = rng.uniform(-1, 1, (64, STACK, E.LOOK["v2"])).astype(np.float32)
    lidar = rng.uniform(0, 1, (64, STACK, E.LIDAR_RAYS)).astype(np.float32)
    new_obs = np.concatenate([old_obs, lidar], axis=2).reshape(64, -1)
    old_obs = old_obs.reshape(64, -1)
    assert new_obs.shape[1] == STACK * E.LOOK["v3"]
    assert np.array_equal(OLD.predict(old_obs, deterministic=True)[0], new.predict(new_obs, deterministic=True)[0])
    with torch.no_grad():
        old_v = OLD.policy.predict_values(torch.as_tensor(old_obs)).numpy()
        new_v = new.policy.predict_values(torch.as_tensor(new_obs)).numpy()
    assert np.allclose(old_v, new_v, atol=1e-5)


def test_training_homes_give_v3_looks_and_fill_her_lidar_map():
    h = homes.make_home(10000, 9)
    env = train_lidar.PlannedEnv(**{**train_lidar.env_kwargs(), "homes": [{**h, "boxes": homes.boxes(h).tolist()}]})
    obs, _ = env.reset(seed=1)
    obs, *_ = env.step(0)
    assert obs.shape == (E.LOOK["v3"],) and env.govern == "ahead"
    assert isinstance(env.plan, mapper.FeelerMap) and (env.plan.grid == mapper.OPEN).sum() > 50
