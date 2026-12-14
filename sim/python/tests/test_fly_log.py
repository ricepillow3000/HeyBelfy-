import numpy as np
from gymnasium import spaces

import belfy_env as E
import homes
from fly_log import fly

SEED, LEVEL = 2000, 5
HOME = homes.make_home(SEED, LEVEL)


class Forward:
    observation_space = E.BlankRoomEnv.observation_space

    def predict(self, obs, deterministic=True):
        return np.int64(E.FORWARD), None


class Recorder(Forward):
    def __init__(self):
        self.seen = []

    def predict(self, obs, deterministic=True):
        self.seen.append(obs.copy())
        return super().predict(obs, deterministic)


class Mixed(Forward):
    def predict(self, obs, deterministic=True):
        return np.int64(int(abs(obs).sum() * 1000) % 5), None


class Stacked(Recorder):
    observation_space = spaces.Box(-1.0, 1.0, shape=(4 * 21,), dtype=np.float32)


def by_hand(home):
    env = E.BlankRoomEnv(n_boxes=0)
    env.reset(seed=home["seed"])
    env.room, env.boxes = np.array(home["size"]), homes.boxes(home)
    env.pos, env.goal = np.array(home["start"], dtype=float), np.array(home["nest"], dtype=float)
    env.vel, env.steps = np.zeros(2), 0
    return env


def test_path_comes_from_the_model_through_the_real_env():
    env = by_hand(HOME)
    obs, want = env._obs(), [[*env.pos, env.heading, False]]
    while True:
        obs, _, term, trunc, info = env.step(E.FORWARD)
        want.append([*env.pos, env.heading, info["wall_hit"]])
        if term or trunc:
            break
    got = fly(Forward(), HOME)
    assert got["steps"][0][:2] == HOME["start"]
    assert np.allclose(got["steps"], want, atol=1e-9)
    assert got["bumps"] == sum(s[3] for s in want) and got["landed"] == term


def test_the_brain_saw_the_real_home():
    model = Recorder()
    log = fly(model, HOME)
    assert len(model.seen) == len(log["steps"]) - 1
    env = by_hand(HOME)
    for obs in model.seen:
        assert np.array_equal(obs, env._obs())
        env.step(E.FORWARD)


def test_bumps_are_against_the_homes_furniture_and_walls():
    assert HOME["furniture"]
    env = by_hand(HOME)
    assert np.array_equal(env.boxes, np.array([*HOME["walls"], *[p["rect"] for p in HOME["furniture"]]], dtype=float).reshape(-1, 4))


def test_same_seed_same_flight():
    assert fly(Forward(), HOME) == fly(Forward(), HOME)


def test_log_header():
    log = fly(Forward(), HOME)
    assert (log["seed"], log["level"], log["dt"], log["size"]) == (SEED, LEVEL, E.DT, HOME["size"])


def test_a_brain_that_reacts_to_what_it_sees_flies_the_path_the_env_gives_it():
    env = by_hand(HOME)
    brain, want = Mixed(), [[*env.pos, env.heading, False]]
    obs = env._obs()
    while True:
        obs, _, term, trunc, info = env.step(brain.predict(obs)[0])
        want.append([*env.pos, env.heading, info["wall_hit"]])
        if term or trunc:
            break
    got = fly(brain, HOME)
    assert np.allclose(got["steps"], want, atol=1e-9)


def test_a_stacked_brain_sees_its_last_four_looks_oldest_first_with_zeros_at_the_start():
    model = Stacked()
    fly(model, HOME)
    env = by_hand(HOME)
    first = model.seen[0]
    assert np.array_equal(first[:63], np.zeros(63)) and np.array_equal(first[63:], env._obs())
    for before, after in zip(model.seen, model.seen[1:]):
        assert np.array_equal(after[:63], before[21:])
        env.step(E.FORWARD)
        assert np.array_equal(after[63:], env._obs())
