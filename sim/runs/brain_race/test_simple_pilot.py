import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body"), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import judge
from fast import FastEnv
from real_body import look, pool
from simple_pilot import Pilot


def looks(*reads):
    out, move, before = np.zeros((4, 10), np.float32), None, None
    for front, left, next_move in reads:
        out = np.vstack([out[1:], look(front, left, move, before)]).astype(np.float32)
        yield out.ravel()
        move, before = next_move, (front, left)


def test_she_goes_when_it_is_clear_and_turns_to_the_open_side_at_a_wall():
    for left, turn in ((0.8, E.RIGHT), (2.9, E.LEFT)):
        pilot = Pilot()
        assert [pilot.pick(obs) for obs in looks((3.5, 2.9, E.FORWARD), (1.2, left, turn))] == [E.FORWARD, turn]


def test_she_backs_up_before_turning_if_she_is_moving():
    pilot, reads = Pilot(), [(2.95 - 0.02 * t, 2.9, E.FORWARD) for t in range(70)]
    moves = [pilot.pick(obs) for obs in looks(*reads)]
    assert moves[0] == E.FORWARD and E.BACK in moves and not {E.LEFT, E.RIGHT} & set(moves[:moves.index(E.BACK)])


def test_a_new_trip_starts_with_a_clean_memory():
    pilot, reads = Pilot(), [(3.5, 2.9, E.FORWARD)] * 60 + [(1.2, 0.8, E.BACK)] * 5
    first = [pilot.pick(obs) for obs in looks(*reads)]
    assert [pilot.pick(obs) for obs in looks(*reads)] == first


def test_she_sees_more_floor_than_the_trained_brain_with_both_sensors(tmp_path):
    both, floor = judge.bodies(["45"], tmp_path)["45"], {"pilot": [], "brain": []}
    for name, floors in floor.items():
        who = judge.player(name)
        for home in pool(range(10_200, 10_220), [0]):
            env, late = FastEnv(homes=[home], air=0.05, body_path=both), False
            obs, _ = env.reset(seed=home["seed"])
            while not late:
                obs, _, _, late, _ = env.step(who.pick(obs))
            floors.append(env.floor_seen())
    assert np.mean(floor["pilot"]) > 1.2 * np.mean(floor["brain"])
