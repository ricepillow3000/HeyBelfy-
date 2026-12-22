"""Scores each real step on the robot with the same 5-level table the sim uses (sim/python/belfy_reward.py).
score(before, move, after) takes what she felt at two looks in a row and gives (reward, level, reason).
"""
import pathlib
import sys
from typing import NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "sim" / "python"))

from belfy_reward import Events, Knobs, judge

TICK = 0.1
GENTLE = 0.12


class Felt(NamedTuple):
    """What she can really sense at one look.
    distance is how many meters she still has to walk to the nest, read from her map.
    speed is how fast she was flying, in m/s.
    bump means her motion sensor felt a bump since the last look.
    landed means she settled on the nest.
    new_floor is the square meters of floor she saw for the first time. It stays 0 until a look can tell."""
    distance: float
    speed: float
    bump: bool
    landed: bool
    new_floor: float = 0.0


def score(before, move, after):
    """One step's (reward, level, reason). A bump is hard when she was going faster than a soft landing."""
    hard = after.bump and before.speed > GENTLE
    events = Events(TICK, progress=before.distance - after.distance, new_floor=after.new_floor, hit=after.bump, hard=hard, landed=after.landed)
    return judge(events, Knobs())
