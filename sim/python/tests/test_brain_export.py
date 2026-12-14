import json
import pathlib

import gymnasium as gym
import numpy as np
import pytest
from gymnasium import spaces

import export_brain

SIM = pathlib.Path(__file__).resolve().parents[2]
BRAIN = SIM / "godot" / "brain" / "belfy_brain.json"
FIXTURE = SIM / "godot" / "fixtures" / "obs_cases.json"


class _OldRoom(gym.Env):  # an old Belfy room that only had 13 numbers to sense
    observation_space = spaces.Box(-1.0, 1.0, shape=(13,), dtype=np.float32)
    action_space = spaces.Discrete(5)


class _StackRoom(gym.Env):
    observation_space = spaces.Box(-1.0, 1.0, shape=(84,), dtype=np.float32)
    action_space = spaces.Discrete(5)


def test_export_refuses_wrong_input_size(tmp_path):
    PPO = pytest.importorskip("stable_baselines3", reason="CI has no training library").PPO
    old = PPO("MlpPolicy", _OldRoom(), device="cpu")
    out = tmp_path / "brain.json"
    with pytest.raises(SystemExit) as stop:
        export_brain.export(old, out)
    assert stop.value.code not in (0, None) and "21" in str(stop.value.code) and "v2" in str(stop.value.code), "the old brain must be refused with a message about 21 inputs and the v2 hint"
    assert not out.exists(), "a refused brain must not leave a file behind"


def test_exported_brain_picks_what_the_model_picks(tmp_path):
    PPO = pytest.importorskip("stable_baselines3", reason="CI has no training library").PPO
    model = PPO("MlpPolicy", _StackRoom(), device="cpu", seed=0)
    out = tmp_path / "brain.json"
    export_brain.export(model, out)
    brain = json.loads(out.read_text(encoding="utf-8"))
    assert (brain["inputs"], brain["n_stack"]) == (84, 4)
    obs = np.random.default_rng(0).uniform(-1, 1, size=(300, 84)).astype(np.float32)
    wanted, _ = model.predict(obs, deterministic=True)
    assert [export_brain.pick(brain, o) for o in obs] == wanted.tolist()


def test_every_fixture_case_has_the_action_the_brain_picks():
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
    brain = json.loads(BRAIN.read_text(encoding="utf-8"))
    assert [c["action"] for c in cases] == [export_brain.pick(brain, np.concatenate([np.zeros(21 * (brain["n_stack"] - 1)), c["obs"]])) for c in cases]


def test_a_stack_brain_says_so_in_its_file(tmp_path):
    pytest.importorskip("stable_baselines3", reason="CI has no training library")
    from lessons import Lesson
    from train import train
    lesson = Lesson("tiny", n_boxes=0, train_steps=1, min_success=0, max_hits=9, max_steps=999, stack=4)
    out = tmp_path / "brain.json"
    export_brain.export(train(lesson, seed=0, steps=2048, verbose=0, log_dir=tmp_path / "log"), out)
    brain = json.loads(out.read_text(encoding="utf-8"))
    assert (brain["inputs"], brain["n_stack"]) == (84, 4), "Godot needs to know to keep the last 4 looks"
    assert len(brain["layers"][0]["w"][0]) == 84


def test_the_stack_fixture_matches_sb3_frame_stack():
    sb3 = pytest.importorskip("stable_baselines3", reason="CI has no training library")
    from stable_baselines3.common.vec_env import DummyVecEnv, VecFrameStack
    from belfy_env import BlankRoomEnv
    fx = json.loads(FIXTURE.read_text(encoding="utf-8"))["stack"]
    venv = VecFrameStack(DummyVecEnv([lambda: BlankRoomEnv(n_boxes=3)]), n_stack=fx["n_stack"])
    venv.seed(fx["seed"])
    inputs = [venv.reset()[0]]
    for a in fx["actions"]:
        inputs.append(venv.step([a])[0][0])
    assert len(fx["inputs"]) == len(inputs) > 5
    assert np.allclose(np.array(fx["inputs"]), np.array(inputs), atol=2e-6), "Godot's last 4 looks must be in SB3's order: oldest first, zeros at the start of a trip"
    assert not np.array(inputs[0])[:63].any() and np.array(inputs[0])[63:].any()
    brain = fx["brain"]
    assert brain["inputs"] == 84 and brain["n_stack"] == 4
    assert [export_brain.pick(brain, np.array(i)) for i in fx["inputs"]] == fx["picks"]


def test_the_export_docs_name_the_v2_look_size():
    import belfy_env
    assert f"v2 is {belfy_env.LOOK['v2']}" in export_brain.__doc__
