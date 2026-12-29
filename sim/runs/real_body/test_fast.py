"""Does fast.py fly like the normal sim? Run: python test_fast.py 300   (300 random trips, every position of every look checked)"""
import json
import pathlib
import sys
import tempfile

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

import belfy_env as E
from fast import FastEnv
from real_body import RealBodyEnv, pool

EYES = {"front only": {"left_present": False}, "both": {"left_present": True}, "none": {"front_present": False, "left_present": False}}


def random_body(rng):
    stop = rng.uniform(200, 700)
    return {"left_present": bool(rng.random() < 0.7), "front_present": bool(rng.random() < 0.9), "sensor2_left_deg": rng.uniform(1, 120),
            "balloon_diameter_in": rng.uniform(24, 38), "sensor_max_m": rng.uniform(1, 4), "sensor_noise_m": rng.uniform(0, 0.05),
            "sensor_dropout": rng.uniform(0, 0.3), "stop_mm": stop, "slow_mm": stop + rng.uniform(50, 600), "escape_ms": rng.uniform(300, 2500),
            "default_power": rng.uniform(0.3, 1), "escape_power": rng.uniform(0.3, 1), "escape_turn": rng.uniform(0, 1), "slow_share": rng.uniform(0.1, 1),
            "slow_turn": rng.uniform(0, 1), "ramp_per_s": rng.uniform(0.5, 5), "thrust_m_s2": rng.uniform(0.002, 0.03), "drag_per_m": rng.uniform(0.19, 0.34),
            "turn_rate_rad_s": rng.uniform(0.22, 1), "spin_up_s": rng.uniform(6.9, 16)}


def body_file(folder, **values):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    for key, value in values.items():
        raw[key]["value"] = value
    path = pathlib.Path(folder) / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


class Normal(RealBodyEnv):
    contacts = 0

    def _fly(self, power):
        hit = super()._fly(power)
        self.contacts += hit > 0
        return hit


def same_flight(folder, k, looks=600):
    """Flies trip k in both sims with the same moves, and gives which body it was, her hard hits and her contacts."""
    rng = np.random.default_rng(k)
    kind = (*EYES, "random")[k % 4]
    path = body_file(folder, **(EYES[kind] if kind in EYES else random_body(rng)))
    home, room = pool([12_000 + k], [int(rng.choice((0, 5, 9)))])[0], ({"shake": True}, {"air": 0.05}, {"air": 0.15}, {})[k // 4 % 4]
    real, fast = (Env(homes=[home], body_path=path, **room) for Env in (Normal, FastEnv))
    np.testing.assert_array_equal(real.reset(seed=k)[0], fast.reset(seed=k)[0])
    hits = touches = 0
    for t in range(looks):
        move = int(rng.integers(5)) if t % 40 < 10 else E.FORWARD
        (a, reward_a, _, late_a, info_a), (b, reward_b, _, late_b, info_b) = real.step(move), fast.step(move)
        np.testing.assert_allclose(b, a, atol=1e-6)
        np.testing.assert_allclose([*fast.pos, *fast.vel, fast.heading, fast.spin, *fast.now[-2:], reward_b, info_b["new_floor"]],
                                   [*real.pos, *real.vel, real.heading, real.spin, *real.read, reward_a, info_a["new_floor"]], atol=1e-6)
        touches += info_b["contacts"]
        assert (late_a, info_a["hard"], real.contacts) == (late_b, info_b["hard"], touches)
        hits += info_a["hard"]
    assert real.floor_seen() == fast.floor_seen()
    return kind, hits, touches


def test_the_fast_sim_flies_step_by_step_like_the_normal_one(tmp_path):
    flights = [same_flight(tmp_path, k, looks=300) for k in range(8)]
    assert {kind for kind, *_ in flights} == {*EYES, "random"} and sum(touches for *_, touches in flights) > 0


def test_the_fast_sim_says_no_to_a_body_it_cannot_fly(tmp_path):
    with pytest.raises(ValueError, match="one balloon"):
        FastEnv(homes=[], body_path=body_file(tmp_path, balloon_count=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        flights = [same_flight(folder, k) for k in range(int(sys.argv[1]))]
    for body in (*EYES, "random"):
        ours = [f for f in flights if f[0] == body]
        print(f"{body}: {len(ours)} trips the same at every look, {sum(f[1] for f in ours)} hard hits, {sum(f[2] for f in ours)} contacts")
