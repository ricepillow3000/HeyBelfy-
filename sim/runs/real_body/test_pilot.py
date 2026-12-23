import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

from pilot import FORWARD, Pilot
from pilot_race import RaceEnv, players, trip
from real_body import MAX_M, SLOTS, RealBodyEnv, look, pool, status_look
from run import run


def flight(pilot, home, steps=300):
    env, moves = RealBodyEnv(homes=[home], air=0.05), []
    looks = [env.reset(seed=home["seed"])[0]]
    for _ in range(steps):
        moves.append(pilot.pick(looks[-1]))
        looks.append(env.step(moves[-1])[0])
    return moves, [stack[-len(SLOTS):] for stack in looks]


def test_the_same_seed_gives_the_same_trip_and_another_seed_a_different_one():
    home = pool([10_003], [0])[0]
    np.random.seed(1)
    first = flight(Pilot(seed=5), home)[0]
    np.random.seed(2)
    assert flight(Pilot(seed=5), home)[0] == first
    assert any(flight(Pilot(seed=s), home)[0] != first for s in (6, 7, 8))


@pytest.mark.parametrize("stuck_at, looks", ((0.0, 10), (0.7, 10), (1.9, 10), (2.8, 10), (MAX_M, 165)))
def test_she_never_keeps_pushing_forward_when_the_front_sensor_is_blind_or_frozen(stuck_at, looks):
    pilot, moves, before = Pilot(), [], None
    for t in range(1200):
        front = 2.5 - 0.01 * t + 0.02 * (t % 3) if t < 40 else stuck_at
        moves.append(pilot.pick(pilot.observe(look(front, MAX_M, moves[-1] if moves else None, before))))
        before = front, MAX_M
    assert FORWARD in moves[:40]
    assert FORWARD not in moves[40 + looks:], f"still pushing at look {max(t for t, m in enumerate(moves) if m == FORWARD)}"


def test_a_front_sensor_that_is_not_fitted_or_not_ok_never_lets_her_push_forward():
    pilot, move, before = Pilot(), None, None
    status = {"forward_mm": 9999, "angled_mm": 9999, "tof_ok": [False, False]}
    for _ in range(300):
        move, before = pilot.pick(pilot.observe(status_look(status, move, before))), status
        assert move != FORWARD


def test_the_laptop_loop_gets_the_same_moves_from_her_looks_alone(tmp_path):
    moves, looks = flight(Pilot(), pool([10_004], [9])[0])
    left, sent = iter(looks), []
    run(Pilot(), lambda: (next(left), None), sent.append, tmp_path / "log", steps=300)
    assert sent[:-1] == moves and len(set(moves)) > 2


def test_the_pilot_and_the_home_never_share_their_dice():
    for seed in range(11_000, 11_020):
        pick = players("pilot", seed)
        pilot = pick.__self__
        pilot.reset()
        assert pilot.dice.random() != np.random.default_rng(seed).random()


def test_no_hard_hit_in_40_random_practice_homes():
    seeds = np.random.default_rng(0).choice(np.arange(10_000, 10_200), 40, replace=False)
    homes = [home for level, some in ((0, seeds[:28]), (9, seeds[28:])) for home in pool(map(int, some), [level])]
    hits = {home["seed"]: trip(RaceEnv(homes=[home]), players("pilot", home["seed"]), home["seed"])[1] for home in homes}
    assert len(hits) == 40 and not any(hits.values()), {seed: n for seed, n in hits.items() if n}
