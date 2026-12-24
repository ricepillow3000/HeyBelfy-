import math
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ceiling
import judge
import pilot


def on_main(name, seed):
    return judge.player("pilot") if name == "simple" else pilot.Pilot(seed=[11, seed])


@pytest.fixture(scope="module")
def bodies(tmp_path_factory):
    return judge.bodies(ceiling.EYES, tmp_path_factory.mktemp("bodies"))


def by_hand(env, pick, reset=lambda: None):
    """Floor seen, hard hits and moves of a trip flown one step at a time through the env itself."""
    reset()
    obs, hits, moves = env.obs.copy(), 0, []
    for _ in range(600):
        moves.append(int(pick(env, obs)))
        obs, _, _, _, info = env.step(moves[-1])
        hits += info["hard"]
    return env.floor_seen(), hits, moves


TRIPS = ((29_003, 0, "middle", "front"), (29_003, 9, "drawn", "front"), (29_004, 9, "middle", "28"), (29_005, 9, "drawn", "28"))


@pytest.mark.parametrize("name", ceiling.PILOTS)
def test_told_nothing_she_flies_exactly_like_the_pilot_on_main(bodies, name):
    for seed, level, body, eyes in TRIPS:
        house, who = judge.home(seed, level), on_main(name, seed)
        main = by_hand(ceiling.start(house, body, bodies[eyes]), lambda _, obs: who.pick(who.observe(obs[-10:])), who.reset)
        floor, hits, moves = ceiling.fly(ceiling.start(house, body, bodies[eyes]), name, "nothing", [11, seed])
        assert (floor, hits, moves.tolist()) == main and len(set(main[2])) > 1


@pytest.mark.parametrize("name", ceiling.PILOTS)
def test_her_true_speed_is_the_one_at_the_moment_she_decides_with_late_moves_on(bodies, name):
    for seed, level, body, eyes in TRIPS:
        house, (pick, k, _, other), dice = judge.home(seed, level), ceiling.minds(name), np.random.default_rng([11, seed])

        def told(env, obs):
            turn = env.heading + env.spin * ceiling.TICK
            c, s = math.cos(turn), math.sin(turn)
            other[0][k:k + 3] = env.vel[0] * c + env.vel[1] * s, env.vel[1] * c - env.vel[0] * s, env.spin
            return pick(obs[-20:], *other, dice)

        env = ceiling.start(house, body, bodies[eyes])
        assert env.chip.late_s > 0 and env.like_chip
        _, _, moves = by_hand(env, told)
        assert ceiling.fly(ceiling.start(house, body, bodies[eyes]), name, "speed", [11, seed])[2].tolist() == moves


def test_the_middle_body_is_the_chips_middle_and_the_drawn_one_is_new_every_trip(bodies):
    house = judge.home(29_003, 0)
    middle, *drawn = [ceiling.start({**house, "seed": 29_003 + ceiling.NEW_TRIP * k}, body, bodies["front"]) for k, body in ((0, "middle"), (0, "drawn"), (1, "drawn"))]
    assert middle.chip[:2] == pytest.approx((2.0, 0.072)) and middle.physics == middle.nominal
    assert len({env.chip[:2] for env in (middle, *drawn)}) == len({env.physics for env in (middle, *drawn)}) == 3
    assert {env.air_now[0] for env in (middle, *drawn)} == {0.05}


def at(bodies, home, spot, heading, speed=(0.0, 0.0), spin=0.0):
    env = ceiling.start(home, "middle", bodies["front"])
    env.now[:6] = *spot, *speed, heading, spin
    return env


def test_true_speed_is_in_her_own_directions(bodies):
    env = at(bodies, judge.home(29_003, 0), (1.5, 1.5), math.pi / 2, (0.03, 0.05), 0.2)
    assert ceiling.true_speed(env.now) == pytest.approx((0.05, -0.03, 0.2))


def test_a_wall_beside_her_nose_beam_is_seen_by_her_whole_width(bodies):
    env = at(bodies, judge.home(29_003, 0), (1.5, 1.5), 0.0)
    r, box = env.knobs[12], np.array([[2.5, 1.7, 2.9, 2.0]])
    free = [ceiling.way(env.now, np.array([9.0, 9.0]), b, np.zeros(5, bool), r, 0.0) for b in (box, box + [0, 0.4, 0, 0.4])]
    assert free[0] == pytest.approx(1.0 - math.sqrt(r * r - 0.2 ** 2)) and free[1] == ceiling.MAX_M


@pytest.mark.parametrize("name", ceiling.PILOTS)
def test_each_truth_changes_her_flight(bodies, name):
    env = ceiling.start(judge.home(29_004, 9), "drawn", bodies["front"])
    assert len({ceiling.fly(env, name, told, 0)[2].tobytes() for told in ceiling.TOLD}) == 4


@pytest.mark.parametrize("name", ceiling.PILOTS)
def test_told_her_speed_she_believes_the_truth(bodies, name):
    _, at_speed, own, other = ceiling.minds(name)
    spin, truth = 0.1, (0.04, -0.02)
    c, s = math.cos(spin * ceiling.TICK), math.sin(spin * ceiling.TICK)
    other[0][at_speed:at_speed + 3] = truth[0] * c + truth[1] * s, truth[1] * c - truth[0] * s, spin
    looks = np.zeros(ceiling.LOOKS, np.float32)
    looks[[-20, -10]], looks[[-19, -9]], looks[-5] = (0.5, 0.49), 1.0, 1.0
    pick = ceiling.simple if name == "simple" else ceiling.careful
    pick(looks, *other, np.random.default_rng(0))
    assert other[0][at_speed:at_speed + 3] == pytest.approx((*truth, spin))


def test_only_the_open_practice_homes_may_be_flown():
    for homes in (("2000", "2010"), ("19999", "20001"), ("39999", "40000"), ("50000", "50001")):
        with pytest.raises(SystemExit, match="practice"):
            ceiling.main([*homes, "unused", "1", "1", "1", "1"])


def test_the_share_of_hits_left_and_the_verdict():
    got = np.zeros((40, 1, 2, 2, 2, 2, 4, 2))
    got[..., 0, 1] = 4
    got[..., 3, 1] = 2
    assert ceiling.fall(got[:, 0, 0, 0, 0, 0, 3, 1], got[:, 0, 0, 0, 0, 0, 0, 1]) == (0.5, 0.5, 0.5)
    assert ceiling.table(got).endswith("BUILD THE GUESSER")
    got[0, 0, 0, 1, 0, 1, 3, 1] += 1
    assert ceiling.table(got).endswith("DROP IT")


@pytest.mark.parametrize("told, untold, stops", ((4, 20, True), (5, 20, False), (3, 19, False), (20, 20, True), (19, 19, False), (12, 20, False)))
def test_it_stops_half_way_only_when_it_is_clear_cut(told, untold, stops):
    got = np.zeros((1, 1, 2, 2, 2, 2, 4, 2))
    got[0, 0, 0, :, 0, :, 3, 1], got[0, 0, 0, :, 0, :, 0, 1] = told, untold
    assert ceiling.clear_cut(got) == stops
    got[0, 0, 0, 1, 0, 1, 3, 1] = 0.5 * untold
    assert ceiling.clear_cut(got) == (stops and told >= untold)


def test_the_run_stops_half_way_or_flies_on_and_picks_up_where_it_was(monkeypatch, capsys, tmp_path):
    for stop, homes in ((True, 1), (False, 2), (False, 2)):
        monkeypatch.setattr(ceiling, "clear_cut", lambda _, stop=stop: stop)
        ceiling.main(["29003", "29004", str(tmp_path), "1", "1", "1", "1"])
        said = capsys.readouterr().out
        assert f"{homes} homes flown" in said and len(list(tmp_path.iterdir())) == homes
    monkeypatch.setattr(ceiling, "fly_home", None)
    assert ceiling.try_home((29_004, None, None, tmp_path)).shape == (1, 2, 2, 2, 2, 4, 2)


def test_every_pilot_and_body_flies_its_own_number_of_trips(bodies):
    trips = [[1, 2], [3, 0]]
    got = ceiling.fly_home(29_003, trips, bodies)
    assert np.isfinite(got[..., 0]).sum(0)[0, :, 0, :, 0].tolist() == trips
    assert ceiling.count_home((29_003, 1, bodies["front"]))[:, 0].tolist() == got[0, :, 0, 0, :, 0, 1].tolist()


def test_no_hits_to_compare_is_never_a_win_and_few_hits_are_owned_up_to():
    got = np.zeros((40, 1, 2, 2, 2, 2, 4, 2))
    assert "no hits to compare" in ceiling.table(got) and "\nDROP IT, but" in ceiling.table(got)
    got[:5, ..., 0, 1] = 1
    assert "\nBUILD THE GUESSER, but" in ceiling.table(got)
