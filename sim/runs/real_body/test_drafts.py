import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
from drafts import TU, Gusty, go_home, sha
from real_body import GENTLE, RealBodyEnv, pool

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


def test_gusty_air_swings_around_the_steady_draft_by_about_its_turbulence():
    def speeds(kind):
        env = kind(air=0.1, body_path=BODY36)
        env.reset(seed=10_201)
        out = []
        for _ in range(1000):
            env.step(E.IDLE)
            out.append(env.draft[0])
        return np.array(out)

    assert np.allclose(speeds(RealBodyEnv), 0.1)
    gusty = speeds(Gusty)
    assert gusty.mean() == pytest.approx(0.1, rel=0.1)
    assert gusty.std() / gusty.mean() == pytest.approx(TU, rel=0.25)


def test_a_draft_blowing_from_her_charger_faster_than_she_flies_keeps_her_away():
    home = pool([10_200], [0])[0]
    assert go_home(home, False, {"body_path": BODY36}, Headwind)[0] == 0.0


def test_every_hard_bump_on_the_way_home_is_counted():
    bumps = []

    class Watched(Headwind):
        def _collide(self, prev, facing):
            bumps.append(super()._collide(prev, facing))
            return bumps[-1]

    hits = go_home(pool([10_200], [0])[0], False, {"body_path": BODY36}, Watched)[1]
    assert hits == sum(b > GENTLE for b in bumps) > 0


def test_the_fingerprint_is_the_same_with_windows_and_mac_line_endings(tmp_path):
    (tmp_path / "windows").write_bytes(b"{\r\n1\r\n}\r\n")
    (tmp_path / "mac").write_bytes(b"{\n1\n}\n")
    assert sha(tmp_path / "windows") == sha(tmp_path / "mac")
