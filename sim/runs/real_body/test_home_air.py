"""Does home_air.py act like the air in a real home? The published numbers are typed in from the papers, HOMES.md has the links."""
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parent / "sim_to_real")]

import air_rule2
import air_step_check
import belfy_env as E
import home_air
from air_race import HomeAir, narrower, rooms_reached
from real_body import pool

HOMES = pool(range(43_000, 43_012), [9])
AIR = 0.05
BODY_R = 0.349
PROBE_R = 0.001
MATTHEWS_UNDER = {0.025: 0.30, 0.05: 0.48, 0.10: 0.76, 0.15: 0.90, 0.25: 0.97}
MATTHEWS_MEAN = 0.072


class House:
    def __init__(self, home):
        self.home, self.room, self.boxes = home, np.array(home["size"], float), np.array(home["boxes"], float)
        self.waves = home_air.draw(np.random.default_rng(home["seed"]))

    def wind(self, spot, clock=0.0, speed=AIR, r=PROBE_R):
        return np.array(home_air.wind(*spot, r, clock, speed, self.waves, self.room, self.boxes))

    def spots(self, n):
        """Places where she fits, spread evenly over the rooms."""
        dice, rooms, out = np.random.default_rng([1, self.home["seed"]]), np.array(self.home["rooms"]), []
        while len(out) < n:
            spot = dice.uniform(0, self.room)
            inside = ((rooms[:, :2] <= spot) & (spot <= rooms[:, 2:])).all(1).any()
            if inside and E._gaps(self.boxes, spot).min() >= BODY_R and min(*spot, *(self.room - spot)) >= BODY_R:
                out.append(spot)
        return np.array(out)

    def through(self, x0, y0, x1, y1, clock, step=0.005):
        """How much air comes in and how much goes out across the 4 sides of this square, in m2/s."""
        flow = []
        for a, b, axis, inward in (((x0, y0), (x1, y0), 1, 1), ((x0, y1), (x1, y1), 1, -1), ((x0, y0), (x0, y1), 0, 1), ((x1, y0), (x1, y1), 0, -1)):
            long = max(b[0] - a[0], b[1] - a[1])
            cuts = round(long / step)
            flow += [inward * self.wind(np.array(a) + (k + 0.5) / cuts * np.subtract(b, a), clock)[axis] * long / cuts for k in range(cuts)]
        flow = np.array(flow)
        return flow[flow > 0].sum(), -flow[flow < 0].sum()


HOUSES = [House(h) for h in HOMES]
FOUR = pytest.mark.parametrize("house", HOUSES[:4], ids=lambda h: str(h.home["seed"]))


@FOUR
def test_no_air_goes_through_a_wall_or_tall_furniture(house):
    for k, (x0, y0, x1, y1) in enumerate([*house.boxes, (0.0, 0.0, *house.room)]):
        out = -0.0002 if k == len(house.boxes) else 0.0002
        for (sx, sy), axis in (((x0 - out, None), 0), ((x1 + out, None), 0), ((None, y0 - out), 1), ((None, y1 + out), 1)):
            spots = [(sx if sx is not None else x0 + s * (x1 - x0), sy if sy is not None else y0 + s * (y1 - y0)) for s in np.linspace(0.02, 0.98, 25)]
            blown = [abs(house.wind(spot, 60.0)[axis]) for spot in spots if min(*spot, *(house.room - spot)) > 0]
            assert not blown or np.mean(blown) < 0.02 * AIR


@FOUR
def test_a_room_gets_as_much_air_as_it_loses_and_open_doors_let_air_through(house):
    for square in [*house.home["rooms"], *([x - 0.1, y - 0.1, x + 0.1, y + 0.1] for x, y in house.spots(10))]:
        came, went = house.through(*square, 100.0)
        assert came == pytest.approx(went, rel=0.03)
    for x0, y0, x1, y1 in house.home["doors"]:
        across = 1 if x1 - x0 > y1 - y0 else 0
        spots = [(x0 + s * (x1 - x0), (y0 + y1) / 2) if across else ((x0 + x1) / 2, y0 + s * (y1 - y0)) for s in np.linspace(0.02, 0.98, 25)]
        assert np.mean([abs(house.wind(spot, t)[across]) for spot in spots for t in range(0, 600, 60)]) > 0.3 * AIR


def test_a_wide_balloon_feels_the_air_across_her_whole_width():
    for house in HOUSES:
        for spot in house.spots(5):
            slices = np.arange(-BODY_R, BODY_R, 0.002) + 0.001
            across = [np.mean([house.wind(spot + s * np.eye(2)[1 - way], 60.0)[way] for s in slices]) for way in (0, 1)]
            np.testing.assert_allclose(house.wind(spot, 60.0, r=BODY_R), across, atol=0.01 * AIR)


def test_speeds_spread_like_9640_readings_in_six_homes():
    dice, seen = np.random.default_rng(2), []
    for house in HOUSES:
        seen += [np.hypot(*house.wind(spot, dice.uniform(0, 600), dice.uniform(0, 2 * MATTHEWS_MEAN))) for spot in house.spots(300)]
    for speed, share in MATTHEWS_UNDER.items():
        assert np.mean(np.array(seen) < speed) == pytest.approx(share, abs=0.06), speed


def test_the_air_is_as_fast_as_you_ask_for_on_average():
    dice = np.random.default_rng(3)
    speeds = [np.hypot(*house.wind(spot, dice.uniform(0, 600))) for house in HOUSES for spot in house.spots(300)]
    assert np.mean(speeds) == pytest.approx(AIR, rel=0.1)


def test_the_wind_turns_slowly_but_it_does_turn():
    ways = np.array([[np.arctan2(*house.wind(spot, t)[::-1]) for t in range(0, 600, 10)] for house in HOUSES for spot in house.spots(10)])
    turned = np.abs((ways - ways[:, :1] + np.pi) % (2 * np.pi) - np.pi)
    in_10_s = np.abs((np.diff(ways, axis=1) + np.pi) % (2 * np.pi) - np.pi)
    assert np.median(in_10_s) < np.radians(15)
    assert np.mean(turned.max(axis=1) > np.pi / 2) > 0.5


def test_the_wind_can_blow_any_way():
    empty, middle = (np.array([10.0, 10.0]), np.empty((0, 4))), (5.0, 5.0, PROBE_R, 0.0, AIR)
    winds = np.array([home_air.wind(*middle, home_air.draw(np.random.default_rng(seed)), *empty) for seed in range(1000)])
    turns = np.radians([0, 45, 90, 135])
    along = np.abs(winds @ [np.cos(turns), np.sin(turns)]).mean(axis=0)
    np.testing.assert_allclose(along, along.mean(), rtol=0.15)


def test_every_trip_draws_its_own_air():
    one, same, other = (home_air.draw(np.random.default_rng(seed)) for seed in (1, 1, 2))
    np.testing.assert_array_equal(one, same)
    assert not np.isclose(one, other).any()


def test_a_belfy_who_never_moves_rarely_leaves_her_room_through_real_doors():
    homes = map(narrower, pool(range(43_100, 43_140), [9]))
    left = [rooms_reached(HomeAir(homes=[home], air=AIR), home, E.IDLE) > 0 for home in homes]
    assert np.mean(left) <= 0.1


def test_her_wind_and_its_push_are_the_average_over_all_of_her():
    """All 12 homes together, like the 0.4% and 9% in AIR.md. One home alone can miss by more, where a wall cuts through strong air."""
    grid = [spot for spot in BODY_R * np.stack(np.meshgrid(*[np.linspace(-0.95, 0.95, 20)] * 2), -1).reshape(-1, 2) if np.hypot(*spot) < BODY_R]
    got, true, soon = [], [], 0.01
    for house in HOUSES:
        for spot in house.spots(8):
            winds = np.array([house.wind(spot + part, 60.0) for part in grid])
            later = np.array([house.wind(spot + part + wind * soon, 60.0 + soon) for part, wind in zip(grid, winds)])
            true.append([*winds.mean(0), *((later - winds) / soon).mean(0)])
            got.append(home_air.carry(*spot, BODY_R, 60.0, AIR, house.waves, house.room, house.boxes))
    off, size = (np.sqrt((np.square(v).reshape(-1, 2, 2)).sum(2).mean(0)) for v in (np.subtract(got, true), np.array(true)))
    assert (off < size * [0.02, 0.15]).all()


def test_air_rule_2_only_passes_a_way_whose_whole_range_fits_inside_the_limits():
    dice = np.random.default_rng(0)
    rows = np.ones((2, 400, 3, 8))
    rows[:, :, 1:, 2:] += dice.normal(0, 0.01, (2, 400, 2, 6))
    assert air_rule2.judge(rows) == [True, True]
    for score, limit in enumerate(air_rule2.LIMITS):
        for wrong in ("too far off", "too wide to tell"):
            bad = rows.copy()
            bad[score % 2, :, 2, 2 + score] += limit * (1 if wrong == "too far off" else dice.normal(0, 10, 400))
            assert air_rule2.judge(bad) == [True, False], (score, wrong)


@pytest.mark.parametrize("home", pool((35_506, 35_543, 35_550, 35_595, 38_617), [9]), ids=lambda home: str(home["seed"]))
def test_the_quick_copy_ends_where_fast_py_does_when_she_touches_two_things_at_once(home):
    ours, both = air_rule2.WAYS["0.3 s, for the middle (today's fix)"], 0
    for air in air_rule2.AIRS:
        env = air_step_check.ready(home, air)
        assert env.like_chip
        copy = air_step_check.flown(env, home, ours, env.pos)
        for _ in range(600):
            env.step(E.IDLE)
            both += sum(air_step_check.gap(*env.pos, box) - env.radius < 0.001 for box in env.boxes) > 1
        assert list(copy[:2]) == list(env.pos), air
    assert both
