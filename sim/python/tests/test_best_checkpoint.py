import json
import sys
from dataclasses import replace
from types import SimpleNamespace

import pytest
from test_gate import EASY, Fake, Idle, Steer, models_in_a_temp_folder

import gate
from belfy_env import FORWARD, IDLE, LEFT, RIGHT

pytestmark = pytest.mark.usefixtures(models_in_a_temp_folder.__name__)


class Careful(Steer):
    """Takes a few more steps than Steer but gets every room."""

    def predict(self, obs, deterministic=True):
        ahead, left, dist = obs[6], obs[7], obs[12] * 4
        if abs(left) > 0.1 or ahead < 0:
            return (LEFT if left >= 0 else RIGHT), None
        return (FORWARD if dist > 0.05 else IDLE), None


class Dawdling(Careful):
    """Same rooms as Careful, but stops to rest now and then, so every trip takes more steps."""

    calls = 0

    def predict(self, obs, deterministic=True):
        self.calls += 1
        return (IDLE, None) if self.calls % 10 == 0 else super().predict(obs)


class Drifting(Fake):
    """Each 1-step chunk of learning moves her on: okay, then better, then broken."""

    stages = (Steer, Careful, Idle)

    def __init__(self, stage=0, steps=1):
        self.stage = stage
        self.num_timesteps = steps
        self.brains = {}

    def learn(self, steps, reset_num_timesteps=True):
        assert not reset_num_timesteps
        self.stage += 1
        self.num_timesteps += steps

    def predict(self, obs, deterministic=True):
        brain = self.brains.setdefault(self.stage, self.stages[self.stage]())
        return brain.predict(obs)

    def save(self, path):
        path.write_text(str(self.stage))


def drifting(*stages):
    return type("Drifting", (Drifting,), {"stages": stages})


def test_the_gate_keeps_the_best_checkpoint_not_the_last(tmp_path, monkeypatch):
    graded = []
    real_exam = gate.exam

    def spy(model, lesson, **kwargs):
        graded.append((kwargs.get("first", 1000), model.stage))
        return real_exam(model, lesson, **kwargs)

    monkeypatch.setattr(gate, "RUNS", tmp_path)
    monkeypatch.setattr(gate, "LESSONS", [replace(EASY, train_steps=3)])
    monkeypatch.setattr(gate, "CHECK_EVERY", 1)
    monkeypatch.setattr(gate, "exam", spy)
    monkeypatch.setattr(gate, "load_model", lambda path: Drifting(int(path.read_text())))
    monkeypatch.setitem(sys.modules, "train", SimpleNamespace(train=lambda lesson, seed, steps, **k: Drifting((steps or lesson.train_steps) - 1, steps)))
    code = gate.main(["easy", "--seeds", "0", "--no-tb"])
    assert graded == [(2000, 0), (2000, 1), (2000, 2), (2100, 1), (1000, 1)]
    assert code == 0
    [line] = [l for l in map(json.loads, (tmp_path / "exams.jsonl").read_text().splitlines()) if "started" not in l]
    assert line["confirm"] == pytest.approx({"success": 100.0, "hits": 0.0, "steps": 68.61, "passed": True})
    assert line["kept_at"] == 2
    assert (gate.MODELS / "easy_seed0.zip").read_text() == "1"


def kept(monkeypatch, tmp_path, *stages):
    cls = drifting(*stages)
    monkeypatch.setattr(gate, "CHECK_EVERY", 1)
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: cls(steps=steps))
    monkeypatch.setattr(gate, "load_model", lambda path: cls(int(path.read_text())))
    model, at = gate.train_best(EASY, 0, len(stages), tmp_path / "keep.zip")
    return model.stage, at


def test_two_equal_chunks_keep_the_earlier_one(monkeypatch, tmp_path):
    assert kept(monkeypatch, tmp_path, Steer, Steer, Idle) == (0, 1)


def test_chunks_that_differ_only_in_steps_keep_the_one_with_fewer(monkeypatch, tmp_path):
    assert kept(monkeypatch, tmp_path, Dawdling, Careful) == (1, 2)


def test_the_gate_counts_the_steps_learning_really_took(monkeypatch, tmp_path):
    learned = []

    class RoundsUp(drifting(Dawdling, Careful, Idle)):
        """Learns in whole 2-step rollouts, the way SB3 rounds up."""

        def learn(self, steps, reset_num_timesteps=True):
            learned.append(steps)
            super().learn(0, reset_num_timesteps)
            self.num_timesteps += -(-steps // 2) * 2

    monkeypatch.setattr(gate, "CHECK_EVERY", 1)
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: RoundsUp(steps=2))
    monkeypatch.setattr(gate, "load_model", lambda path: RoundsUp(int(path.read_text())))
    model, at = gate.train_best(EASY, 0, 3, tmp_path / "keep.zip")
    assert len(learned) == 1
    assert at == model.num_timesteps == 4
