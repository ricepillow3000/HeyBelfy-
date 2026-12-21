import json
import pathlib

import numpy as np
import pytest

import homes
from belfy_env import DT, IDLE, RADIUS, BlankRoomEnv
from belfy_reward import FLOOR, LANDING, Events, Knobs, judge
from lessons import LESSONS

OLD = pathlib.Path(__file__).parent / "old_rewards.json"
SEED = 1
KNOBS = Knobs(step_cost=0.03, hit_penalty=3.0, zone_k=1.5)
WALK = [0.05, 0.6, 0.1, 0.125, 0.125]
HERE, THERE = np.array([RADIUS + 0.005, 1.0]), np.array([RADIUS + 0.005, 3.0])


@pytest.mark.parametrize("events, level, reason, reward", [
    (Events(DT, landed=True), 2, "landed", 10.0 - 0.03),
    (Events(DT, progress=0.1), 1, "closer", 2.0 * 0.1 - 0.03),
    (Events(DT, new_floor=1.0), 1, "new_floor", FLOOR - 0.03),
    (Events(DT), 0, "idle", -0.03),
    (Events(DT, closed_in=0.02, nearness=0.5), -1, "rushing", -0.03 - 1.5 * 0.02 / DT * 0.5),
    (Events(DT, progress=-0.1), -1, "flying_away", -2.0 * 0.1 - 0.03),
    (Events(DT, hit=True), -1, "pushing", -0.03 - 3.0),
    (Events(DT, hit=True, hard=True), -2, "hard_hit", -0.03 - 3.0),
])
def test_each_level_fires_in_its_own_situation(events, level, reason, reward):
    got = judge(events, KNOBS)
    assert got[1:] == (level, reason)
    assert got[0] == pytest.approx(reward)


@pytest.mark.parametrize("events, level, reason", [
    (Events(DT, progress=0.1, closed_in=0.02, nearness=0.5), -1, "rushing"),
    (Events(DT, progress=0.1, hit=True), -1, "pushing"),
    (Events(DT, progress=-0.1, hit=True), -1, "pushing"),
    (Events(DT, progress=0.1, new_floor=2.0), 1, "closer"),
    (Events(DT, landed=True, progress=-0.01), 2, "landed"),
    (Events(DT, landed=True, hit=True, hard=True), -2, "hard_hit"),
])
def test_the_strongest_row_names_the_step_and_a_tie_goes_to_the_wrong_one(events, level, reason):
    assert judge(events, KNOBS)[1:] == (level, reason)


def test_each_repeat_hard_hit_costs_one_more_penalty():
    costs = [judge(Events(DT, hit=True, hard=True, repeats=n), KNOBS)[0] for n in range(4)]
    assert costs == pytest.approx([-0.03 - 3.0 * (1 + n) for n in range(4)])


def ram(env, spot, speed=0.3):
    env.pos, env.vel = spot + [0.5, 0.0], np.zeros(2)
    env.step(IDLE)
    env.pos, env.vel, env.heading = spot.copy(), np.array([-speed, 0.0]), np.pi
    _, reward, _, _, info = env.step(IDLE)
    assert info["wall_hit"]
    return reward, info["level"], info["reason"]


def fresh(**kwargs):
    env = BlankRoomEnv(**kwargs)
    env.reset(seed=0)
    env.goal = np.array([3.5, 3.5])
    return env


def test_a_hard_hit_on_the_same_spot_costs_more_each_time_and_a_new_trip_forgets():
    env = fresh(repeat_hits=True)
    first, second, third, elsewhere = (ram(env, spot) for spot in (HERE, HERE, HERE, THERE))
    assert {first[1:], second[1:], third[1:], elsewhere[1:]} == {(-2, "hard_hit")}
    assert (second[0] - first[0], third[0] - first[0]) == pytest.approx((-1.0, -2.0))
    assert elsewhere == ram(fresh(repeat_hits=True), THERE)
    env.reset(seed=0)
    env.goal = np.array([3.5, 3.5])
    assert ram(env, HERE) == first


def test_with_repeat_hits_off_every_hard_hit_costs_the_same():
    env = fresh()
    assert len({ram(env, HERE) for _ in range(3)}) == 1


def test_a_slow_bump_is_trying_wrong_and_a_fast_one_is_doing_wrong():
    assert ram(fresh(), HERE, speed=0.1)[1:] == (-1, "pushing")
    assert ram(fresh(), HERE, speed=0.3)[1:] == (-2, "hard_hit")


def test_landing_softly_on_the_nest_is_the_goal_level():
    env = BlankRoomEnv()
    env.reset(seed=0)
    env.pos, env.vel = env.goal.copy(), np.zeros(2)
    _, reward, done, _, info = env.step(IDLE)
    assert done and (info["level"], info["reason"]) == (2, "landed") and reward == LANDING - 0.01


def test_new_floor_pays_a_little_only_once_per_spot():
    actions = np.random.default_rng(5).choice(5, 400, p=WALK)

    def run(see_floor):
        env = BlankRoomEnv(see_floor=see_floor)
        env.reset(seed=5)
        out = []
        for action in actions:
            _, reward, done, cut, _ = env.step(int(action))
            out.append(reward)
            if done or cut:
                break
        return np.array(out), env.room

    on, room = run(True)
    pay = on - run(False)[0]
    assert (pay > -1e-12).all() and pay.sum() > 0, "seeing new floor only ever adds a little"
    assert pay.sum() <= FLOOR * room.prod(), "the same floor was paid for twice"


def test_seeing_every_square_meter_of_the_biggest_house_pays_less_than_one_landing():
    biggest = max(np.prod(homes.make_home(seed, 10)["size"]) for seed in range(10000, 10010))
    assert biggest > 200 and FLOOR * biggest < LANDING


def setups():
    home = homes.make_home(10000, 5)
    yield "defaults", {"n_boxes": 3}
    for lesson in LESSONS:
        yield lesson.name, {"n_boxes": lesson.n_boxes, **lesson.env_kwargs}
    yield "home", {"homes": [{**home, "boxes": homes.boxes(home).tolist()}], **LESSONS[1].env_kwargs}


def trace(kwargs):
    env = BlankRoomEnv(**kwargs)
    env.reset(seed=SEED)
    rewards, hits = [], 0
    for k, action in enumerate(np.random.default_rng(SEED).choice(5, 300, p=WALK)):
        _, reward, done, cut, info = env.step(int(action))
        rewards.append(reward)
        hits += info["wall_hit"]
        if done or cut:
            env.reset(seed=SEED + k + 1)
    return rewards, hits


@pytest.mark.parametrize("name, kwargs", list(setups()))
def test_with_the_new_rows_off_every_reward_is_the_old_one_on_any_computer(name, kwargs):
    rewards, hits = trace(kwargs)
    assert hits > 0, f"{name}: the run never hit anything, so it proves nothing about the hit penalty"
    old = json.loads(OLD.read_text(encoding="utf-8"))[name]
    assert rewards == pytest.approx(old, rel=0, abs=1e-12), f"{name}: a reward changed (Windows and Linux round the last digit differently, so this allows 1e-12 and nothing more)"
