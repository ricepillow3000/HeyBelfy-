import os
os.environ["PLANNER"] = "map"
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecFrameStack
from sb3_contrib import RecurrentPPO
import split, belfy_env as E, homes, train_memory


def one_env():
    return train_memory.make_env(n_envs=1, vec_env_cls=DummyVecEnv)


def test_memory_brain_sees_one_look_at_a_time():
    assert one_env().observation_space.shape == (E.LOOK["v2"],), "no frame stack: her memory lives in the brain"


def test_scorer_flies_a_memory_brain_and_keeps_her_memory_for_the_whole_trip(tmp_path):
    RecurrentPPO("MlpLstmPolicy", one_env(), n_steps=16, batch_size=16, device="cpu", policy_kwargs={"lstm_hidden_size": 8}).save(tmp_path / "m.zip")
    model = split.load(tmp_path / "m.zip")
    assert isinstance(model, RecurrentPPO)
    seen, predict = [], model.predict

    def spy(obs, state=None, episode_start=None, deterministic=False):
        seen.append((state, bool(np.asarray(episode_start).any())))
        return predict(obs, state=state, episode_start=episode_start, deterministic=deterministic)

    model.predict = spy
    log = split.fly(model, homes.make_home(2000, 9))
    assert log["steps"] == len(seen) > 1
    assert seen[0] == (None, True), "a new trip starts with a fresh memory"
    assert all(state is not None and not start for state, start in seen[1:]), "she keeps her memory step to step"


def test_scorer_still_flies_a_frame_stack_brain(tmp_path):
    PPO("MlpPolicy", VecFrameStack(one_env(), n_stack=4), n_steps=16, batch_size=16, device="cpu").save(tmp_path / "s.zip")
    model = split.load(tmp_path / "s.zip")
    assert type(model) is PPO
    assert split.fly(model, homes.make_home(2000, 9))["steps"] > 1
