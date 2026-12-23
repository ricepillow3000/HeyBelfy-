import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import belfy_env as E
import split
from train_honest import HonestEnv


class FakePlan:
    def __init__(self, stop):
        self.stop, self.nests = np.array(stop, float), []

    def see(self, *args):
        pass

    def next_stop(self, pos, nest):
        self.nests.append(nest)
        return self.stop


def open_room(goal, stop):
    env = HonestEnv(n_boxes=0, senses="v2")
    env.reset(seed=0)
    env.room, env.boxes = np.array([8.0, 8.0]), np.zeros((0, 4))
    env.pos, env.heading, env.vel, env.goal = np.array([1.0, 4.0]), 0.0, np.zeros(2), np.array(goal, float)
    env.nest_seen_at, env.nest_since = None, 0.0
    env.plan = FakePlan(stop)
    return env


def test_a_far_stop_from_her_map_still_reaches_the_brain():
    env = open_room(goal=[7.0, 4.0], stop=[1.0 + E.SIGHT_RANGE + 2.0, 4.0])
    obs = env._obs()
    assert np.allclose(obs[4:7], [1.0, 0.0, 1.0], atol=1e-6)
    assert env.plan.nests == [None], "a nest past her sight is not handed to the planner"
    assert "sight" not in vars(env) and env.sight == E.SIGHT_RANGE
    assert np.allclose(env.goal, [7.0, 4.0]) and env.nest_seen_at is None


def test_a_nest_inside_her_sight_goes_to_the_planner():
    env = open_room(goal=[1.0 + E.SIGHT_RANGE - 0.5, 4.0], stop=[2.0, 4.0])
    env._obs()
    assert np.allclose(env.plan.nests[0], env.goal)


def test_a_house_trip_runs_with_honest_sight():
    pool = [{**h, "boxes": split.homes.boxes(h).tolist()} for h in [split.homes.make_home(10000, 7)]]
    env = HonestEnv(n_boxes=0, senses="v2", homes=pool)
    obs, _ = env.reset(seed=0)
    for _ in range(5):
        obs = env.step(E.FORWARD)[0]
    assert obs.shape == (31,) and "sight" not in vars(env)


def test_household_practice_pays_for_closing_in_on_her_maps_stop():
    from train_household import FollowEnv
    env = FollowEnv(n_boxes=0, senses="v2")
    env.reset(seed=0)
    env.room, env.boxes = np.array([8.0, 8.0]), np.zeros((0, 4))
    env.pos, env.heading, env.vel, env.goal = np.array([4.0, 4.0]), 0.0, np.array([0.3, 0.0]), np.array([1.0, 4.0])
    env.plan = FakePlan([7.0, 4.0])
    paid = env.step(E.FORWARD)[1]
    env.plan = FakePlan([1.0, 4.0])
    assert paid > 0 > env.step(E.FORWARD)[1], "the nest is behind her, but her map says go ahead first"
