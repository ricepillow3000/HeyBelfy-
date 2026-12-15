import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from gymnasium import spaces

import gate
from belfy_env import FORWARD, IDLE, LEFT, RIGHT
from lessons import LESSONS, Lesson

EASY = Lesson("easy", n_boxes=0, train_steps=1, min_success=80.0, max_hits=1.0, max_steps=200)


@pytest.fixture(autouse=True)
def models_in_a_temp_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "MODELS", tmp_path / "models")
    monkeypatch.setattr(gate, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(gate, "exams_path", lambda folder: gate.RUNS / "exams.jsonl")
    monkeypatch.setattr(gate, "changed_files", lambda folder: [])
    monkeypatch.setattr(gate, "commit_sha", lambda folder: "abc1234")
    monkeypatch.setattr(gate, "tree_hash", lambda folder: "tree111")


class Fake:
    observation_space = spaces.Box(-1.0, 1.0, shape=(31,), dtype=np.float32)
    num_timesteps = 10**9

    def save(self, path):
        path = Path(path)
        (path if path.suffix else path.with_suffix(".zip")).write_text(type(self).__name__)


class Idle(Fake):
    def predict(self, obs, deterministic=True):
        return IDLE, None


class Steer(Fake):
    """Turns toward the nest, flies at it, then coasts the last bit."""

    def predict(self, obs, deterministic=True):
        ahead, left, dist = obs[6], obs[7], obs[12] * 4
        if abs(left) > 0.1 or ahead < 0:
            return (LEFT if left >= 0 else RIGHT), None
        return (FORWARD if dist > 0.3 else IDLE), None


def test_the_three_lessons_come_in_order():
    assert [(l.name, l.n_boxes) for l in LESSONS[:2]] == [("find_bed", 0), ("dodge_boxes", 3)]
    assert LESSONS[2].name == "gentle_flying"


def test_idle_fails_find_bed_and_says_why():
    result = gate.exam(Idle(), LESSONS[0], rooms=10)
    assert not result.passed
    assert "success" in result.why and "find_bed" not in result.why


def test_steering_at_the_nest_passes_a_level_1_gate():
    result = gate.exam(Steer(), EASY)
    assert result.passed, result


def test_result_fields_for_a_model_that_never_moves():
    result = gate.exam(Idle(), EASY, rooms=5)
    assert (result.success, result.hits, result.why != "") == (0.0, 0.0, True)
    assert result.steps == 667


@pytest.mark.parametrize("field,limit,ok,bad", [
    ("success", "min_success", 90.0, 89.9),
    ("hits", "max_hits", 0.2, 0.21),
    ("steps", "max_steps", 120.0, 120.1),
])
def test_every_threshold_is_exact_at_the_boundary(field, limit, ok, bad):
    lesson = Lesson("x", n_boxes=0, train_steps=1, min_success=90.0, max_hits=0.2, max_steps=120.0)
    good = {"success": 100.0, "hits": 0.0, "steps": 50.0}
    assert gate.judge(lesson, **{**good, field: ok}) == ""
    why = gate.judge(lesson, **{**good, field: bad})
    assert field in why and str(getattr(lesson, limit)) in why


def test_exam_uses_the_same_unseen_rooms_every_time():
    assert gate.exam(Steer(), EASY, rooms=5) == gate.exam(Steer(), EASY, rooms=5)


def test_cli_writes_one_json_line_per_seed_and_exits_0_on_pass(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    monkeypatch.setattr(gate, "LESSONS", [EASY])
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: Steer())
    assert gate.main(["easy", "--seeds", "0", "1", "--no-tb"]) == 0
    lines = [l for l in map(json.loads, (tmp_path / "exams.jsonl").read_text().splitlines()) if "started" not in l]
    assert [l["seed"] for l in lines] == [0, 1]
    assert set(lines[0]) == {"date", "lesson", "seed", "commit", "attempt_id", "success", "hits", "steps", "passed", "why", "confirm", "kept_at", "retests"}
    assert lines[0]["lesson"] == "easy" and lines[0]["passed"] is True
    assert "PASS" in capsys.readouterr().out


def test_cli_fails_if_one_seed_fails(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    monkeypatch.setattr(gate, "LESSONS", [EASY])
    models = iter([Steer(), Idle()])
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: next(models))
    assert gate.main(["easy", "--seeds", "0", "1", "--no-tb"]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_a_barely_trained_brain_fails_for_real(tmp_path, monkeypatch):
    pytest.importorskip("stable_baselines3", reason="CI has no stable_baselines3, so no real training")
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    assert gate.main(["find_bed", "--seeds", "0", "--steps", "512", "--no-tb"]) == 1
    assert sorted(p.name for p in (tmp_path / "models").iterdir()) == ["find_bed_seed0_try.zip"], "a brain that failed never becomes the real zip"
    assert [("started" in l) for l in map(json.loads, (tmp_path / "exams.jsonl").read_text().splitlines())] == [True, False]
    assert (tmp_path / "find_bed_seed0" / "progress.csv").exists()


def test_each_seed_keeps_its_own_training_log(tmp_path, monkeypatch):
    pytest.importorskip("stable_baselines3", reason="CI has no stable_baselines3, so no real training")
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    gate.main(["find_bed", "--seeds", "0", "1", "--steps", "512", "--no-tb"])
    assert sorted(p.name for p in tmp_path.glob("find_bed_seed*")) == ["find_bed_seed0", "find_bed_seed1"]


def run_with_a_fake_trainer(tmp_path, monkeypatch, brain):
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    monkeypatch.setattr(gate, "LESSONS", [EASY])
    monkeypatch.setitem(sys.modules, "train", SimpleNamespace(train=lambda *a, **k: brain))
    gate.MODELS.mkdir()
    (gate.MODELS / "easy_seed0.zip").write_bytes(b"a brain that passed before")
    return gate.main(["easy", "--seeds", "0", "--no-tb"])


def test_a_failed_exam_leaves_the_old_brain_byte_for_byte(tmp_path, monkeypatch):
    assert run_with_a_fake_trainer(tmp_path, monkeypatch, Idle()) == 1
    assert (gate.MODELS / "easy_seed0.zip").read_bytes() == b"a brain that passed before"
    [failed_try] = [p for p in gate.MODELS.iterdir() if p.name != "easy_seed0.zip"]
    assert failed_try.read_text() == "Idle", "the failed try waits beside it for a look"
    real_spot = Path(gate.__file__).resolve().parents[1] / "models" / failed_try.name
    assert subprocess.run(["git", "check-ignore", "-q", str(real_spot)], cwd=real_spot.parents[1]).returncode == 0, "git must ignore a failed try so it never gets committed"


def test_a_passed_exam_swaps_the_new_brain_in(tmp_path, monkeypatch):
    assert run_with_a_fake_trainer(tmp_path, monkeypatch, Steer()) == 0
    assert (gate.MODELS / "easy_seed0.zip").read_text() == "Steer"
    assert sorted(p.name for p in gate.MODELS.iterdir()) == ["easy_seed0.zip"], "no temp file left behind"


def test_gentle_flying_has_the_recipe_and_the_same_hard_gate():
    flying = LESSONS[2]
    assert (flying.min_success, flying.max_hits, flying.max_steps) == (98.0, 0.20, 120.0)
    assert flying.stack == 4 and flying.env_kwargs["path_progress"] and flying.env_kwargs["zone_k"] > 0
    assert all(l.stack == 1 and l.env_kwargs == {"senses": "v2"} and l.ent_coef == 0.0 for l in LESSONS[:1]), "find_bed trains the way it did, only with the real robot senses"


class Spy:
    observation_space = spaces.Box(-1.0, 1.0, shape=(84,), dtype=np.float32)

    def __init__(self):
        self.seen = []

    def predict(self, obs, deterministic=True):
        self.seen.append(np.array(obs))
        return IDLE, None


def test_the_exam_shows_a_stack_brain_its_last_four_looks_oldest_first():
    spy = Spy()
    gate.exam(spy, Lesson("s", n_boxes=0, train_steps=1, min_success=0, max_hits=9, max_steps=999, stack=4), rooms=1)
    first, second = spy.seen[:2]
    assert first.shape == (84,) and not first[:63].any() and first[63:].any(), "a new trip starts with three empty looks"
    assert np.array_equal(second[42:63], first[63:]) and not second[:42].any(), "each step slides the looks over by one"


def test_how_many_looks_a_model_sees_comes_from_its_input_size():
    from gymnasium import spaces

    class Sized:
        def __init__(self, n):
            self.observation_space = spaces.Box(-1.0, 1.0, shape=(n,), dtype=np.float32)

    assert (gate.stack_of(Sized(21)), gate.stack_of(Sized(84))) == (1, 4)


def no_training(*args, **kwargs):
    raise AssertionError("training started")


def test_a_lesson_after_an_unpassed_one_is_refused_before_any_training(monkeypatch):
    monkeypatch.setattr(gate, "train_model", no_training)
    with pytest.raises(SystemExit) as stop:
        gate.main(["many_rooms", "--seeds", "0", "--no-tb"])
    assert "pass gentle_flying first: python gate.py gentle_flying --seeds 0 1 2" in str(stop.value)


def test_the_first_lesson_and_the_one_after_a_passed_lesson_are_allowed(tmp_path, monkeypatch):
    ran = []
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    monkeypatch.setattr(gate, "LESSONS", [LESSONS[0], replace(LESSONS[1], passed=True), replace(LESSONS[2], start_from="")])
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: ran.append(lesson.name) or Idle())
    for name in ("find_bed", "gentle_flying"):
        gate.main([name, "--seeds", "0", "--steps", "1", "--no-tb"])
    assert ran == ["find_bed", "gentle_flying"]


def test_a_lesson_that_starts_from_a_brain_that_is_not_there_is_refused_before_any_training(monkeypatch):
    child = Lesson("child", n_boxes=0, train_steps=1, min_success=80.0, max_hits=1.0, max_steps=200, start_from="easy")
    monkeypatch.setattr(gate, "LESSONS", [EASY, child])
    monkeypatch.setattr(gate, "train_model", no_training)
    gate.MODELS.mkdir()
    (gate.MODELS / "easy_seed0.zip").write_bytes(b"seed 0 is there")
    with pytest.raises(SystemExit) as stop:
        gate.main(["child", "--seeds", "0", "1", "--no-tb"])
    message = str(stop.value)
    assert "easy_seed1.zip" in message and "easy_seed0.zip" not in message and ".zip.zip" not in message
    assert "python gate.py easy" in message


def test_a_lesson_that_starts_from_a_brain_trains_when_every_seed_has_one(tmp_path, monkeypatch):
    child = Lesson("child", n_boxes=0, train_steps=1, min_success=80.0, max_hits=1.0, max_steps=200, start_from="easy")
    ran = []
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    monkeypatch.setattr(gate, "LESSONS", [EASY, child])
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: ran.append(seed) or Steer())
    gate.MODELS.mkdir()
    for seed in (0, 1):
        (gate.MODELS / f"easy_seed{seed}.zip").write_bytes(b"a brain")
    assert gate.main(["child", "--seeds", "0", "1", "--no-tb"]) == 0
    assert ran == [0, 1]


def test_only_find_bed_and_dodge_boxes_have_passed_on_the_new_body():
    assert [l.passed for l in LESSONS[:3]] == [True, True, False], "find_bed passed 3/3 on 93c9b95 (attempt find_bed@87c1e0aabb8d5a109b4ef81ff457eed44838b7d8) and dodge_boxes passed 3/3 on its official attempt; the rest still need their own pass on the new body"
