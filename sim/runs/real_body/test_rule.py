import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import score
from fast import FastEnv
from real_body import look, pool
from rule import Rule


def looks(*reads):
    out, move, before = np.zeros((4, 10), np.float32), None, None
    for front, left, next_move in reads:
        out = np.vstack([out[1:], look(front, left, move, before)]).astype(np.float32)
        yield out.ravel()
        move, before = next_move, (front, left)


def test_she_goes_when_it_is_clear_and_turns_to_the_open_side_at_a_wall():
    for left, turn in ((0.8, E.RIGHT), (2.9, E.LEFT)):
        rule = Rule()
        assert [rule.pick(obs) for obs in looks((3.5, 2.9, E.FORWARD), (1.2, left, turn))] == [E.FORWARD, turn]


def test_she_backs_up_before_turning_if_she_is_moving():
    rule, reads = Rule(), [(2.95 - 0.02 * t, 2.9, E.FORWARD) for t in range(70)]
    moves = [rule.pick(obs) for obs in looks(*reads)]
    assert moves[0] == E.FORWARD and E.BACK in moves and not {E.LEFT, E.RIGHT} & set(moves[:moves.index(E.BACK)])


def test_a_new_trip_starts_with_a_clean_memory():
    rule, reads = Rule(), [(3.5, 2.9, E.FORWARD)] * 60 + [(1.2, 0.8, E.BACK)] * 5
    first = [rule.pick(obs) for obs in looks(*reads)]
    assert [rule.pick(obs) for obs in looks(*reads)] == first


def test_she_sees_more_floor_than_the_trained_brain_on_practice_houses():
    brain, floor = score.load(score.BRAIN), {}
    for name, pick in (("rule", Rule().pick), ("brain", brain.pick)):
        floor[name] = np.mean([score.trip(h, lambda obs, rng: pick(obs), False, {"air": 0.05}, FastEnv)[0] for h in pool(range(10_200, 10_220), [0])])
    assert floor["rule"] > 1.2 * floor["brain"]
