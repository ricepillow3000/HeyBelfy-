"""train.py from the command line: what each kind of argument trains."""
import runpy
import sys
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import pytest

import gate
import lessons
from lessons import LESSONS

TRAIN = Path(__file__).resolve().parent.parent / "train.py"
LOADED = []


def run_cli(monkeypatch, *args):
    """Run train.py as a script with a fake PPO; return (log folder name, steps) it learned."""
    seen = {}

    class FakePPO:
        def __init__(self, policy, env, **kw):
            pass

        @classmethod
        def load(cls, path, env, **kw):
            LOADED.append((Path(path).name, kw))
            return cls(None, env)

        def set_logger(self, logger):
            pass

        def learn(self, steps, **kw):
            seen["steps"] = steps

        def save(self, path):
            pass

    def fake_configure(folder, formats):
        seen["log"] = Path(folder).name

    fakes = {
        "stable_baselines3": {"PPO": FakePPO},
        "stable_baselines3.common": {},
        "stable_baselines3.common.env_util": {"make_vec_env": lambda *a, **k: object()},
        "stable_baselines3.common.logger": {"configure": fake_configure},
        "stable_baselines3.common.vec_env": {"VecFrameStack": lambda env, n_stack: env},
        "torch": {"set_num_threads": lambda n: None},
    }
    for name, parts in fakes.items():
        module = ModuleType(name)
        module.__dict__.update(parts)
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setattr(sys, "argv", ["train.py", *args])
    runpy.run_path(str(TRAIN), run_name="__main__")
    return seen["log"], seen["steps"]


@pytest.mark.parametrize("count, steps", [("12345", 12345), ("12_345", 12345)])
def test_a_lone_number_is_the_step_count(monkeypatch, count, steps):
    assert run_cli(monkeypatch, count) == ("dodge_boxes_seed0", steps)


def test_a_lesson_and_steps_still_work(monkeypatch):
    assert run_cli(monkeypatch, "find_bed", "5000") == ("find_bed_seed0", 5000)


@pytest.mark.parametrize("args", [["find-bed"], ["find_bed", "0"], ["-5"], ["²"]])
def test_a_bad_argument_names_the_real_lessons(monkeypatch, args):
    with pytest.raises(SystemExit) as stop:
        run_cli(monkeypatch, *args)
    for lesson in LESSONS:
        assert lesson.name in str(stop.value)


def test_a_lesson_after_an_unpassed_one_is_refused_before_any_training(monkeypatch):
    LOADED.clear()
    with pytest.raises(SystemExit) as stop:
        run_cli(monkeypatch, "many_rooms")
    assert "pass gentle_flying first: python gate.py gentle_flying --seeds 0 1 2" in str(stop.value)
    assert not LOADED


def test_a_lesson_that_starts_from_a_missing_brain_is_refused_and_one_that_has_it_uses_its_own_ent_coef(monkeypatch, tmp_path):
    monkeypatch.setattr(gate, "MODELS", tmp_path)
    monkeypatch.setattr(lessons, "LESSONS", [*LESSONS[:2], replace(LESSONS[2], passed=True), LESSONS[3]])
    LOADED.clear()
    with pytest.raises(SystemExit) as stop:
        run_cli(monkeypatch, "many_rooms", "5000")
    assert "gentle_flying_seed0.zip" in str(stop.value) and ".zip.zip" not in str(stop.value)
    assert not LOADED
    (tmp_path / "gentle_flying_seed0.zip").write_bytes(b"a brain")
    assert run_cli(monkeypatch, "many_rooms", "5000") == ("many_rooms_seed0", 5000)
    assert LOADED == [("gentle_flying_seed0.zip", {"device": "cpu", "ent_coef": LESSONS[3].ent_coef})]


def test_training_uses_one_cpu_thread_so_the_tiny_brain_is_not_slowed_down(monkeypatch):
    torch = pytest.importorskip("torch", reason="CI has no training library")
    pytest.importorskip("stable_baselines3", reason="CI has no training library")
    torch.set_num_threads(2)
    monkeypatch.delitem(sys.modules, "train", raising=False)
    import train
    assert train.torch.get_num_threads() == 1, f"torch uses {train.torch.get_num_threads()} threads: a tiny MLP trained 11x slower (121 vs 1404 fps) when its threads fought the PC's other work"


def test_a_check_that_says_stop_ends_real_training_early(tmp_path, monkeypatch):
    pytest.importorskip("stable_baselines3", reason="CI has no stable_baselines3, so no real training")
    import train

    assert train.CHECK_EVERY == 500_000, f"CHECK_EVERY is {train.CHECK_EVERY}. the spec says training is checked every 500_000 steps"
    monkeypatch.setattr(train, "CHECK_EVERY", 2048)
    seen = []
    model = train.train(LESSONS[0], steps=20_000, verbose=0, log_dir=tmp_path, check=lambda m: seen.append(m.num_timesteps) or len(seen) < 2)
    assert seen == [2048, 4096] and model.num_timesteps == 4096, (
        f"checks ran at {seen}, training stopped at {model.num_timesteps}. train(check=...) must run check(model) every "
        "CHECK_EVERY steps with SB3's EveryNTimesteps and stop the moment it returns False")
