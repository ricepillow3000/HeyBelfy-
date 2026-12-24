"""Air in a real room turns at the walls. With swirl on, ours must too, and with it off nothing may change."""
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

import belfy_env as E
from fast import FastEnv
from real_body import RealBodyEnv, pool

HOME = pool([43_000], [9])[0]
AIR = 0.05
BEFORE = [4.263693375169428, 3.1094975292617724, 3.148036928774136]


def flown(kind, looks=200, **room):
    env = kind(homes=[HOME], air=AIR, **room)
    env.reset(seed=43_000)
    for t in range(looks):
        env.step(t % 5 if t % 40 < 10 else E.FORWARD)
    return env


def swirling():
    env = RealBodyEnv(homes=[HOME], air=AIR, swirl=True)
    env.reset(seed=43_000)
    return env.room_air


def test_no_air_goes_through_a_wall():
    air = swirling()
    for x0, y0, x1, y1 in HOME["rooms"]:
        for share in np.linspace(0.1, 0.9, 5):
            for t in (0, 60, 170):
                x, y = x0 + share * (x1 - x0), y0 + share * (y1 - y0)
                assert max(abs(air.wind((side, y), t)[0]) for side in (x0, x1)) < 1e-9
                assert max(abs(air.wind((x, side), t)[1]) for side in (y0, y1)) < 1e-9
                assert np.hypot(*air.wind((x0, y), t)) > 0


def test_it_is_as_fast_on_average_as_the_straight_wind_where_she_can_be():
    air, r = swirling(), RealBodyEnv(homes=[HOME]).radius
    dice = np.random.default_rng(1)
    for x0, y0, x1, y1 in HOME["rooms"]:
        spots = dice.uniform((x0 + r, y0 + r, 0), (x1 - r, y1 - r, 180), (4000, 3))
        assert np.mean([np.hypot(*air.wind(s[:2], s[2])) for s in spots]) == pytest.approx(AIR, rel=0.05)


def test_an_idle_belfy_is_carried_around_and_not_held_on_a_wall():
    def held(**room):
        share = []
        for home in pool(range(43_000, 43_012), [0]):
            env = RealBodyEnv(homes=[home], air=AIR, **room)
            env.reset(seed=home["seed"])
            late, still = False, 0
            while not late:
                late = env.step(E.IDLE)[3]
                still += np.minimum(env.pos, env.room - env.pos).min() < env.radius + 0.005
            share.append(still / env.ticks)
        return np.mean(share)

    assert held(swirl=True) < 0.5 * held()


def test_the_fast_sim_swirls_the_same_way():
    slow, fast = flown(RealBodyEnv, swirl=True), flown(FastEnv, swirl=True)
    np.testing.assert_allclose([*fast.pos, *fast.vel, fast.heading], [*slow.pos, *slow.vel, slow.heading], atol=1e-6)


@pytest.mark.parametrize("kind", [RealBodyEnv, FastEnv])
def test_with_swirl_off_she_flies_exactly_as_before(kind):
    env = flown(kind)
    assert [*env.pos, env.heading] == pytest.approx(BEFORE, abs=1e-9)
