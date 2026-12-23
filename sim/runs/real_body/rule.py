"""A hand written pilot for the 36 inch balloon: go forward, back up until she has nearly stopped, turn to the open side, stop the spin, go again.
It sees only what the brain sees: the two distance readings and her own last moves. It guesses her speed and spin from body.json's numbers.
pick(obs) gives a move from 0 to 4, like robot/brain.py. An obs with no last move in it means a new trip, so it forgets the old one."""
import math

import numpy as np
from belfy_env import BACK, FORWARD, IDLE, LEFT, RIGHT
from real_body import BODY, MAX_M, NOMINAL, SLOTS, TICK

NEAR_M, CLEAR_M, STOPPED, NO_SPIN = 1.7, 3.0, 0.03, 0.015
LONGEST = {"brake": 100, "turn": 21, "unspin": 40}
TRUST = 0.15


class Rule:
    def reset(self):
        self.phase, self.count, self.side = "go", 0, RIGHT
        self.ahead = self.aside = self.spin = self.escape = self.escape_turn = 0.0

    def _feel(self, last, was, front, change):
        """Guess her speed and spin after one more tick of her last move, with the firmware reflex in it."""
        power, near = BODY["default_power"], min(was)
        push, turn = power * ((last == FORWARD) - (last == BACK)), power * ((last == RIGHT) - (last == LEFT))
        if last != IDLE:
            if near < BODY["stop_mm"] / 1000 and self.escape <= 0:
                self.escape, self.escape_turn = BODY["escape_ms"] / 1000, BODY["escape_turn"] * (was[1] < was[0])
            if self.escape > 0:
                push, turn = -BODY["escape_power"], self.escape_turn
            elif push > 0 and near < BODY["slow_mm"] / 1000:
                push, turn = push * BODY["slow_share"], turn + BODY["slow_turn"]
        self.escape -= TICK
        self.spin += NOMINAL.spin_top / NOMINAL.spin_up * (turn - self.spin * abs(self.spin) / NOMINAL.spin_top ** 2) * TICK
        c, s = math.cos(self.spin * TICK), math.sin(self.spin * TICK)
        ahead, aside = self.ahead * c - self.aside * s, self.ahead * s + self.aside * c
        slow = NOMINAL.drag * math.hypot(ahead, aside) * TICK
        self.ahead, self.aside = ahead + NOMINAL.thrust * push * TICK - slow * ahead, aside - slow * aside
        if front < BODY["sensor_max_m"] and was[0] < BODY["sensor_max_m"] and abs(change) < 1 and abs(self.spin) < 0.12:
            self.ahead += TRUST * ((was[0] - front) / TICK - self.ahead)

    def _next(self, phase):
        self.phase, self.count = phase, 0

    def pick(self, obs):
        now, old = obs[-len(SLOTS):], obs[-2 * len(SLOTS):-len(SLOTS)]
        seen, did = MAX_M * now[:2], now[4:9]
        if did.any():
            was = MAX_M * old[:2]
            self._feel(int(np.argmax(did)), was, seen[0], now[2])
        else:
            self.reset()
            was = seen
        front, left = np.minimum(seen, was)
        self.count += 1
        if self.phase == "go":
            if min(front, left) >= NEAR_M:
                return FORWARD
            self.side = LEFT if left > front + 0.1 else RIGHT
            self._next("brake")
        if self.phase == "brake":
            if self.ahead > STOPPED and self.count <= LONGEST["brake"]:
                return BACK
            self._next("turn")
        if self.phase == "turn":
            if front <= CLEAR_M and self.count <= LONGEST["turn"]:
                return self.side
            self._next("unspin")
        if abs(self.spin) > NO_SPIN and self.count <= LONGEST["unspin"]:
            return LEFT if self.spin > 0 else RIGHT
        self._next("go")
        return FORWARD
