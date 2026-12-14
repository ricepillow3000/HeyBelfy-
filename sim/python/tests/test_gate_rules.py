import subprocess

import pytest

import gate
from gate import changed_files, exams_path
from test_gate_honesty import EASY, Steer, no_training, official, everything


@pytest.fixture(autouse=True)
def nothing_touches_the_real_log(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(gate, "MODELS", tmp_path / "models")
    monkeypatch.setattr(gate, "LESSONS", [EASY])
    monkeypatch.setattr(gate, "exams_path", lambda folder: gate.RUNS / "exams.jsonl")
    monkeypatch.setattr(gate, "changed_files", lambda folder: [])
    monkeypatch.setattr(gate, "commit_sha", lambda folder: "abc1234")
    monkeypatch.setattr(gate, "tree_hash", lambda folder: "tree111")
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: Steer())


def test_two_gates_at_once_never_run_the_same_seed_twice(monkeypatch):
    refused = []

    def trains_while_the_other_gate_starts(lesson, seed, steps):
        if seed == 0:
            with pytest.raises(SystemExit) as stop:
                official(1)
            refused.append(str(stop.value))
        return Steer()

    monkeypatch.setattr(gate, "train_model", trains_while_the_other_gate_starts)
    official(0, 1)
    assert "seed 1" in refused[0]
    assert sorted(l["seed"] for l in everything()) == [0, 0, 1, 1]


def repo(path):
    git = lambda *a, cwd=path: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True).stdout.decode().strip()
    path.mkdir()
    git("init")
    (path / "sim" / "python").mkdir(parents=True)
    (path / "sim" / "python" / "f.py").write_text("one")
    git("add", ".")
    git("commit", "-m", "x")
    return git


@pytest.mark.parametrize("seeds", [(0, 0, 7), (7,), (0, 0), (1, 2, 3), (-1,)])
def test_seeds_must_be_0_1_or_2_each_once_before_anything_runs(seeds, monkeypatch):
    monkeypatch.setattr(gate, "train_model", no_training)
    with pytest.raises(SystemExit) as stop:
        gate.main(["easy", "--seeds", *map(str, seeds), "--no-tb"])
    assert "seeds must be 0, 1 or 2, each once" in str(stop.value)


def test_every_worktree_of_a_repo_shares_one_exam_log(tmp_path):
    git = repo(tmp_path / "main")
    git("worktree", "add", str(tmp_path / "other"), "-b", "other", cwd=tmp_path / "main")
    here = exams_path(tmp_path / "main" / "sim" / "python")
    there = exams_path(tmp_path / "other" / "sim" / "python")
    assert here.resolve() == there.resolve() == (tmp_path / "main" / "sim" / "runs" / "exams.jsonl").resolve()


def test_a_new_file_counts_even_when_git_is_set_to_hide_untracked_files(tmp_path):
    git = repo(tmp_path / "main")
    git("config", "status.showUntrackedFiles", "no")
    folder = tmp_path / "main" / "sim" / "python"
    (folder / "new.py").write_text("two")
    assert len(changed_files(folder)) == 1
