import json
import subprocess

import pytest

import gate
from belfy_env import FORWARD, IDLE, LEFT, MAX_STEPS, RIGHT
from lessons import LESSONS, Lesson

EASY = Lesson("easy", n_boxes=0, train_steps=1, min_success=80.0, max_hits=1.0, max_steps=200)


class Idle:
    def predict(self, obs, deterministic=True):
        return IDLE, None


class Steer:
    """Turns toward the nest, flies at it, then coasts the last bit."""

    def predict(self, obs, deterministic=True):
        ahead, left, dist = obs[6], obs[7], obs[12] * 4
        if abs(left) > 0.1 or ahead < 0:
            return (LEFT if left >= 0 else RIGHT), None
        return (FORWARD if dist > 0.6 else IDLE), None


def test_lessons_start_with_the_two_she_passed():
    assert [(l.name, l.n_boxes) for l in LESSONS[:2]] == [("find_bed", 0), ("dodge_boxes", 3)]
    assert LESSONS[2].name == "gentle_flying" and not LESSONS[2].passed


def test_idle_fails_find_bed_and_says_why():
    result = gate.exam(Idle(), LESSONS[0], rooms=10)
    assert not result.passed
    assert "success" in result.why and "find_bed" not in result.why


def test_steering_at_the_nest_passes_a_level_1_gate():
    result = gate.exam(Steer(), EASY)
    assert result.passed, result


def test_result_fields_for_a_model_that_never_moves():
    result = gate.exam(Idle(), EASY, rooms=5)
    assert (result.success, result.hits, result.steps, result.why != "") == (0.0, 0.0, MAX_STEPS, True)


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
    lines = [json.loads(l) for l in (tmp_path / "exams.jsonl").read_text().splitlines()]
    assert [l["seed"] for l in lines] == [0, 1]
    assert set(lines[0]) == {"date", "lesson", "seed", "commit", "success", "hits", "steps", "passed", "why"}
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
    assert len((tmp_path / "exams.jsonl").read_text().splitlines()) == 1
    assert (tmp_path / "find_bed_seed0" / "progress.csv").exists()


def test_each_seed_keeps_its_own_training_log(tmp_path, monkeypatch):
    pytest.importorskip("stable_baselines3", reason="CI has no stable_baselines3, so no real training")
    monkeypatch.setattr(gate, "RUNS", tmp_path)
    gate.main(["find_bed", "--seeds", "0", "1", "--steps", "512", "--no-tb"])
    assert sorted(p.name for p in tmp_path.glob("find_bed_seed*")) == ["find_bed_seed0", "find_bed_seed1"]


def test_a_commit_with_unsaved_changes_is_labeled_dirty(tmp_path):
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init")
    (tmp_path / "f.txt").write_text("one")
    git("add", "f.txt")
    git("commit", "-m", "x")
    clean = gate.commit_label(tmp_path)
    (tmp_path / "f.txt").write_text("two")
    assert gate.commit_label(tmp_path) == clean + "-dirty" and not clean.endswith("-dirty")
