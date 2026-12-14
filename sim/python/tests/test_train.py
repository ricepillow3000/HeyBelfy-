"""train.py from the command line: what each kind of argument trains."""
import runpy
import sys
from pathlib import Path

import pytest
import stable_baselines3
import stable_baselines3.common.env_util as env_util
import stable_baselines3.common.logger as sb3_logger

from lessons import LESSONS

TRAIN = Path(__file__).resolve().parent.parent / "train.py"


def run_cli(monkeypatch, *args):
    """Run train.py as a script with a fake PPO; return (log folder name, steps) it learned."""
    seen = {}

    class FakePPO:
        def __init__(self, policy, env, **kw):
            pass

        def set_logger(self, logger):
            pass

        def learn(self, steps):
            seen["steps"] = steps

        def save(self, path):
            pass

    def fake_configure(folder, formats):
        seen["log"] = Path(folder).name

    monkeypatch.setattr(stable_baselines3, "PPO", FakePPO)
    monkeypatch.setattr(env_util, "make_vec_env", lambda *a, **k: object())
    monkeypatch.setattr(sb3_logger, "configure", fake_configure)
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
