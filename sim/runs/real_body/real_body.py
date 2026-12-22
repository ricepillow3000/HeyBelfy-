"""Prototype 1 in the sim: her real senses, her slow balloon body and the safety reflex in her firmware.

Each look is SLOTS: front and left reading (meters from her skin / MAX_M), how much each changed since the last look
(meters / CHANGE_M, -1 to 1), her last move one-hot (all zero before the first) and bump (a reading under 5 cm).
The brain sees the last STACK looks, oldest first, and picks a move every TICK seconds.

Sensor model, from the Pololu VL53L1X page (pololu.com/product/3415) and the prototype 1 firmware (PR 185):
  confirmed: medium mode reads up to about 3 m in the dark, minimum range 4 cm, 27 degree field of view;
             the firmware sends 9999 mm when nothing is in range and 0 for a broken reading.
  UNCONFIRMED: noise of 2 cm and 5% "nothing in range" dropouts (ST's datasheet tables were not readable here),
             the 3 m limit in room light, broken readings (left out), and both sensors pointing straight out from her center.

Every body number lives in body.json (HB-380). Body, from sim/runs/physics/physics_facts.md (PR 186, all estimates): push THRUST x power along her heading, drag
DRAG x speed^2, turning that winds up to SPIN_TOP rad/s over SPIN_UP s, radius 0.35 m (flaps left out).
Training draws each trip's body from RANGES. Judging uses NOMINAL.
Room air (PR 189's idea): a draft of up to AIR_M m/s whose direction wanders slowly, and drag works on her speed through the air.

Firmware (PR 185): the laptop's move sets power 0.6 (idle = stop, and then no reflex). Under 0.45 m she reverses at
0.6 with a turn for 1.2 s, again while close. Under 0.9 m forward power drops to 30% and she steers right.
Power ramps at 1.5 per second.

Her job: float for TRIP_S seconds, see as much new floor as she can (within SEE_M, not behind a box), never hit hard
(faster than GENTLE m/s into a wall or box). Reward: new floor m2, minus HIT_COST a hard hit, minus FLAP_COST a flapping tick,
minus SPEED_COST for each m/s she flies over GENTLE, every tick, so she learns to keep slow enough that any bump is soft.
"""
import json
import pathlib
from typing import NamedTuple

import belfy_env as E
import body
import homes
import people
import numpy as np
from gymnasium import spaces
from lidar import lidar

MOVES = ("idle", "forward", "back", "left", "right")
SLOTS = ("front", "left", "front_change", "left_change", *(f"did_{m}" for m in MOVES), "bump")
STACK = 4
MAX_M = 4.0
BODY = body.load()
MEDIUM_M = BODY["sensor_max_m"]
NOISE_M = BODY["sensor_noise_m"]
DROPOUT = BODY["sensor_dropout"]
BUMP_M = 0.05
CHANGE_M = 0.1
SEE_M = 1.0
DT = E.DT
SUBSTEPS = 3
TICK = SUBSTEPS * DT
TRIP_S = 180
AIR_M = BODY["draft_m_s"]
HIT_COST = 10.0
FLAP_COST = 0.002
SPEED_COST = 1.0
BODY_R = BODY["trained_radius_m"]
GENTLE = 0.06
POWER = BODY["default_power"]
STOP_M, SLOW_M, ESCAPE_S, RAMP = BODY["stop_mm"] / 1000, BODY["slow_mm"] / 1000, BODY["escape_ms"] / 1000, BODY["ramp_per_s"]
COMMANDS = {E.IDLE: None, E.FORWARD: (POWER, 0.0), E.BACK: (-POWER, 0.0), E.LEFT: (0.0, -POWER), E.RIGHT: (0.0, POWER)}


class Physics(NamedTuple):
    thrust: float
    drag: float
    spin_top: float
    spin_up: float


NOMINAL = Physics(BODY["thrust_m_s2"], BODY["drag_per_m"], BODY["turn_rate_rad_s"], BODY["spin_up_s"])
RANGES = Physics(*(tuple(BODY[k]) for k in ("thrust_range_m_s2", "drag_range_per_m", "turn_rate_range_rad_s", "spin_up_range_s")))


def pool(seeds, levels, crowd=0):
    return [{**h, "boxes": homes.boxes(h).tolist()} for h in (people.add(homes.make_home(s, lv), crowd) for s in seeds for lv in levels)]


def shaken(rng):
    (t0, t1), (d0, d1), (s0, s1), (u0, u1) = RANGES
    return Physics(float(np.exp(rng.uniform(np.log(t0), np.log(t1)))), float(rng.uniform(d0, d1)),
                   float(np.exp(rng.uniform(np.log(s0), np.log(s1)))), float(rng.uniform(u0, u1)))


class Firmware:
    def __init__(self):
        self.power, self.escape, self.escape_turn = np.zeros(2), 0.0, 0.0

    def tick(self, move, front, left, rng):
        want = np.zeros(2)
        if COMMANDS[move] is not None:
            fwd, turn = COMMANDS[move]
            near = min(front, left)
            if near < STOP_M and self.escape <= 0:
                self.escape = ESCAPE_S
                self.escape_turn = 1.0 if left < front else float(rng.choice((-1.0, 1.0)))
            if self.escape > 0:
                fwd, turn = -BODY["escape_power"], BODY["escape_turn"] * self.escape_turn
            elif fwd > 0 and near < SLOW_M:
                fwd, turn = fwd * BODY["slow_share"], turn + BODY["slow_turn"]
            turn = np.clip(turn, -1, 1)
            want = np.clip([fwd + turn, fwd - turn], -1, 1)
        self.escape -= DT
        self.power += np.clip(want - self.power, -RAMP * DT, RAMP * DT)
        return self.power


class RealBodyEnv(E.BlankRoomEnv):
    def __init__(self, homes=None, held_out=False, shake=False, air=0.0):
        """shake draws her body from RANGES and the room's draft from 0 to AIR_M each trip; otherwise the draft is air m/s."""
        super().__init__(homes=homes, held_out=held_out, see_floor=True)
        self.sight, self.shake, self.physics, self.air = SEE_M, shake, NOMINAL, air
        self.observation_space = spaces.Box(-1.0, 1.0, shape=(STACK * len(SLOTS),), dtype=np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed, options=options)
        rng = self.np_random
        self.physics = shaken(rng) if self.shake else NOMINAL
        self.draft = (rng.uniform(0, AIR_M) if self.shake else self.air, rng.uniform(-np.pi, np.pi), rng.uniform(30, 120, 2), rng.uniform(-np.pi, np.pi, 2))
        self.firmware, self.spin, self.ticks, self.clock = Firmware(), 0.0, 0, 0.0
        self.looks = np.zeros((STACK, len(SLOTS)), np.float32)
        self.read = self._read()
        return self._remember(None, None), {}

    def step(self, action):
        move, unseen, hard, rush, before = int(action), self._unseen.sum(), 0, 0.0, self.read
        for _ in range(SUBSTEPS):
            hard += self._fly(self.firmware.tick(move, *self.read, self.np_random)) > GENTLE
            rush += max(np.linalg.norm(self.vel) - GENTLE, 0.0) / SUBSTEPS
            self.read = self._read()
        self._new_floor()
        self.ticks += 1
        new = float((unseen - self._unseen.sum()) * E.FLOOR_CELL ** 2)
        reward = new - HIT_COST * hard - FLAP_COST * (move != E.IDLE) - SPEED_COST * rush
        return self._remember(move, before), reward, False, self.ticks * TICK >= TRIP_S, {"hard": int(hard), "new_floor": new}

    def floor_seen(self):
        return float((~self._unseen).sum() * E.FLOOR_CELL ** 2)

    def _read(self):
        reach = MAX_M + BODY_R
        skin = lidar(self.pos, self.heading, self.room, self.boxes, 8, reach)[:2] * reach - BODY_R
        rng = self.np_random
        return np.where(rng.random(2) < DROPOUT, MAX_M, skin + rng.normal(0.0, NOISE_M, 2))

    def _remember(self, move, before):
        self.looks = np.vstack([self.looks[1:], look(*self.read, move, before)]).astype(np.float32)
        return self.looks.ravel()

    def _fly(self, power):
        p, prev = self.physics, self.pos.copy()
        push, turn = power.mean(), (power[0] - power[1]) / 2
        wind = p.spin_top / p.spin_up
        self.spin += (wind * turn - wind / p.spin_top ** 2 * self.spin * abs(self.spin)) * DT
        self.heading -= self.spin * DT
        ahead = np.array([np.cos(self.heading), np.sin(self.heading)])
        speed, start, periods, phases = self.draft
        angle = start + np.sin(2 * np.pi * self.clock / periods + phases).sum()
        through_air = self.vel - speed * np.array([np.cos(angle), np.sin(angle)])
        self.vel = self.vel + (p.thrust * push * ahead - p.drag * np.linalg.norm(through_air) * through_air) * DT
        self.clock += DT
        self.pos = self.pos + self.vel * DT
        return self._collide(prev)

    def _collide(self, prev):
        """Push her out of walls and boxes, stop her into them, and give the fastest speed she hit anything with."""
        hit = 0.0
        for axis in (0, 1):
            for limit, normal in ((BODY_R, 1.0), (self.room[axis] - BODY_R, -1.0)):
                if (self.pos[axis] - limit) * normal < 0:
                    hit = max(hit, -self.vel[axis] * normal)
                    self.pos[axis] = limit
                    self.vel[axis] = normal * max(self.vel[axis] * normal, 0.0)
        if len(self.boxes):
            for k in np.flatnonzero(E._gaps(self.boxes, self.pos) < BODY_R):
                lo, hi = self.boxes[k, :2], self.boxes[k, 2:]
                away = self.pos - np.clip(self.pos, lo, hi)
                gap = np.linalg.norm(away)
                if gap == 0:
                    continue
                normal = away / gap
                self.pos = self.pos + normal * (BODY_R - gap)
                into = -(self.vel @ normal)
                if into > 0:
                    hit = max(hit, into)
                    self.vel = self.vel + into * normal
            if (E._gaps(self.boxes, self.pos) < BODY_R - 1e-9).any():
                self.pos, self.vel = prev, np.zeros(2)
        return hit


def clean(m):
    return MAX_M if m > MEDIUM_M else min(max(float(m), 0.0), MAX_M)


def look(front_m, left_m, move, before=None):
    """One look from two readings in meters, the last move and the readings one look ago (None at the start)."""
    read = [clean(front_m), clean(left_m)]
    change = [0.0, 0.0] if before is None else [min(max((r - clean(b)) / CHANGE_M, -1.0), 1.0) for r, b in zip(read, before)]
    did = [0] * len(MOVES)
    if move is not None:
        did[move] = 1
    return [m / MAX_M for m in read] + change + did + [float(min(read) < BUMP_M)]


def status_meters(status):
    """Both readings in meters from the body's /status JSON. A sensor that is not ok counts as a wall, like the firmware's broken reading."""
    return [status[name] / 1000 if ok else 0.0 for name, ok in zip(("forward_mm", "angled_mm"), status["tof_ok"])]


def status_look(status, move, before):
    """The laptop's look: this /status, the last move sent and the /status one look ago (None at the start)."""
    return look(*status_meters(status), move, None if before is None else status_meters(before))


def export_brain(model, out):
    policy = model.policy
    layers = [(m, "tanh") for m in policy.mlp_extractor.policy_net if hasattr(m, "weight")] + [(policy.action_net, "none")]
    brain = {"inputs": STACK * len(SLOTS), "n_stack": STACK, "senses": "real_body", "look": len(SLOTS), "slots": list(SLOTS),
             "tick_s": TICK, "layers": [{"w": m.weight.detach().numpy().astype(float).tolist(), "b": m.bias.detach().numpy().astype(float).tolist(), "act": act}
                                        for m, act in layers]}
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(brain, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
