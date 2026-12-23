import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

from drafts import go_home
from real_body import RealBodyEnv, pool

BODY36 = str(HERE / "draft_runs" / "body36.json")


class Headwind(RealBodyEnv):
    def reset(self, seed=None, options=None):
        out = super().reset(seed=seed, options=options)
        away = self.pos - self.goal
        self.draft = (0.2, float(np.arctan2(away[1], away[0])), np.full(2, np.inf), np.zeros(2))
        return out


def test_the_pilot_lands_her_on_her_charger_in_still_air_without_a_hard_hit():
    home = pool([10_200], [0])[0]
    landed, hits, took = go_home(home, False, {"body_path": BODY36})
    assert landed == 1.0 and hits == 0 and took < 600


def test_a_draft_blowing_from_her_charger_faster_than_she_flies_keeps_her_away():
    home = pool([10_200], [0])[0]
    assert go_home(home, False, {"body_path": BODY36}, Headwind)[0] == 0.0
