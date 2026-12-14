import pathlib

from stable_baselines3 import PPO

import homes
from fly_log import fly

BRAIN = pathlib.Path(__file__).resolve().parents[2] / "runs" / "film" / "brain" / "find_bed_seed0.zip"


def test_the_real_brain_lands_in_a_furnished_home_and_counts_its_bumps():
    assert BRAIN.exists(), f"put the saved brain at {BRAIN}"
    log = fly(PPO.load(BRAIN, device="cpu"), homes.make_home(2086, 5))
    assert log["landed"] and log["bumps"] > 0
    assert log["bumps"] == sum(s[3] for s in log["steps"])
