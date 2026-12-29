"""A careful pilot with a robot vacuum's habits: go straight, brake, turn a random amount, stop the spin, go again.
It grew out of the hand rule on john/household-brain-prototype-1 (rule.py). It gets only the looks her brain gets, front sensor alone or front and left,
and gives one of the same 5 moves. She can't feel her speed, so it adds up her own pushes with body.json's numbers to guess her speed and spin.
think() is plain Python that numba can also compile.
  near: a way with less open floor than this (m) is a wall. per_speed: how much more she needs for each m/s she thinks she flies.
  cruise: she stops pushing at this speed (m/s). Her beam is thin, she is wide and the room's air drifts her, so a surprise touch must be a soft one.
  slow: she backs up until she thinks she flies slower than this (m/s) before she turns. Turning first would send her sideways, where she can't see.
  turn: the most looks a turn lasts. extra: up to this many looks more, picked at random, once the way is open.
  flip: the chance that a new wall changes the side she turns to. still: how little spin (rad/s) is enough to go.
  fade: how fast her guess of her speed goes back to zero (share a look), since touches and air make an old guess wrong.
  coast: near a wall and flying backward faster than this (m/s), she lets go, or her reflex shoves her back over and over.
  stuck, stuck_far: after this many looks with the very same number, or with nothing there, the sensor may be frozen, so it counts as a wall."""
from typing import NamedTuple

import numpy as np
from real_body import BODY, MAX_M, NOMINAL, SLOTS, TICK

IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)
GO, BRAKE, TURN, UNSPIN = range(4)
LOOK = len(SLOTS)
MEMORY = np.dtype([(name, float) for name in ("phase", "count", "side", "extra", "walls", "ahead", "aside", "spin", "escape", "escape_turn", "same", "read", "was", "older")])


class Knobs(NamedTuple):
    near: float = 1.6
    per_speed: float = 4.0
    cruise: float = 0.03
    slow: float = 0.004
    turn: float = 29.0
    extra: float = 14.0
    flip: float = 0.5
    still: float = 0.015
    fade: float = 0.007
    coast: float = -0.025
    stuck: float = 8.0
    stuck_far: float = 160.0


class Body(NamedTuple):
    power: float = BODY["default_power"]
    stop: float = BODY["stop_mm"] / 1000
    escape_s: float = BODY["escape_ms"] / 1000
    escape_power: float = BODY["escape_power"]
    escape_turn: float = BODY["escape_turn"]
    slow: float = BODY["slow_mm"] / 1000
    slow_share: float = BODY["slow_share"]
    slow_turn: float = BODY["slow_turn"]
    far: float = BODY["sensor_max_m"]
    thrust: float = NOMINAL.thrust
    drag: float = NOMINAL.drag
    spin_top: float = NOMINAL.spin_top
    spin_up: float = NOMINAL.spin_up


def think(front, left, was_front, was_left, last, m, k, b, dice):
    """One move. front, left and was_... are this look's and the last look's meters, last is her last move (-1 at the start) and m is her memory."""
    if last < 0:
        m.phase, m.count, m.side, m.extra, m.walls = GO, 0, LEFT, 0, 0
        m.ahead = m.aside = m.spin = m.escape = m.escape_turn = m.same = 0.0
        m.read = m.was = m.older = was_front = front
        was_left = left
    else:
        push, turn, close = b.power * ((last == FORWARD) - (last == BACK)), b.power * ((last == RIGHT) - (last == LEFT)), min(was_front, was_left)
        if last != IDLE:
            if close < b.stop and m.escape <= 0:
                m.escape, m.escape_turn = b.escape_s, b.escape_turn * (was_left < was_front)
            if m.escape > 0:
                push, turn = -b.escape_power, m.escape_turn
            elif push > 0 and close < b.slow:
                push, turn = push * b.slow_share, turn + b.slow_turn
        m.escape -= TICK
        m.spin += b.spin_top / b.spin_up * (turn - m.spin * abs(m.spin) / b.spin_top ** 2) * TICK
        c, s = np.cos(m.spin * TICK), np.sin(m.spin * TICK)
        ahead, aside = m.ahead * c - m.aside * s, m.ahead * s + m.aside * c
        rub = b.drag * np.hypot(ahead, aside) * TICK + k.fade
        m.ahead, m.aside = ahead + b.thrust * push * TICK - rub * ahead, aside - rub * aside
        m.same = m.same + 1 if front == was_front else 0
    m.older, m.was, m.read = m.was, m.read, front
    open_front = min(max(min(m.was, m.read), m.older), max(m.was, m.read))
    if m.same >= (k.stuck_far if front >= b.far else k.stuck):
        open_front = 0.0
    open_left = min(left, was_left)
    m.count += 1
    if m.ahead < k.coast and open_front < b.slow:
        return IDLE
    if m.phase == GO:
        if min(open_front, open_left) >= k.near + k.per_speed * max(m.ahead, 0.0):
            if m.count > 20:
                m.walls = 0
            return FORWARD if m.ahead < k.cruise else IDLE
        if min(left, was_left) < b.far:
            m.side = LEFT if open_left > open_front + 0.1 else RIGHT
        elif m.walls == 0 and dice.random() < k.flip:
            m.side = LEFT + RIGHT - m.side
        m.extra = k.extra * dice.random()
        m.walls += 1
        m.phase, m.count = BRAKE, 0
    if m.phase == BRAKE:
        if m.ahead > k.slow and m.count <= 100:
            return BACK
        m.phase, m.count = TURN, 0
    if m.phase == TURN:
        if open_front > b.far:
            m.extra -= 1
        if m.extra > -1 and m.count <= k.turn:
            return int(m.side)
        m.phase, m.count = UNSPIN, 0
    if abs(m.spin) > k.still and m.count <= 40:
        return LEFT if m.spin > 0 else RIGHT
    m.phase, m.count = GO, 0
    return FORWARD if min(open_front, open_left) >= k.near else IDLE


class Pilot:
    """Flies like robot/brain.py's Brain: reset(), observe(look) and pick(looks). The same seed gives the same trip."""

    def __init__(self, knobs=Knobs(), seed=0):
        self.knobs, self.body, self.seed = knobs, Body(), seed
        self.reset()

    def reset(self):
        self.looks = np.zeros(2 * LOOK, np.float32)
        self._forget()

    def _forget(self):
        self.memory, self.dice = np.zeros(1, MEMORY).view(np.recarray)[0], np.random.default_rng(self.seed)

    def observe(self, look):
        self.looks = np.append(self.looks[LOOK:], np.asarray(look, np.float32))
        return self.looks

    def pick(self, looks):
        """looks ends with the last two looks, oldest first. A look with no last move in it means a new trip, so it forgets the old one."""
        now, before = np.asarray(looks[-LOOK:], float), np.asarray(looks[-2 * LOOK:-LOOK], float)
        did = now[4:9]
        if not did.any():
            self._forget()
        return think(*(MAX_M * now[:2]), *(MAX_M * before[:2]), int(np.argmax(did)) if did.any() else -1, self.memory, self.knobs, self.body, self.dice)
