"""The simple pilot: go forward, brake, turn to the open side, stop the spin, go again. Copied from john/household-brain-prototype-1 at 408893d,
the one every old "simple pilot" number comes from. The newer pilot.py on that branch is a half done rewrite that hits more.
She still gets only the two distance readings and her own last moves. The guess of the air comes from how her reading changes against how it should have changed.
The knobs, all from a json file:
  near_front, near_left: closer than this (m) she stops going ahead. per_speed: how much sooner for each m/s she thinks she flies ahead.
  slow: she brakes until she thinks she flies ahead slower than this (m/s), for at most brake_ticks.
  again: while turning, thinking she flies ahead faster than this (m/s) makes her brake again.
  clear, turn_ticks: she turns until the front reads this far (m), or for this many ticks. margin: how much farther the left must read to turn left.
  still, unspin_ticks: she stops her spin down to this (rad/s), for at most this many ticks.
  trust, trust_left: how much a changing front or left reading fixes her guess of her speed. air, air_left: how much it fixes her guess of the air.
  drift: sliding sideways faster than this (m/s), she turns to look where she is going, for at most drift_ticks."""
import json
import math
import pathlib

import numpy as np
from real_body import BODY, NOMINAL, SLOTS

KNOBS = ("near_front", "near_left", "per_speed", "slow", "brake_ticks", "again", "clear", "turn_ticks", "margin", "still", "unspin_ticks",
         "trust", "trust_left", "air", "air_left", "drift", "drift_ticks")
START = {"near_front": 1.7, "near_left": 1.7, "per_speed": 0.0, "slow": 0.03, "brake_ticks": 100, "again": 9.0, "clear": 3.0, "turn_ticks": 21, "margin": 0.1,
         "still": 0.015, "unspin_ticks": 40, "trust": 0.15, "trust_left": 0.0, "air": 0.0, "air_left": 0.0, "drift": 9.0, "drift_ticks": 0}
BODY_NUMBERS = np.array([*(BODY[k] for k in ("default_power", "stop_mm", "escape_ms", "escape_power", "escape_turn", "slow_mm", "slow_share", "slow_turn", "sensor_max_m")), *NOMINAL], float)
STATE = 13
GO, BRAKE, TURN, UNSPIN, LOOK = range(5)
IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)


def think(obs, s, knobs, numbers):
    """One move from what the brain sees. s is her memory from tick to tick, changed in place."""
    near_front, near_left, per_speed, slow, brake_ticks, again, clear, turn_ticks, margin, still, unspin_ticks, trust, trust_left, air, air_left, drift, drift_ticks = knobs
    power, stop, escape_ms, escape_power, escape_turn, slow_mm, slow_share, slow_turn, far, thrust, drag, spin_top, spin_up = numbers
    tick, front, left = 0.3, 4.0 * float(obs[-10]), 4.0 * float(obs[-9])
    was_front, was_left, last = 4.0 * float(obs[-20]), 4.0 * float(obs[-19]), -1
    for m in range(5):
        if obs[-6 + m] > 0:
            last = m
    if last < 0:
        s[:] = 0.0
        s[2] = RIGHT
        was_front, was_left = front, left
    else:
        ahead, aside, spin, air_ahead, air_aside = s[3], s[4], s[5], s[6], s[7]
        push, turn, near = power * ((last == FORWARD) - (last == BACK)), power * ((last == RIGHT) - (last == LEFT)), min(was_front, was_left)
        if last != IDLE:
            if near < stop / 1000 and s[8] <= 0:
                s[8], s[9] = escape_ms / 1000, escape_turn * (was_left < was_front)
            if s[8] > 0:
                push, turn = -escape_power, s[9]
            elif push > 0 and near < slow_mm / 1000:
                push, turn = push * slow_share, turn + slow_turn
        s[8] -= tick
        spin += spin_top / spin_up * (turn - spin * abs(spin) / spin_top ** 2) * tick
        c, n = math.cos(spin * tick), math.sin(spin * tick)
        ahead, aside = ahead * c - aside * n, ahead * n + aside * c
        air_ahead, air_aside = air_ahead * c - air_aside * n, air_ahead * n + air_aside * c
        through, across = ahead - air_ahead, aside - air_aside
        rub = drag * math.sqrt(through * through + across * across) * tick
        ahead, aside = ahead + thrust * push * tick - rub * through, aside - rub * across
        if abs(spin) < 0.12:
            if front < far and was_front < far and abs(obs[-8]) < 1:
                off = (was_front - front) / tick - ahead
                ahead, air_ahead = ahead + trust * off, air_ahead + air * off
            if left < far and was_left < far and abs(obs[-7]) < 1:
                off = ((was_left - left) / tick - (ahead + aside) * math.sqrt(0.5)) * math.sqrt(0.5)
                ahead, aside, air_ahead, air_aside = ahead + trust_left * off, aside + trust_left * off, air_ahead + air_left * off, air_aside + air_left * off
        s[3], s[4], s[5], s[6], s[7] = ahead, aside, spin, air_ahead, air_aside
    front, left = min(front, was_front), min(left, was_left)
    s[1] += 1
    if s[0] in (GO, TURN) and abs(s[4]) > drift and s[10] <= 0:
        s[0], s[1], s[2] = LOOK, 0, LEFT if s[4] > 0 else RIGHT
    s[10] -= 1
    if s[0] == LOOK:
        if abs(s[4]) > drift / 2 and s[1] <= drift_ticks:
            return int(s[2])
        s[0], s[1], s[10] = UNSPIN, 0, 2 * drift_ticks
    if s[0] == GO:
        sooner = per_speed * max(s[3], 0.0)
        if front >= near_front + sooner and left >= near_left + sooner:
            return FORWARD
        s[0], s[1], s[2] = BRAKE, 0, LEFT if left > front + margin else RIGHT
    if s[0] == TURN and s[3] > again:
        s[0], s[1] = BRAKE, 0
    if s[0] == BRAKE:
        if s[3] > slow and s[1] <= brake_ticks:
            return BACK
        s[0], s[1] = TURN, 0
    if s[0] == TURN:
        if front <= clear and s[1] <= turn_ticks:
            return int(s[2])
        s[0], s[1] = UNSPIN, 0
    if abs(s[5]) > still and s[1] <= unspin_ticks:
        return LEFT if s[5] > 0 else RIGHT
    s[0], s[1] = GO, 0
    return FORWARD


class Pilot:
    """Flies like robot/brain.py's Brain: reset(), observe(look) and pick(looks), so robot/run.py can fly it on the laptop."""

    def __init__(self, path=None):
        knobs = START if path is None else json.loads(pathlib.Path(path).read_text(encoding="utf-8"))["knobs"]
        if sorted(knobs) != sorted(KNOBS) or not all(type(v) in (int, float) and math.isfinite(v) for v in knobs.values()):
            raise ValueError(f"{path} needs one real number for each of {', '.join(KNOBS)}")
        self.knobs, self.memory = np.array([knobs[k] for k in KNOBS], float), np.zeros(STATE)
        self.reset()

    def reset(self):
        self.looks = np.zeros(2 * len(SLOTS), np.float32)

    def observe(self, look):
        self.looks = np.append(self.looks[len(SLOTS):], np.asarray(look, np.float32))
        return self.looks

    def pick(self, looks):
        return think(looks, self.memory, self.knobs, BODY_NUMBERS)
