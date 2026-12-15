import json
from pathlib import Path
import subprocess

import numpy as np
import pytest
from gymnasium import spaces

import gate
from gate import changed_files, commit_sha, tree_hash
from belfy_env import FORWARD, IDLE, LEFT, LOOK, RIGHT, BlankRoomEnv
from lessons import Lesson

BASE = Lesson("base", n_boxes=0, train_steps=1, min_success=80.0, max_hits=1.0, max_steps=200)
HARD_BASE = Lesson("base", n_boxes=0, train_steps=1, min_success=99.0, max_hits=0.0, max_steps=1.0)
EASY = Lesson("easy", n_boxes=0, train_steps=1, min_success=80.0, max_hits=1.0, max_steps=200)
SHA = "abc1234"
TREE = "tree111"


def looks(n):
    return spaces.Box(-1.0, 1.0, shape=(n,), dtype=np.float32)


class Steer:
    """Turns toward the nest, flies at it, then coasts the last bit."""

    observation_space = looks(21)
    num_timesteps = 10**9

    def save(self, path):
        path.write_text("Steer")

    def predict(self, obs, deterministic=True):
        ahead, left, dist = obs[6], obs[7], obs[12] * 4
        if abs(left) > 0.1 or ahead < 0:
            return (LEFT if left >= 0 else RIGHT), None
        return (FORWARD if dist > 0.3 else IDLE), None


@pytest.fixture(autouse=True)
def a_clean_commit_in_a_temp_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(gate, "exams_path", lambda folder: gate.RUNS / "exams.jsonl")
    monkeypatch.setattr(gate, "MODELS", tmp_path / "models")
    monkeypatch.setattr(gate, "LESSONS", [EASY])
    monkeypatch.setattr(gate, "changed_files", lambda folder: [])
    monkeypatch.setattr(gate, "commit_sha", lambda folder: SHA)
    monkeypatch.setattr(gate, "tree_hash", lambda folder: TREE)
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: Steer())


def official(*seeds, lesson="easy"):
    return gate.main([lesson, "--seeds", *map(str, seeds), "--no-tb"])


def everything():
    return [json.loads(l) for l in (gate.RUNS / "exams.jsonl").read_text().splitlines()]


def lines():
    return [l for l in everything() if "started" not in l]


def no_training(*args, **kwargs):
    raise AssertionError("training started")


def test_unsaved_code_is_refused_before_any_training(monkeypatch):
    monkeypatch.setattr(gate, "changed_files", lambda folder: ["gate.py"])
    monkeypatch.setattr(gate, "train_model", no_training)
    with pytest.raises(SystemExit) as stop:
        official(0)
    assert "commit your changes first" in str(stop.value)


def test_unsaved_means_edited_or_new_files_under_the_python_folder_and_the_tree_ignores_other_folders(tmp_path):
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True, capture_output=True).stdout.decode().strip()
    git("init")
    (tmp_path / "python").mkdir()
    (tmp_path / "python" / "f.py").write_text("one")
    (tmp_path / "asset.txt").write_text("one")
    git("add", ".")
    git("commit", "-m", "x")
    folder = tmp_path / "python"
    tree = tree_hash(folder)
    assert tree == git("rev-parse", "HEAD:python") and commit_sha(folder) == git("rev-parse", "--short", "HEAD")
    (tmp_path / "asset.txt").write_text("two")
    assert changed_files(folder) == []
    (tmp_path / "python" / "new.py").write_text("untracked")
    assert len(changed_files(folder)) == 1
    (tmp_path / "python" / "new.py").unlink()
    (tmp_path / "python" / "f.py").write_text("two")
    assert len(changed_files(folder)) == 1
    git("commit", "-am", "y")
    assert tree_hash(folder) != tree


def test_two_commits_with_the_same_code_are_one_attempt(monkeypatch):
    official(0)
    monkeypatch.setattr(gate, "commit_sha", lambda folder: "readme-only-commit")
    monkeypatch.setattr(gate, "train_model", no_training)
    with pytest.raises(SystemExit) as stop:
        official(0)
    assert "seed 0" in str(stop.value)


def test_each_line_carries_its_attempt_id_the_clean_commit_and_its_retests(monkeypatch):
    monkeypatch.setattr(gate, "LESSONS", [BASE, EASY])
    assert official(0) == 0
    [line] = lines()
    assert (line["attempt_id"], line["commit"]) == (f"easy@{TREE}", SHA)
    [retest] = line["retests"]
    assert set(retest) == {"lesson", "success", "hits", "steps", "passed"}
    assert retest["lesson"] == "base" and retest["passed"] is True


def test_the_same_seed_twice_on_one_commit_is_refused_before_any_training(monkeypatch):
    official(0)
    monkeypatch.setattr(gate, "train_model", no_training)
    with pytest.raises(SystemExit) as stop:
        official(0, 1)
    assert "seed 0" in str(stop.value)
    assert len(lines()) == 1


def test_a_fourth_attempt_is_blocked_but_a_new_seed_on_an_old_attempt_is_not(monkeypatch):
    for tree in ("a1", "b2", "c3"):
        monkeypatch.setattr(gate, "tree_hash", lambda folder, tree=tree: tree)
        official(0)
    monkeypatch.setattr(gate, "tree_hash", lambda folder: "d4")
    monkeypatch.setattr(gate, "train_model", no_training)
    with pytest.raises(SystemExit) as stop:
        official(0)
    assert "BLOCKED: easy used its 3 official attempts" in str(stop.value)
    monkeypatch.setattr(gate, "tree_hash", lambda folder: "a1")
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: Steer())
    assert official(1) == 0


def test_three_single_seed_runs_on_one_commit_pass_the_rung(capsys):
    official(0)
    official(1)
    assert "RUNG PASSED" not in capsys.readouterr().out
    official(2)
    assert f"RUNG PASSED: easy attempt easy@{TREE}, set passed=True in lessons.py" in capsys.readouterr().out


def test_seeds_spread_over_two_commits_never_pass_the_rung(monkeypatch, capsys):
    official(0, 1)
    monkeypatch.setattr(gate, "tree_hash", lambda folder: "other")
    official(2)
    assert "RUNG PASSED" not in capsys.readouterr().out


def test_a_failed_retest_fails_the_seed_and_keeps_the_old_brain(monkeypatch):
    monkeypatch.setattr(gate, "LESSONS", [HARD_BASE, EASY])
    assert official(0) == 1
    [line] = lines()
    assert line["passed"] is False and line["retests"][0]["passed"] is False
    assert not (gate.MODELS / "easy_seed0.zip").exists()


def test_a_retest_runs_in_the_senses_of_the_lesson_being_graded(monkeypatch):
    seen = []

    class Spy(BlankRoomEnv):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            seen.append(self.senses)

    class Steer25(Steer):
        observation_space = looks(LOOK["v2"])

    monkeypatch.setattr(gate, "BlankRoomEnv", Spy)
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: Steer25())
    loose = Lesson("easy", n_boxes=0, train_steps=1, min_success=0, max_hits=9, max_steps=999, env_kwargs={"senses": "v2"})
    monkeypatch.setattr(gate, "LESSONS", [Lesson("base", 0, 1, 0, 9, 999), loose])
    official(0)
    assert seen == ["v2"] * 4


def test_a_run_that_dies_midway_still_uses_up_its_seed_and_never_counts_as_passed(monkeypatch, capsys):
    def dies(lesson, seed, steps):
        raise KeyboardInterrupt

    monkeypatch.setattr(gate, "train_model", dies)
    with pytest.raises(KeyboardInterrupt):
        official(0)
    [started] = everything()
    assert (started["started"], started["passed"], started["seed"], started["attempt_id"], started["commit"]) == (True, False, 0, f"easy@{TREE}", SHA)
    assert started["steps"] == EASY.train_steps
    monkeypatch.setattr(gate, "train_model", no_training)
    with pytest.raises(SystemExit) as stop:
        official(0)
    assert "seed 0" in str(stop.value)
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: Steer())
    official(1)
    official(2)
    assert "RUNG PASSED" not in capsys.readouterr().out


def test_the_record_is_written_before_the_new_brain_is_swapped_in(monkeypatch):
    seen = []
    real = Path.replace

    def spy(self, target):
        seen.append(len(lines()))
        return real(self, target)

    monkeypatch.setattr(Path, "replace", spy)
    official(0)
    assert seen == [1]


def test_old_lines_without_an_attempt_id_do_not_count(monkeypatch):
    gate.RUNS.mkdir(parents=True)
    old = {"lesson": "easy", "seed": 0, "commit": "old", "success": 100.0, "hits": 0.0, "steps": 10.0, "passed": True, "why": ""}
    (gate.RUNS / "exams.jsonl").write_text(json.dumps(old) + "\n")
    for tree in ("a1", "b2", "c3"):
        monkeypatch.setattr(gate, "tree_hash", lambda folder, tree=tree: tree)
        assert official(0) == 0
    monkeypatch.setattr(gate, "tree_hash", lambda folder: "d4")
    with pytest.raises(SystemExit) as stop:
        official(0)
    assert "BLOCKED" in str(stop.value)
