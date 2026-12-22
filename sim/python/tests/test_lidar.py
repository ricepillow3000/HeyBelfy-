import json
import pathlib

import numpy as np

import belfy_env as E
import homes
from lidar import lidar

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "godot" / "fixtures" / "lidar_cases.json"


def _poses(count, seed=7):
    rng = np.random.default_rng(seed)
    env = E.BlankRoomEnv(n_boxes=0)
    env.reset(seed=0)
    for k in range(count):
        if k % 20 == 0:
            home = homes.make_home(homes.FIRST_TRAIN_SEED + int(rng.integers(1000)), int(rng.integers(homes.LEVELS + 1)))
            env.room, env.boxes = np.array(home["size"], float), homes.boxes(home)
        env.pos = rng.uniform(0.0, env.room)
        env.heading = rng.uniform(-np.pi, np.pi)
        yield env


def test_eight_rays_at_two_meters_read_the_same_as_her_feelers():
    for env in _poses(1000):
        scan = lidar(env.pos, env.heading, env.room, env.boxes, 8, 2.0)
        assert np.allclose(scan, env._feelers(), rtol=0, atol=1e-9)


def test_a_wall_one_meter_ahead_reads_a_quarter_of_a_four_meter_range():
    scan = lidar(np.array([3.0, 2.0]), 0.0, np.array([4.0, 4.0]), np.zeros((0, 4)), 8, 4.0)
    assert abs(scan[0] - 0.25) < 1e-12


def test_thirty_six_rays_give_thirty_six_values_between_zero_and_one():
    for env in _poses(200, seed=3):
        scan = lidar(env.pos, env.heading, env.room, env.boxes, 36, 4.0)
        assert scan.shape == (36,)
        assert ((scan >= 0) & (scan <= 1)).all()


def test_the_godot_lidar_cases_match_python():
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(cases) == 50
    assert {(c["n_rays"], c["max_range"]) for c in cases} == {(8, 2.0), (8, 4.0), (36, 2.0), (36, 4.0)}
    for c in cases:
        scan = lidar(np.array(c["pos"]), c["heading"], np.array(c["room"]), np.array(c["boxes"]).reshape(-1, 4), c["n_rays"], c["max_range"])
        assert np.allclose(scan, c["expected"], rtol=0, atol=1e-12)
