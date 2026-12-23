import itertools
import json
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

import belfy_env as E
from fast import FastEnv
from real_body import RealBodyEnv, pool

HOMES = pool(range(10_200, 10_203), (0, 5, 9), crowd=2)


def test_the_fast_copy_flies_step_by_step_like_the_real_one():
    hits = 0
    for home, room in itertools.product(HOMES, ({"shake": True}, {"air": 0.05}, {"air": 0.10}, {})):
        real, fast, moves = RealBodyEnv(homes=[home], **room), FastEnv(homes=[home], **room), np.random.default_rng(home["seed"])
        np.testing.assert_array_equal(real.reset(seed=home["seed"])[0], fast.reset(seed=home["seed"])[0])
        for t in range(600):
            move = int(moves.integers(5)) if t % 40 < 10 else E.FORWARD
            (a, reward_a, _, late_a, info_a), (b, reward_b, _, late_b, info_b) = real.step(move), fast.step(move)
            np.testing.assert_allclose(b, a, atol=1e-6)
            np.testing.assert_allclose([*fast.pos, *fast.vel, fast.heading, fast.spin, reward_b, info_b["new_floor"]],
                                       [*real.pos, *real.vel, real.heading, real.spin, reward_a, info_a["new_floor"]], atol=1e-6)
            assert (late_a, info_a["hard"]) == (late_b, info_b["hard"])
            hits += info_a["hard"]
        assert late_a and real.floor_seen() == fast.floor_seen()
    assert hits > 0


def test_the_fast_copy_says_no_to_a_body_it_cannot_fly(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw["balloon_count"]["value"] = 2
    (tmp_path / "pair.json").write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="one balloon"):
        FastEnv(homes=HOMES[:1], body_path=tmp_path / "pair.json")
