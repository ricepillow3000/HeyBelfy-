"""Prototype 1 in the sim: her real senses, her slow balloon body and the safety reflex in her firmware.

Each look is SLOTS: front and left reading (meters from her skin / MAX_M), how much each changed since the last look
(meters / CHANGE_M, -1 to 1), her last move one-hot (all zero before the first) and bump (a reading under 5 cm).
The brain sees the last STACK looks, oldest first, and picks a move every TICK seconds.

Sensor model, from the Pololu VL53L1X page (pololu.com/product/3415) and the prototype 1 firmware (PR 185):
  confirmed: medium mode reads up to about 3 m in the dark, minimum range 4 cm, 27 degree field of view;
             the firmware sends 9999 mm when nothing is in range and 0 for a broken reading.
  UNCONFIRMED: noise of 2 cm and 5% "nothing in range" dropouts (ST's datasheet tables were not readable here),
             the 3 m limit in room light, broken readings (left out), and both sensors pointing straight out from the
             middle of her front balloon.
  A sensor body.json says isn't fitted reads 9999 mm like the real board's, so her reflex ignores it, and her brain gets
  what the laptop makes of it (sensed, HB-391).

Every body number lives in body.json (HB-380), and an env can fly a copy of it instead (body_path). Body, from
sim/runs/physics/physics_facts.md (PR 186, all estimates) scaled to her balloons by balloon.py (HB-384): push thrust x power
along her heading, drag x speed^2, turning that winds up to spin_top rad/s over spin_up s. From above, every balloon is a
circle of one balloon's radius sitting where body.py's body_offsets_m puts it along her heading, so side by side she is
long and her back balloon swings when she turns (flaps left out). Training draws each trip's body from the body's ranges.
Judging uses its middle numbers.
Room air (PR 189's idea): a draft of up to draft_m_s whose direction wanders slowly, and drag works on her speed through the air.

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
from room_air import RoomAir

MOVES = ("idle", "forward", "back", "left", "right")
SLOTS = ("front", "left", "front_change", "left_change", *(f"did_{m}" for m in MOVES), "bump")
STACK = 4
MAX_M = 4.0
BODY = body.load()
MEDIUM_M = BODY["sensor_max_m"]
BUMP_M = 0.05
BLIND_POWER = 0.3
CHANGE_M = 0.1
SEE_M = 1.0
DT = E.DT
SUBSTEPS = 3
TICK = SUBSTEPS * DT
TRIP_S = 180
HIT_COST = 10.0
FLAP_COST = 0.002
SPEED_COST = 1.0
BODY_R = BODY["body_radius_m"]
GENTLE = 0.06
DIRECTIONS = {E.IDLE: None, E.FORWARD: (1, 0), E.BACK: (-1, 0), E.LEFT: (0, -1), E.RIGHT: (0, 1)}


class Physics(NamedTuple):
    thrust: float
    drag: float
    spin_top: float
    spin_up: float


def physics(values):
    """The middle body and the training ranges from a body.json's values."""
    middle = ("thrust_m_s2", "drag_per_m", "turn_rate_rad_s", "spin_up_s")
    ranges = ("thrust_range_m_s2", "drag_range_per_m", "turn_rate_range_rad_s", "spin_up_range_s")
    return Physics(*(values[k] for k in middle)), Physics(*(tuple(values[k]) for k in ranges))


NOMINAL, RANGES = physics(BODY)


def pool(seeds, levels, crowd=0):
    return [{**h, "boxes": homes.boxes(h).tolist()} for h in (people.add(homes.make_home(s, lv), crowd) for s in seeds for lv in levels)]


def shaken(rng, ranges=RANGES):
    (t0, t1), (d0, d1), (s0, s1), (u0, u1) = ranges
    return Physics(float(np.exp(rng.uniform(np.log(t0), np.log(t1)))), float(rng.uniform(d0, d1)),
                   float(np.exp(rng.uniform(np.log(s0), np.log(s1)))), float(rng.uniform(u0, u1)))


class Firmware:
    def __init__(self, values=BODY):
        self.body = values
        self.power, self.escape, self.escape_turn = np.zeros(2), 0.0, 0.0

    def tick(self, move, front, left, rng):
        b, want = self.body, np.zeros(2)
        if DIRECTIONS[move] is not None:
            fwd, turn = (b["default_power"] * d for d in DIRECTIONS[move])
            near = min(front, left)
            if near < b["stop_mm"] / 1000 and self.escape <= 0:
                self.escape = b["escape_ms"] / 1000
                self.escape_turn = 1.0 if left < front else float(rng.choice((-1.0, 1.0)))
            if self.escape > 0:
                fwd, turn = -b["escape_power"], b["escape_turn"] * self.escape_turn
            elif fwd > 0 and near < b["slow_mm"] / 1000:
                fwd, turn = fwd * b["slow_share"], turn + b["slow_turn"]
            if not b["front_present"]:
                fwd = min(fwd, BLIND_POWER)
            turn = np.clip(turn, -1, 1)
            want = np.clip([fwd + turn, fwd - turn], -1, 1)
        self.escape -= DT
        ramp = b["ramp_per_s"] * DT
        self.power += np.clip(want - self.power, -ramp, ramp)
        return self.power


class RealBodyEnv(E.BlankRoomEnv):
    def __init__(self, homes=None, held_out=False, shake=False, air=0.0, body_path=None, swirl=False):
        """shake draws her body from its ranges and the room's draft from 0 to draft_m_s each trip; otherwise the draft is air m/s.
        body_path flies a copy of body.json instead of the one next to this file.
        swirl turns the draft at the walls of each room, like real air (room_air.py), instead of one wind through the whole house."""
        super().__init__(homes=homes, held_out=held_out, see_floor=True)
        self.body = body.load(body_path)
        self.radius, self.offsets = self.body["body_radius_m"], self.body["body_offsets_m"]
        self.aims = 0.0, np.radians(self.body["sensor2_left_deg"])
        self.nominal, self.ranges = physics(self.body)
        self.sight, self.shake, self.physics, self.air, self.swirl = SEE_M, shake, self.nominal, air, swirl
        self.fitted = (self.body["front_present"], self.body["left_present"])
        self.observation_space = spaces.Box(-1.0, 1.0, shape=(STACK * len(SLOTS),), dtype=np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed, options=options)
        rng = self.np_random
        spots = [(self.pos - d * np.array([np.cos(h), np.sin(h)]), h) for d in (0.0, *self.offsets) for h in self.heading + np.arange(16) * np.pi / 8]
        spots += [(self.pos + d * np.array([np.cos(a), np.sin(a)]), self.heading) for d in np.arange(1, 8) * 0.05 for a in np.arange(16) * np.pi / 8]
        spot = next(((p, h) for p, h in spots if not self._inside(p, h)), None)
        if spot is None:
            raise ValueError(f"she has no free spot to start near {self.pos.round(2)} in this {self.room} m room, reset seed {seed}")
        self.pos, self.heading = spot
        self._unseen[:] = True
        self._new_floor()
        self.physics = shaken(rng, self.ranges) if self.shake else self.nominal
        self.draft = (rng.uniform(0, self.body["draft_m_s"]) if self.shake else self.air, rng.uniform(-np.pi, np.pi), rng.uniform(30, 120, 2), rng.uniform(-np.pi, np.pi, 2))
        if self.swirl:
            home = next((h for h in self.homes or () if h.get("map") is self._dmap), {"rooms": [[0, 0, *self.room]]})
            self.room_air = RoomAir(home["rooms"], self.draft[0], rng.spawn(1)[0], self.radius)
        self.firmware, self.spin, self.ticks, self.clock = Firmware(self.body), 0.0, 0, 0.0
        self.looks = np.zeros((STACK, len(SLOTS)), np.float32)
        self.read = self._read()
        return self._remember(None, None), {}

    def step(self, action):
        move, unseen, hard, rush, before = int(action), self._unseen.sum(), 0, 0.0, self.read
        if self.swirl:
            self.draft = self.room_air.draft(self.pos, self.clock)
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

    def _balloons(self, pos, heading):
        return pos + np.outer(self.offsets, [np.cos(heading), np.sin(heading)])

    def _inside(self, pos, heading):
        r, balloons = self.radius - 1e-9, self._balloons(pos, heading)
        if ((balloons < r) | (balloons > self.room - r)).any():
            return True
        return bool(len(self.boxes)) and any((E._gaps(self.boxes, b) < r).any() for b in balloons)

    def gaps(self, wobble=0.0):
        """True meters from her skin to whatever sensor 1 (her nose) and sensor 2 (sensor2_left_deg to her left) point at, wobble radians off."""
        reach, nose = MAX_M + self.radius, self._balloons(self.pos, self.heading)[0]
        return np.array([lidar(nose, self.heading + wobble + aim, self.room, self.boxes, 1, reach)[0] for aim in self.aims]) * reach - self.radius

    def _read(self):
        rng = self.np_random
        seen = np.where(rng.random(2) < self.body["sensor_dropout"], MAX_M, self.gaps() + rng.normal(0.0, self.body["sensor_noise_m"], 2))
        return np.where(self.fitted, seen, self.body["sensor_far_mm"] / 1000)

    def _remember(self, move, before):
        seen = None if before is None else sensed(before, self.fitted)
        self.looks = np.vstack([self.looks[1:], look(*sensed(self.read, self.fitted), move, seen, self.body["sensor_max_m"])]).astype(np.float32)
        return self.looks.ravel()

    def _fly(self, power):
        if body.spare_g(self.body) < 0:
            return 0.0
        p, prev, facing = self.physics, self.pos.copy(), self.heading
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
        return self._collide(prev, facing)

    def _collide(self, prev, facing):
        """Push her out of walls and boxes, stop her into them, and give the fastest speed any balloon hit anything with.
        A balloon away from her middle also moves with her spin, and a swing into something stops the spin.
        If she can't be pushed clear, she goes back to where and how she was, and stops."""
        hit, r = 0.0, self.radius
        ahead = np.array([np.cos(self.heading), np.sin(self.heading)])
        for d in self.offsets:
            swing = d * self.spin * np.array([ahead[1], -ahead[0]])
            for axis in (0, 1):
                for limit, normal in ((r, 1.0), (self.room[axis] - r, -1.0)):
                    middle = self.pos[axis] + d * ahead[axis]
                    if (middle - limit) * normal < 0:
                        hit = max(hit, -(self.vel[axis] + swing[axis]) * normal)
                        self.pos[axis] += limit - middle
                        self.vel[axis] = normal * max(self.vel[axis] * normal, 0.0)
                        if swing[axis] * normal < 0:
                            self.spin = 0.0
            if len(self.boxes):
                middle = self.pos + d * ahead
                for k in np.flatnonzero(E._gaps(self.boxes, middle) < r):
                    lo, hi = self.boxes[k, :2], self.boxes[k, 2:]
                    away = middle - np.clip(middle, lo, hi)
                    gap = np.linalg.norm(away)
                    if gap == 0:
                        continue
                    normal = away / gap
                    self.pos, middle = self.pos + normal * (r - gap), middle + normal * (r - gap)
                    into = -(self.vel @ normal)
                    hit = max(hit, into - swing @ normal)
                    if into > 0:
                        self.vel = self.vel + into * normal
                    if swing @ normal < 0:
                        self.spin = 0.0
        if self._inside(self.pos, self.heading):
            self.pos, self.heading, self.vel, self.spin = prev, facing, np.zeros(2), 0.0
        return hit


def clean(m, far=MEDIUM_M):
    return MAX_M if m > far else min(max(float(m), 0.0), MAX_M)


def look(front_m, left_m, move, before=None, far=MEDIUM_M):
    """One look from two readings in meters, the last move and the readings one look ago (None at the start).
    A reading past far meters, the sensor's reach, counts as nothing there."""
    read = [clean(front_m, far), clean(left_m, far)]
    change = [0.0, 0.0] if before is None else [min(max((r - clean(b, far)) / CHANGE_M, -1.0), 1.0) for r, b in zip(read, before)]
    did = [0] * len(MOVES)
    if move is not None:
        did[move] = 1
    return [m / MAX_M for m in read] + change + did + [float(min(read) < BUMP_M)]


def sensed(meters, ok):
    """What her brain gets from each reading in meters. A front sensor that is not ok counts as a wall, like the firmware's broken
    reading. A left sensor that is not ok counts as nothing there, like her reflex treats the 9999 a missing one sends."""
    return [meters[0] if ok[0] else 0.0, meters[1] if ok[1] else MAX_M]


def status_meters(status):
    """Both readings in meters from the body's /status JSON, through sensed."""
    return sensed([status[name] / 1000 for name in ("forward_mm", "angled_mm")], status["tof_ok"])


def status_look(status, move, before, far=MEDIUM_M):
    """The laptop's look: this /status, the last move sent and the /status one look ago (None at the start). far is her sensors' reach."""
    return look(*status_meters(status), move, None if before is None else status_meters(before), far)


def check_brain(path):
    """Refuses a brain file made for another tick, stack, look or slot order than this body's."""
    brain = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    ours = {"tick_s": TICK, "n_stack": STACK, "look": len(SLOTS), "slots": list(SLOTS)}
    wrong = [f"{key} {brain.get(key)!r}, not {value!r}" for key, value in ours.items() if brain.get(key) != value]
    if wrong:
        raise ValueError(f"{path} was made for another body: {', '.join(wrong)}")


def export_brain(model, out):
    policy = model.policy
    layers = [(m, "tanh") for m in policy.mlp_extractor.policy_net if hasattr(m, "weight")] + [(policy.action_net, "none")]
    brain = {"inputs": STACK * len(SLOTS), "n_stack": STACK, "senses": "real_body", "look": len(SLOTS), "slots": list(SLOTS),
             "tick_s": TICK, "layers": [{"w": m.weight.detach().numpy().astype(float).tolist(), "b": m.bias.detach().numpy().astype(float).tolist(), "act": act}
                                        for m, act in layers]}
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(brain, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
