"""A run that was killed and started again with resume=True ends with the same brain as a run nobody killed."""
import dataclasses
import os
import runpy
import shutil
import subprocess
import sys
from contextlib import closing, contextmanager
from pathlib import Path

import pytest

import gate as gate_module
from lessons import LESSONS

torch = pytest.importorskip("torch", reason="CI has no training library")
PPO = pytest.importorskip("stable_baselines3", reason="CI has no training library").PPO
train_module = pytest.importorskip("train", reason="CI has no training library")

STEPS, EVERY = 9000, 3000
LESSONS_TO_TRY = [LESSONS[0], LESSONS[2]]


@pytest.fixture(scope="module", autouse=True)
def a_starting_brain_in_a_temp_folder(tmp_path_factory):
    models = tmp_path_factory.mktemp("models")
    brain = train_module.train(LESSONS[1], 0, 1, verbose=0, log_dir=models)
    brain.save(models / f"{LESSONS[2].start_from}_seed0.zip")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(train_module, "MODELS", models)
        yield


def same(a, b):
    if torch.is_tensor(a):
        return torch.equal(a, b)
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(map(same, a, b))
    return a == b


def assert_same_brain(a, b):
    assert a.num_timesteps == b.num_timesteps
    assert same(a.policy.state_dict(), b.policy.state_dict())
    assert same(a.policy.optimizer.state_dict(), b.policy.optimizer.state_dict())


def run(folder, lesson=LESSONS[0], steps=STEPS, seed=0, **kw):
    return train_module.train(lesson, seed, steps, verbose=0, log_dir=folder, save_every=EVERY, **kw)


@contextmanager
def counting_updates(die_on=None):
    calls, real = [], PPO.train

    def train_then_die(self):
        calls.append(1)
        if len(calls) == die_on:
            raise KeyboardInterrupt
        real(self)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(PPO, "train", train_then_die)
        yield calls


def kill_on_update(number, folder, lesson=LESSONS[0], steps=STEPS):
    with counting_updates(number), pytest.raises(KeyboardInterrupt):
        run(folder, lesson, steps)


@pytest.fixture(scope="module")
def straight(tmp_path_factory):
    seen = {}

    def get(lesson=LESSONS[0], steps=STEPS):
        if (lesson.name, steps) not in seen:
            seen[lesson.name, steps] = run(tmp_path_factory.mktemp("straight"), lesson, steps)
        return seen[lesson.name, steps]

    return get


@pytest.mark.parametrize("number", [3, 5])
@pytest.mark.parametrize("lesson", LESSONS_TO_TRY, ids=lambda l: l.name)
def test_a_killed_run_resumes_to_the_exact_same_brain(tmp_path, straight, lesson, number):
    kill_on_update(number, tmp_path, lesson)
    assert_same_brain(straight(lesson), run(tmp_path, lesson, resume=True))


def test_a_save_cut_in_half_still_resumes_to_the_exact_same_brain(monkeypatch, tmp_path, straight):
    real, saves = os.replace, []

    def replace_then_die(src, dst):
        if Path(dst).name == "resume.pkl":
            saves.append(1)
            if len(saves) == 2:
                raise KeyboardInterrupt
        real(src, dst)

    monkeypatch.setattr(os, "replace", replace_then_die)
    with pytest.raises(KeyboardInterrupt):
        run(tmp_path)
    monkeypatch.undo()
    assert_same_brain(straight(), run(tmp_path, resume=True))


def test_each_checkpoint_is_flushed_to_disk_before_it_replaces_the_old_one(monkeypatch, tmp_path):
    tmp = tmp_path / "resume.pkl.tmp"
    real_fsync, real_replace, events = os.fsync, os.replace, []

    def fsync(fd):
        if tmp.exists() and os.path.samestat(os.fstat(fd), tmp.stat()):
            events.append(("fsync", os.fstat(fd).st_size))
        real_fsync(fd)

    def replace(src, dst):
        real_replace(src, dst)
        if Path(dst).name == "resume.pkl":
            events.append(("replace", Path(dst).stat().st_size))

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(os, "replace", replace)
    run(tmp_path)
    kinds = [kind for kind, _ in events]
    assert kinds and kinds == ["fsync", "replace"] * (len(kinds) // 2)
    assert [size for _, size in events[0::2]] == [size for _, size in events[1::2]]


def test_no_lesson_trains_with_a_schedule(straight):
    for lesson in LESSONS:
        assert not any(callable(value) for value in vars(lesson).values())
    for lesson in LESSONS_TO_TRY:
        model = straight(lesson)
        for schedule in (model.lr_schedule, model.clip_range):
            assert schedule(1.0) == schedule(0.3)


def test_without_resume_an_old_checkpoint_is_ignored(tmp_path, straight):
    kill_on_update(3, tmp_path)
    with counting_updates() as updates:
        brain = run(tmp_path)
    assert len(updates) == 5
    assert_same_brain(straight(), brain)


def test_the_last_chunk_is_cut_to_the_step_target(straight):
    assert straight().num_timesteps == 5 * 2048


def test_a_normal_finish_saves_the_brain_and_leaves_no_checkpoint(monkeypatch, tmp_path, straight):
    monkeypatch.setattr(train_module, "MODELS", tmp_path / "models")
    train_module.finish(run(tmp_path), tmp_path)
    assert not list(tmp_path.glob("resume*"))
    assert (tmp_path / "models" / "belfy_ppo.zip").exists()


def test_finish_without_a_folder_keeps_the_checkpoint(monkeypatch, tmp_path, straight):
    monkeypatch.setattr(train_module, "MODELS", tmp_path / "models")
    monkeypatch.chdir(tmp_path)
    kill_on_update(3, tmp_path)
    before = (tmp_path / "resume.pkl").read_bytes()
    train_module.finish(straight())
    assert (tmp_path / "resume.pkl").read_bytes() == before
    assert (tmp_path / "models" / "belfy_ppo.zip").exists()


def test_a_failed_final_save_keeps_the_checkpoint(monkeypatch, tmp_path, straight):
    monkeypatch.setattr(train_module, "MODELS", tmp_path / "models")
    model = run(tmp_path)

    def cannot_save(self, *args, **kw):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(PPO, "save", cannot_save)
        with pytest.raises(OSError):
            train_module.finish(model, tmp_path)
    assert (tmp_path / "resume.pkl").exists()
    assert_same_brain(straight(), run(tmp_path, resume=True))


@pytest.mark.parametrize("other", [
    {"lesson": dataclasses.replace(LESSONS[0], ent_coef=0.01)},
    {"seed": 1},
    {"steps": 2 * 2048},
], ids=["lesson", "seed", "steps"])
def test_a_checkpoint_for_another_run_is_refused_and_kept(tmp_path, other):
    kill_on_update(3, tmp_path)
    before = (tmp_path / "resume.pkl").read_bytes()
    with pytest.raises(SystemExit) as why:
        run(tmp_path, resume=True, **other)
    message = str(why.value)
    assert LESSONS[0].name in message and "seed 0" in message and str(STEPS) in message
    assert "--resume" in message and "resume.pkl" in message
    assert (tmp_path / "resume.pkl").read_bytes() == before


def test_the_command_line_saves_only_with_resume_and_drops_the_checkpoint_when_done(monkeypatch, tmp_path):
    source = (Path(train_module.__file__)).read_text(encoding="utf-8")
    assert source.count("SAVE_EVERY = 200_000") == 1
    script = tmp_path / "sim" / "python" / "train.py"
    script.parent.mkdir(parents=True)
    script.write_text(source.replace("SAVE_EVERY = 200_000", "SAVE_EVERY = 2048"), encoding="utf-8")
    monkeypatch.setattr(gate_module, "MODELS", tmp_path / "models")
    saves, real = [], os.replace
    monkeypatch.setattr(os, "replace", lambda src, dst: (saves.append(Path(dst).name), real(src, dst)))
    folder = tmp_path / "sim" / "runs" / f"{LESSONS[0].name}_seed0"

    def cli(*flags):
        monkeypatch.setattr(sys, "argv", ["train.py", LESSONS[0].name, "4096", *flags])
        runpy.run_path(str(script), run_name="__main__")

    cli()
    assert saves == [] and not list(folder.glob("resume*"))
    (tmp_path / "models" / "belfy_ppo.zip").unlink()
    cli("--resume")
    assert saves == ["resume.pkl"] and not list(folder.glob("resume*"))
    assert (tmp_path / "models" / "belfy_ppo.zip").exists()


def test_a_checkpoint_that_is_used_says_so(tmp_path, capsys):
    kill_on_update(3, tmp_path)
    run(tmp_path, resume=True)
    assert "resuming" in capsys.readouterr().out


def test_saving_along_the_way_does_not_change_the_brain(tmp_path, straight):
    assert_same_brain(straight(), train_module.train(LESSONS[0], 0, STEPS, verbose=0, log_dir=tmp_path))


def test_a_refused_run_changes_no_file(monkeypatch, tmp_path):
    script = tmp_path / "sim" / "python" / "train.py"
    folder, models = tmp_path / "sim" / "runs" / f"{LESSONS[0].name}_seed0", tmp_path / "models"
    for made in (script.parent, folder, models):
        made.mkdir(parents=True)
    shutil.copy(train_module.__file__, script)
    monkeypatch.setattr(gate_module, "MODELS", models)
    monkeypatch.setattr(sys, "argv", ["train.py", LESSONS[0].name, "2048", "--resume"])
    files = [folder / "resume.pkl", folder / "resume.pkl.tmp", folder / "progress.csv", models / "belfy_ppo.zip"]
    for file in files:
        file.write_text(file.name)
    with closing(train_module.only_run(folder)), pytest.raises(SystemExit, match="already training"):
        runpy.run_path(str(script), run_name="__main__")
    assert [file.read_text() for file in files] == [file.name for file in files]


def test_a_second_run_of_a_lesson_is_refused_until_the_first_one_is_gone(tmp_path):
    code = tmp_path / "sim" / "python"
    shutil.copytree(Path(train_module.__file__).parent, code, ignore=shutil.ignore_patterns("tests", "__pycache__"))

    def cli(steps):
        return [sys.executable, "-u", str(code / "train.py"), LESSONS[0].name, str(steps), "--resume"]

    with subprocess.Popen(cli(10**9), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as first:
        try:
            assert any("total_timesteps" in line for line in first.stdout), "the first run stopped before it trained"
            second = subprocess.run(cli(2048), check=False, capture_output=True, text=True, timeout=90)
            assert first.poll() is None
        finally:
            first.kill()
    assert second.returncode == 1 and "already training" in second.stderr and LESSONS[0].name in second.stderr, second.stderr
    assert not (tmp_path / "sim" / "models" / "belfy_ppo.zip").exists()
    again = subprocess.run(cli(2048), check=False, capture_output=True, text=True, timeout=90)
    assert again.returncode == 0, again.stderr
