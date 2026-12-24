import sys, pathlib
import numpy as np

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "python"))
sys.path.insert(0, str(HERE))
import belfy_env as E


def drift(draft, seed, steps):
    import drafts
    env = drafts.DraftEnv(n_boxes=0)
    env.reset(seed=seed)
    env.draft = draft
    env.room, env.pos, env.vel = np.array([12.0, 12.0]), np.array([6.0, 6.0]), np.zeros(2)
    env.goal, env.max_steps = np.array([-9.0, -9.0]), 10 ** 6
    for _ in range(steps):
        env.step(E.IDLE)
    return env


def test_with_still_air_she_flies_the_same_trips_as_with_no_air(monkeypatch):
    import drafts

    class Restless:
        observation_space = type("Space", (), {"shape": (E.LOOK["v2"],)})

        def predict(self, obs, deterministic):
            return int(1e6 * abs(obs[:4]).sum()) % 5, None

    monkeypatch.setattr(drafts.DraftEnv, "draft", 0.0)
    trips = []
    for body in (drafts.DraftEnv, drafts.DraftEnv.__base__):
        monkeypatch.setattr(drafts.split, "SafeEnv", body)
        trips.append([drafts.split.fly(Restless(), drafts.homes.make_home(seed, 7)) for seed in range(10_000, 10_005)])
    assert trips[0] == trips[1]


def test_moving_air_carries_her_along_at_its_speed():
    env = drift(0.05, 0, 100)
    assert 0.045 < np.linalg.norm(env.vel) < 0.0501
    assert np.linalg.norm(env.pos - 6.0) > 0.2


def test_still_air_leaves_her_where_she_is():
    env = drift(0.0, 0, 100)
    assert np.array_equal(env.pos, [6.0, 6.0])


def test_each_house_always_gets_the_same_draft():
    assert np.array_equal(drift(0.05, 3, 300).pos, drift(0.05, 3, 300).pos)
    assert np.linalg.norm(drift(0.05, 3, 300).pos - drift(0.05, 4, 300).pos) > 0.1


def test_a_scored_trip_feels_the_draft(monkeypatch):
    import drafts

    class Still:
        observation_space = type("Space", (), {"shape": (E.LOOK["v2"],)})

        def predict(self, obs, deterministic):
            return E.IDLE, None

    home = {"seed": 0, "size": [6.0, 4.0], "walls": [], "furniture": [], "decor": [], "start": [3.0, 2.0], "nest": [5.0, 3.0]}
    monkeypatch.setattr(drafts.DraftEnv, "draft", 0.05)
    log = drafts.split.fly(Still(), home)
    assert abs(log["left"] - np.hypot(2.0, 1.0)) > 0.2
