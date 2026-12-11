import json
import pathlib

import gymnasium as gym
import numpy as np
import pytest
from gymnasium import spaces
from stable_baselines3 import PPO

import export_brain

SIM = pathlib.Path(__file__).resolve().parents[2]
BRAIN = SIM / "godot" / "brain" / "belfy_brain.json"
FIXTURE = SIM / "godot" / "fixtures" / "obs_cases.json"


class _OldRoom(gym.Env):  # an old Belfy room that only had 13 numbers to sense
    observation_space = spaces.Box(-1.0, 1.0, shape=(13,), dtype=np.float32)
    action_space = spaces.Discrete(5)


def test_export_refuses_wrong_input_size(tmp_path):
    old = PPO("MlpPolicy", _OldRoom(), device="cpu")
    out = tmp_path / "brain.json"
    with pytest.raises(SystemExit) as stop:
        export_brain.export(old, out)
    assert stop.value.code not in (0, None) and "21" in str(stop.value.code), "the old brain must be refused with a message about 21 inputs"
    assert not out.exists(), "a refused brain must not leave a file behind"


def test_exported_brain_picks_what_the_model_picks():
    model = PPO.load(SIM / "models" / "belfy_ppo.zip", device="cpu")
    brain = json.loads(BRAIN.read_text(encoding="utf-8"))
    assert brain["inputs"] == 21
    obs = np.array([c["obs"] for c in json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]], dtype=np.float32)
    obs = np.concatenate([obs, np.random.default_rng(0).uniform(-1, 1, size=(200, 21)).astype(np.float32)])
    wanted, _ = model.predict(obs, deterministic=True)
    assert [export_brain.pick(brain, o) for o in obs] == wanted.tolist()


def test_every_fixture_case_has_the_action_the_brain_picks():
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
    brain = json.loads(BRAIN.read_text(encoding="utf-8"))
    assert [c["action"] for c in cases] == [export_brain.pick(brain, np.array(c["obs"])) for c in cases]
