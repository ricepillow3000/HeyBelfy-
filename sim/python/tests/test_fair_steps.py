from dataclasses import replace

import numpy as np
import pytest
from gymnasium import spaces

import gate
from belfy_env import BlankRoomEnv, IDLE
from lessons import LESSONS, Lesson

SQUARE = np.hypot(4, 4)


class Idle:
    observation_space = spaces.Box(-1.0, 1.0, shape=(21,), dtype=np.float32)

    def predict(self, obs, deterministic=True):
        return IDLE, None


def idle_trip_length(env, seed):
    env.reset(seed=seed)
    done = False
    while not done:
        _, _, terminated, truncated, _ = env.step(IDLE)
        done = terminated or truncated
    return env.steps


def test_the_step_cap_grows_with_the_room():
    big = BlankRoomEnv(n_boxes=0, room_sizes=True, held_out=True)
    seed = next(s for s in range(1000, 1100) if (big.reset(seed=s), big.room[0] >= 5.5 and big.room[1] >= 4.5)[1])
    w, h = big.room
    assert idle_trip_length(big, seed) == round(400 * (0.5 / 0.3) * np.hypot(w, h) / SQUARE)
    assert idle_trip_length(BlankRoomEnv(n_boxes=0), 0) == 667


def test_the_exam_counts_steps_in_4_by_4_terms():
    lesson = Lesson("mixed", n_boxes=0, train_steps=1, min_success=0.0, max_hits=1.0, max_steps=1000.0, env_kwargs={"room_sizes": True})
    env = BlankRoomEnv(n_boxes=0, room_sizes=True, held_out=True)
    raw, scaled = [], []
    for seed in range(1000, 1100):
        steps = gate.run_episode(env, lambda obs: IDLE, seed)[2]
        raw.append(steps)
        scaled.append(steps * SQUARE / np.hypot(*env.room))
    result = gate.exam(Idle(), lesson)
    assert np.isclose(result.steps, np.mean(scaled), atol=1e-9)
    assert not np.isclose(result.steps, np.mean(raw), atol=1.0)


def test_lesson_four_starts_from_lesson_three():
    assert LESSONS[3].start_from == "gentle_flying"


def test_lesson_four_picks_up_lesson_threes_brain(tmp_path, monkeypatch):
    pytest.importorskip("stable_baselines3")
    import torch
    from stable_baselines3 import PPO

    import train

    models = tmp_path / "models"
    models.mkdir()
    first = train.train(replace(LESSONS[2], start_from=""), seed=0, steps=512, verbose=0, log_dir=tmp_path / "a")
    first.save(models / "gentle_flying_seed0.zip")
    monkeypatch.setattr(train, "MODELS", models)
    monkeypatch.setattr(PPO, "learn", lambda self, *a, **k: self)
    second = train.train(LESSONS[3], seed=0, steps=1, verbose=0, log_dir=tmp_path / "b")
    for name, value in first.policy.state_dict().items():
        assert torch.allclose(value, second.policy.state_dict()[name]), name
