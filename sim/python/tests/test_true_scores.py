"""A trip's score comes from its own home and nothing before it, and only speed into a wall makes a touch hard."""
from itertools import product

import belfy_env as E
import fly_log
import homes
import numpy as np
import pytest
from random_worlds import FIRST, random_world, rngs, tell

MOVES = [E.FORWARD] * 6 + [E.IDLE, E.BACK, E.LEFT, E.RIGHT]
BRAIN_SIZES = [E.LOOK["v1"], E.LOOK["v2"], E.LOOK["v2"] * 4]


class Still:
    def __init__(self, numbers):
        self.observation_space, self.looks = E.spaces.Box(-1, 1, (numbers,)), []

    def predict(self, obs, deterministic=True):
        self.looks.append(obs)
        return np.int64(E.IDLE), None


@pytest.mark.parametrize("level", range(homes.LEVELS + 1))
def test_every_home_starts_with_its_own_clock_no_old_nest_and_no_old_spot(level, monkeypatch):
    monkeypatch.setattr(E, "MAX_STEPS", 12)
    for seed, rng in rngs(25):
        home, brain = homes.make_home(seed, level), Still(int(rng.choice(BRAIN_SIZES)))
        steps = len(fly_log.fly(brain, home)["steps"]) - 1
        assert steps == round(12 * 0.5 / 0.3 * np.hypot(*home["size"]) / np.hypot(4, 4)), f"seed {seed} level {level}: a {home['size']} m home got {steps} steps"
        if len(brain.looks[0]) == E.LOOK["v1"]:
            continue
        looks = np.array(brain.looks)[:, -E.LOOK["v2"]:]
        stuck, nest, memory = looks[:, 16], looks[:, 4:7], looks[:, 25:28]
        assert np.allclose(stuck, np.minimum(np.arange(steps) / E.STUCK_LOOKS, 1)), f"seed {seed} level {level}: she never moved and her stuck count says {(stuck * E.STUCK_LOOKS).tolist()}"
        assert nest[0][:2].any() or np.allclose(memory, [0, 0, 1]), f"seed {seed} level {level}: she can't see her nest yet and remembers one at {memory[0].tolist()}"


def trip(env, seed, home):
    rng, seen = np.random.default_rng(seed), [env.reset(seed=seed, options=home)[0]]
    assert home is None or np.array_equal(env.pos, home["start"]), f"seed {seed}: she starts at {env.pos}, not at {home['start']}"
    for move in np.repeat(rng.choice(MOVES, 15), 4):
        look, reward, landed, late, info = env.step(move)
        seen.append(np.array([*look, reward, landed, late, info["level"], *env.pos, env.hit_speed]))
    return np.concatenate(seen)


def test_a_trip_is_the_same_alone_or_after_any_other_trip_in_any_order(monkeypatch):
    monkeypatch.setattr(E, "MAX_STEPS", 12)
    for seed, rng in rngs(25):
        setup = {"senses": str(rng.choice(list(E.LOOK))), "zone_k": float(rng.choice([0, 1.5])), **{k: bool(rng.integers(2)) for k in ("feel_soft", "see_floor", "repeat_hits", "room_sizes")}}
        made = [homes.make_home(seed + k, int(rng.integers(homes.LEVELS + 1))) for k in (0, 1000)]
        places = [None, *({**home, "boxes": homes.boxes(home)} for home in made)]
        alone = [trip(E.BlankRoomEnv(**setup), seed + k, place) for k, place in enumerate(places)]
        for order in product(range(3), repeat=2):
            env = E.BlankRoomEnv(**setup)
            for k in order:
                assert np.array_equal(trip(env, seed + k, places[k]), alone[k]), f"seed {seed} {setup}: trip {k} changed when she flew in the order {order}"


def test_a_touch_is_hard_by_the_speed_it_takes_from_her_and_a_fast_one_that_is_not_hard_is_a_slide():
    air, hard, slides = E.BlankRoomEnv(), 0, 0
    air.reset(seed=FIRST)
    air.room = np.array([1000.0, 1000.0])
    for seed, rng in rngs(300):
        env = random_world(rng)
        for move in np.repeat(rng.choice(MOVES, 20), 4):
            touched, start, speed = set(env.in_contact), tell(env), np.linalg.norm(env.vel)
            air.pos, air.vel, air.heading = np.full(2, 500.0), env.vel.copy(), env.heading
            air.step(move)
            info = env.step(move)[4]
            if len(env.in_contact) > 1 or not env.in_contact - touched:
                continue
            taken = np.linalg.norm(air.vel - env.vel)
            assert (info["reason"] == "hard_hit") == (taken > E.GENTLE_SPEED), f"seed {seed}: she flew {speed:.3f} m/s, the touch took {taken:.3f} m/s from her and it was called {info['reason']}. {start}"
            slide = np.linalg.norm(air.vel) > E.GENTLE_SPEED >= taken
            assert bool(env.slid) == slide, f"seed {seed}: she came at {np.linalg.norm(air.vel):.3f} m/s, the touch took {taken:.3f} m/s from her and slid says {env.slid}. {start}"
            hard, slides = hard + (taken > E.GENTLE_SPEED), slides + slide
    assert hard > 200 and slides > 30


def test_flying_into_a_room_corner_is_hard_when_either_wall_takes_too_much():
    env, hard = E.BlankRoomEnv(), []
    for seed, rng in rngs(200):
        env.reset(seed=seed)
        side = rng.integers(2, size=2)
        env.pos, env.goal = np.where(side, env.room - E.RADIUS - 0.005, E.RADIUS + 0.005), env.room / 2
        env.vel = np.where(side, 1, -1) * rng.uniform(0.09, 0.18, 2)
        into = np.abs(env.vel) * (1 - E.DRAG * E.DT)
        reason = env.step(E.IDLE)[4]["reason"]
        assert len(env.in_contact) == 2
        hard.append(into.max() > E.GENTLE_SPEED)
        assert (reason == "hard_hit") == hard[-1], f"seed {seed}: the two walls took {into.round(3).tolist()} m/s from her and it was called {reason}"
    assert 20 < sum(hard) < 180
