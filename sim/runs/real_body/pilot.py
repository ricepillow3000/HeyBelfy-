"""A pilot for tight household rooms. rule.py stops, turns and stops her spin before it goes on, which takes 3 quarters of a trip in a furnished home.
This one steers while she floats on, and remembers how far she could see in 16 directions, so it can pick the most open one.
She gets only the two distance readings and her own last moves. From those it guesses her speed, spin and heading with body.json's numbers.
think() is plain Python on the laptop and numba in practice (evolve.py), so both fly the same.
The knobs, all from a json file:
  near: a way with less open floor than this (m) is blocked. per_speed: how much more she needs for each m/s she flies ahead.
  slow: at a blocked way she backs up until she thinks she flies ahead slower than this (m/s). cruise: she stops pushing at this speed (m/s).
  mix: when she wants to push and turn at once, the share of moves that push. cone: she pushes ahead when her way is within this angle (rad).
  back_cone: she pushes backward when her way is within this angle (rad) of straight behind her.
  aim, still: close enough to her way (rad) and slow enough a spin (rad/s) to stop steering.
  turn_cost: how much farther (m) a way straight behind her must be open to be worth the turn. side: how much a blocked way beside it counts.
  away: how much she likes ways that lead off from where she has been (m). unknown: how open she thinks a way is before she looked (m).
  forget: how fast an old look fades back to unknown (share a tick). patience: she picks a way again after this many ticks.
  trust, air: how much a changing front reading fixes her guess of her speed and of the room's air.
  guard: pushed backward or sideways faster than this (m/s), she pushes back or turns to face it."""
import json
import math
import pathlib

import numpy as np
from real_body import BODY, NOMINAL, SLOTS

START = {"near": 1.0, "per_speed": 5.0, "slow": 0.01, "cruise": 0.08, "mix": 0.5, "cone": 1.0, "back_cone": 0.0, "aim": 0.15, "still": 0.03, "turn_cost": 1.0,
         "side": 0.3, "away": 0.5, "unknown": 1.5, "forget": 0.0, "patience": 40, "trust": 0.15, "air": 0.0, "guard": 0.5}
KNOBS = tuple(START)
BODY_NUMBERS = np.array([*(BODY[k] for k in ("default_power", "stop_mm", "escape_ms", "escape_power", "escape_turn", "slow_mm", "slow_share", "slow_turn", "sensor_max_m")), *NOMINAL], float)
WAYS, FIRST = 16, 17
STATE = FIRST + WAYS
IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)


def think(looks, s, knobs, numbers):
    """One move from what the brain sees. s is her memory from tick to tick, changed in place."""
    def wrap(angle):
        return (angle + math.pi) % (2 * math.pi) - math.pi

    near, per_speed, slow, cruise, mix, cone, back_cone, aim, still, turn_cost, side, away, unknown, forget, patience, trust, air, guard = knobs
    power, stop, escape_ms, escape_power, escape_turn, slow_mm, slow_share, slow_turn, far, thrust, drag, spin_top, spin_up = numbers
    tick, front, left, last = 0.3, 4.0 * float(looks[-10]), 4.0 * float(looks[-9]), -1
    was_front, was_left = 4.0 * float(looks[-20]), 4.0 * float(looks[-19])
    for m in range(5):
        if looks[-6 + m] > 0:
            last = m
    if last < 0:
        s[:] = 0.0
        s[FIRST:] = unknown
        s[1] = patience
        was_front, was_left = front, left
    else:
        ahead, aside, spin, air_ahead, air_aside = s[3], s[4], s[5], s[6], s[7]
        push, turn, close = power * ((last == FORWARD) - (last == BACK)), power * ((last == RIGHT) - (last == LEFT)), min(was_front, was_left)
        if last != IDLE:
            if close < stop / 1000 and s[8] <= 0:
                s[8], s[9] = escape_ms / 1000, escape_turn * (was_left < was_front)
            if s[8] > 0:
                push, turn = -escape_power, s[9]
            elif push > 0 and close < slow_mm / 1000:
                push, turn = push * slow_share, turn + slow_turn
        s[8] -= tick
        spin += spin_top / spin_up * (turn - spin * abs(spin) / spin_top ** 2) * tick
        c, n = math.cos(spin * tick), math.sin(spin * tick)
        ahead, aside = ahead * c - aside * n, ahead * n + aside * c
        air_ahead, air_aside = air_ahead * c - air_aside * n, air_ahead * n + air_aside * c
        through, across = ahead - air_ahead, aside - air_aside
        rub = drag * math.sqrt(through * through + across * across) * tick
        ahead, aside = ahead + thrust * push * tick - rub * through, aside - rub * across
        if abs(spin) < 0.12 and front < far and was_front < far and abs(looks[-8]) < 1:
            off = (was_front - front) / tick - ahead
            ahead, air_ahead = ahead + trust * off, air_ahead + air * off
        s[3], s[4], s[5], s[6], s[7], s[10] = ahead, aside, spin, air_ahead, air_aside, wrap(s[10] - spin * tick)
    front, left, ahead, aside, spin, heading = min(front, was_front), min(left, was_left), s[3], s[4], s[5], s[10]
    east, north = ahead * math.cos(heading) - aside * math.sin(heading), ahead * math.sin(heading) + aside * math.cos(heading)
    s[0] += 1
    s[1] += 1
    s[11], s[12] = s[11] + east * tick, s[12] + north * tick
    s[13], s[14] = s[13] + (s[11] - s[13]) / s[0], s[14] + (s[12] - s[14]) / s[0]
    one = 2 * math.pi / WAYS
    for k in range(WAYS):
        s[FIRST + k] = min(max(s[FIRST + k] - (east * math.cos(k * one) + north * math.sin(k * one)) * tick, 0.0), 4.0)
        s[FIRST + k] += forget * (unknown - s[FIRST + k])
    here = int(round(heading / one)) % WAYS
    s[FIRST + here], s[FIRST + (here + WAYS // 8) % WAYS] = front, left
    need = near + per_speed * max(ahead, 0.0)
    if s[1] >= patience or s[FIRST + int(s[2])] < need:
        gone = max(math.hypot(s[11] - s[13], s[12] - s[14]), 0.5)
        best, s[1] = -1e9, 0
        for k in range(WAYS):
            open_, beside = s[FIRST + k], min(s[FIRST + (k + 1) % WAYS], s[FIRST + (k - 1) % WAYS])
            off = (math.cos(k * one) * (s[11] - s[13]) + math.sin(k * one) * (s[12] - s[14])) / gone
            good = open_ + side * min(beside - open_, 0.0) - turn_cost * abs(wrap(k * one - heading)) / math.pi + away * off
            if good > best:
                best, s[2] = good, k
    way = wrap(s[2] * one - heading)
    if abs(aside) > guard:
        way = math.pi / 2 if aside > 0 else -math.pi / 2
    slack = way + spin * abs(spin) * spin_up / (2 * power * spin_top)
    steer = 0 if abs(way) < aim and abs(spin) < still else LEFT if slack > 0 else RIGHT
    push = IDLE
    if ahead < -guard:
        push = FORWARD
    elif front < need:
        push = BACK if ahead > slow else IDLE
    elif abs(way) < cone:
        push = FORWARD if ahead < cruise else IDLE
    if push == IDLE and math.pi - abs(way) < back_cone and s[FIRST + (here + WAYS // 2) % WAYS] > near:
        push = BACK if ahead > -cruise else IDLE
    if push and steer:
        s[15] += mix
        if s[15] < 1:
            return steer
        s[15] -= 1
        return push
    return push + steer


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
