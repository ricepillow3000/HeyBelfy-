"""Prototype 1 in the sim: her real senses, her slow balloon body and the safety reflex in her firmware.

Each look is SLOTS: front and left reading (meters from her skin / MAX_M), how much each changed since the last look
(meters / CHANGE_M, -1 to 1), her last move one-hot (all zero before the first) and bump (a reading under 5 cm).
The brain sees the last STACK looks, oldest first, and picks a move every TICK seconds.

Sensor model, from the Pololu VL53L1X page (pololu.com/product/3415) and the prototype 1 firmware (PR 185):
  confirmed: medium mode reads up to about 3 m in the dark, minimum range 4 cm, a view 27 degrees corner to corner,
             from the maker's sheet (ST DS12385 rev 8). How it's turned on her nose is a guess;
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
Home air (real_air=True): home_air.py's air instead, which goes round walls and carries her. AIR.md has the rule. It's looked up once a TICK, for
where she'll be SOON, the middle of its steps. Looked up at the start, the air she feels is 0.1 s old on average, and she spirals out of every swirl.

Firmware (PR 185): the laptop's move sets power 0.6 (idle = stop, and then no reflex). Under 0.45 m she reverses at
0.6 with a turn for 1.2 s, again while close. Under 0.9 m forward power drops to 30% and she steers right.
Power ramps at 1.5 per second.

Like the chip (like_chip=True, 2026-12-23): six things her real program (belfy_pico.ino) does that the body above doesn't. It's off unless
asked for, so every saved flight still flies the same.
  Push grows with her flap power to the power of curve. That's a GUESS, nobody has measured it: from 1, straight, to 2, squared, because a
  flap at 60% power swings 60% as fast. The middle body uses 2. It's drawn whenever her body is.
  Her push fades as she moves, because her flaps row. That's a GUESS too, worked out, not measured. A bit of flap x of the way out moves
  through the air at tip * x - wind and pushes like a flat plate, with the square of that. Added up along the flap it's
  (|tip - wind|^3 - |wind|^3) / (3 tip). belfy_pico.ino swings a flap 80 degrees back in 35% of the time and forward again in 65%,
  1.2 times a second. The tip is 18.5 cm from the hinge (layout.json), so it does 0.185 x 1.396 x 1.2 = 0.31 m/s over 0.35, then over 0.65.
  MJ's drawing puts the motors 50 and 130 degrees around her, so a flap only meets part of her own wind. That's as if it swung 1.26 times
  faster (the average of sin over the average of sin squared, from 10 to 90 degrees), 0.39 m/s. Stiff flaps stop pushing at 8.3 cm/s and
  drag when they're stopped. In a turn they meet the wind 0.54 m from her middle, so she can't turn faster than about 0.15 rad/s.
  fold is how much flap is left when it swings ahead, the slow way when she flies forward, from 1, stiff, to 0, folded flat. It's drawn
  whenever her body is. The middle body is stiff: one rod holds the film along the top and one down the motor end, so the wind bends it the
  same both ways. Less drag on the way back also means more push standing still, so one number moves both. Folded flat she pushes 2.2 times
  as hard, up to 56 cm/s. A strong body folds less, so none pushes harder than the top of thrust_range_m_s2.
  Film that folds one way folds when she backs up too. Below about 0.54 "back" pushes her ahead, so backing off doesn't save her. Turning
  away doesn't either, because it pushes her ahead harder than "back" does. Always forward in 400 furnished homes, in 0 to 0.10 m/s air, hit
  hard this often in 100 trips, at fold 0.5, 0.25 and 0: 22, 48 and 113 backing off, 28, 55 and 98 turning, 11, 16 and 22 if her flaps stop
  at 0.9 m. Her board backs off, so this does too.
  Each sensor looks 25 times a second, not 10. One bad look backs her off, and her brain gets the last look.
  Each sensor sees the nearest thing in a cone, not a thin line, starting at her skin. sensor_fov_deg is corner to corner, so the cone is
  19.3 degrees side to side if the sensor is taped on level, and up to 27 if it's turned. Nobody knows how, so that's a GUESS too: the middle body is
  level, and each sensor's cone is drawn from 19.3 to 27 whenever her body is.
  Her flaps stop when her front sensor has said nothing, or only 0, for quiet_ms (her brain then reads 0, like sensed says), when no move
  has landed for quiet_ms, or for good at flat_at, the second her battery gets too low.
  A move lands 22 ms plus wifi_delay_ms late, a GUESS drawn from 0 to twice that whenever her body is. The laptop asks twice, so a move is
  only missed when wifi_loss_rate strikes twice, in her answer or in the move. A second try landing 0.15 s later isn't in here.
  Backing off counts whole steps: 12, not 13.
True nose (true_nose=True): her sensors read like ../sim_to_real/sensor.py. The real chip gives the average of all the light in its view, not
the nearest thing. It's off unless asked for, and it takes the place of the cone, sensor_noise_m and sensor_dropout. new_nose() draws the chip and the
room's light (eye), and how shiny the walls and things are (shine), again each trip from sensor.py's ranges, which are mostly guesses. nose_fixed sets
any of them to one value and leaves the others as drawn, like nose_fixed={"light": 5.0, "paint": 0.7, "things": 0.3}. Both sensors share one drawn chip,
which only matters once the second one is wired.
Two bugs are only fixed like the chip too, because the fixes change old flights:
  A wall made of two pieces flies like one wall. Without like_chip she can stop dead at the seam.
  Her trip rolls its own dice. Without like_chip a home's seed rolls the same numbers for the house and for the trip in it.

Her job: float for TRIP_S seconds, see as much new floor as she can (within SEE_M, not behind a box), never hit hard
(faster than GENTLE m/s into a wall or box). Reward: new floor m2, minus HIT_COST a hard hit, minus FLAP_COST a flapping tick,
minus SPEED_COST for each m/s she flies over GENTLE, every tick, so she learns to keep slow enough that any bump is soft.
"""
import json
import math
import pathlib
import sys
import zlib
from typing import NamedTuple

import belfy_env as E
import body
import home_air
import homes
import people
import numpy as np
from gymnasium import spaces
from lidar import lidar

sys.path.append(str(pathlib.Path(__file__).resolve().parents[1] / "sim_to_real"))
import sensor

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
SOON = (SUBSTEPS - 1) / 2 * DT
TRIP_S = 180
HIT_COST = 10.0
FLAP_COST = 0.002
SPEED_COST = 1.0
BODY_R = BODY["body_radius_m"]
FLAP_SWING, FLAP_ARM = 0.39, 0.54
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


class Chip(NamedTuple):
    curve: float = 1.0
    late_s: float = 0.0
    missed: float = 0.0
    fold: float = 1.0
    half_cone: float = 0.0
    left_half_cone: float = 0.0


def chip(values, rng=None, thrust=NOMINAL.thrust):
    """The middle body's Chip, or one drawn with rng for a body that pushes thrust with stiff flaps."""
    curve, wifi, fold, corner = 2.0, values["wifi_delay_ms"] / 1000, 1.0, np.radians(values["sensor_fov_deg"] / 2)
    cones = [float(np.arctan(np.tan(corner) / np.sqrt(2)))] * 2
    if rng is not None:
        curve, wifi, cones = rng.uniform(1.0, 2.0), rng.uniform(0.0, 2 * wifi), rng.uniform(cones, corner)
        fold = rng.uniform(max(0.0, 0.65 * (1 / 0.35 - (1 / 0.35 - 1 / 0.65) * values["thrust_range_m_s2"][1] / thrust)), 1.0)
    if wifi + 0.022 >= TICK:
        raise ValueError(f"wifi_delay_ms {values['wifi_delay_ms']} can land a move after the next look, which like_chip can't fly")
    return Chip(curve, 0.022 + wifi, 2 * values["wifi_loss_rate"] ** 2, fold, *cones)


def row(still, wind, fold):
    """The push of one side's flaps in air that meets her at wind m/s. still is what stiff flaps would push in still air, -1 to 1."""
    push = 0.0
    for share in (0.35, -0.65):
        tip = math.copysign(math.sqrt(abs(still)), still) * FLAP_SWING / share
        push += abs(share) * (fold if tip < wind else 1.0) * ((abs(tip - wind) ** 3 - abs(wind) ** 3) / (3 * tip) if abs(tip) > 1e-6 else -wind * abs(wind))
    return push * 3 / FLAP_SWING ** 2 / (1 / 0.35 - 1 / 0.65)


def pool(seeds, levels, crowd=0):
    return [{**h, "boxes": homes.boxes(h).tolist()} for h in (people.add(homes.make_home(s, lv), crowd) for s in seeds for lv in levels)]


def shaken(rng, ranges=RANGES):
    (t0, t1), (d0, d1), (s0, s1), (u0, u1) = ranges
    return Physics(float(np.exp(rng.uniform(np.log(t0), np.log(t1)))), float(rng.uniform(d0, d1)),
                   float(np.exp(rng.uniform(np.log(s0), np.log(s1)))), float(rng.uniform(u0, u1)))


class Firmware:
    def __init__(self, values=BODY, like_chip=False):
        self.body, self.like_chip = values, like_chip
        self.power, self.escape, self.escape_turn = np.zeros(2), 0.0, 0.0

    def tick(self, move, front, left, rng, close=None, was=E.IDLE, wait=0.0):
        """One step of DT. close is each sensor's nearest look in the step before. was is the move she's still on for the first wait seconds."""
        b, close = self.body, (front, left) if close is None else close
        flown = [(go, seconds) for go, seconds in ((was, wait), (move, DT - wait)) if seconds and DIRECTIONS[go] is not None]
        if flown and min(close) < b["stop_mm"] / 1000 and self.escape <= 0:
            self.escape = math.ceil(b["escape_ms"] / 1000 / DT - 1e-9) if self.like_chip else b["escape_ms"] / 1000
            self.escape_turn = 1.0 if close[1] < close[0] else float(rng.choice((-1.0, 1.0)))
        for go, seconds in ((was, wait), (move, DT - wait)):
            want = np.zeros(2)
            if (go, seconds) in flown:
                fwd, turn = (b["default_power"] * d for d in DIRECTIONS[go])
                if self.escape > 0:
                    fwd, turn = -b["escape_power"], b["escape_turn"] * self.escape_turn
                elif fwd > 0 and min(front, left) < b["slow_mm"] / 1000:
                    fwd, turn = fwd * b["slow_share"], turn + b["slow_turn"]
                if not b["front_present"]:
                    fwd = min(fwd, BLIND_POWER)
                turn = np.clip(turn, -1, 1)
                want = np.clip([fwd + turn, fwd - turn], -1, 1)
            ramp = b["ramp_per_s"] * seconds
            self.power += np.clip(want - self.power, -ramp, ramp)
        self.escape -= 1 if self.like_chip else DT
        return self.power


def new_nose(dice, n_walls, n_boxes, paint=None, things=None, **chip):
    """One trip's eye (a sensor.Chip) and shine (the 4 outside walls, then her boxes, whose first n_walls are inside walls), drawn from sensor.py's ranges.
    What you name is set to that value. The rest is the same draw as without it, so two trips can differ in one thing only."""
    eye, shine = sensor.draw(dice), sensor.shines(dice, n_walls, n_boxes - n_walls)
    if paint is not None:
        shine[:4 + n_walls] = paint
    if things is not None:
        shine[4 + n_walls:] = things
    return eye._replace(**chip), shine


class RealBodyEnv(E.BlankRoomEnv):
    def __init__(self, homes=None, held_out=False, shake=False, air=0.0, body_path=None, like_chip=False, real_air=False, true_nose=False, nose_fixed=()):
        """shake draws her body from its ranges and the room's draft from 0 to draft_m_s each trip; otherwise the draft is air m/s.
        body_path flies a copy of body.json instead of the one next to this file. like_chip, real_air and true_nose are at the top of this file."""
        super().__init__(homes=homes, held_out=held_out, see_floor=True)
        self.body = body.load(body_path)
        self.radius, self.offsets = self.body["body_radius_m"], self.body["body_offsets_m"]
        self.aims = 0.0, np.radians(self.body["sensor2_left_deg"])
        self.nominal, self.ranges = physics(self.body)
        if nose_fixed and not true_nose:
            raise ValueError("nose_fixed is for the true nose, so it needs true_nose=True")
        if wrong := set(nose_fixed) - {*sensor.Chip._fields, "paint", "things"}:
            raise ValueError(f"nose_fixed can't set {', '.join(sorted(wrong))}, pick from {', '.join(sensor.Chip._fields)}, paint, things")
        self.nose_fixed = dict(nose_fixed)
        self.true_nose, self.real_air, self.like_chip, self.chip, self.quiet_s = true_nose, real_air, like_chip, Chip(), self.body["quiet_ms"] / 1000
        self.sight, self.shake, self.physics, self.air = SEE_M, shake, self.nominal, air
        self.fitted = (self.body["front_present"], self.body["left_present"])
        self.observation_space = spaces.Box(-1.0, 1.0, shape=(STACK * len(SLOTS),), dtype=np.float32)

    def reset(self, seed=None, options=None):
        if self.like_chip and seed is not None:
            self._refuse_held_out(seed)
            seed = zlib.crc32(b"trip %d" % seed)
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
        self.draft = (rng.uniform(0, self.body["draft_m_s"]) if self.shake else self.air, rng.uniform(-np.pi, np.pi), rng.uniform(*self.body["draft_turn_range_s"], 2), rng.uniform(-np.pi, np.pi, 2))
        self.waves = home_air.draw(rng.spawn(1)[0]) if self.real_air else None
        self.chip = chip(self.body, rng if self.shake else None, self.physics.thrust) if self.like_chip else Chip()
        self.firmware, self.spin, self.ticks, self.clock = Firmware(self.body, self.like_chip), 0.0, 0, 0.0
        self.flat_at, self.quiet, self.on, self.heard = np.inf, 0, E.IDLE, 0.0
        self.looks = np.zeros((STACK, len(SLOTS)), np.float32)
        self.eye, self.shine = (), np.zeros(0)
        if self.true_nose:
            walls = next((len(h.get("walls", ())) for h in self.homes or () if h.get("map") is self._dmap), 0)
            self.eye, self.shine = new_nose(rng.spawn(1)[0], walls, len(self.boxes), **self.nose_fixed)
        self.read = self._read()
        return self._remember(None, None), {}

    def step(self, action):
        move, unseen, hard, rush, before = int(action), self._unseen.sum(), 0, 0.0, self.read
        go, late, wait = move, self.chip.late_s, self.chip.late_s % DT
        lands = np.inf if self.like_chip and self.np_random.random() < self.chip.missed else late - 1e-9
        if self.real_air:
            self.around = np.mean([home_air.carry(*spot, self.radius, self.clock + SOON, self.draft[0], self.waves, self.room, self.boxes) for spot in self._balloons(self.pos + self.vel * SOON, self.heading)], axis=0)
        for k in range(SUBSTEPS):
            if self.like_chip and (self.quiet * DT > self.quiet_s - 1e-9 or self.clock >= self.flat_at):
                go = self.on = E.IDLE
            was, now = (go if t >= lands else self.on if self.heard + t < self.quiet_s - 1e-9 else E.IDLE for t in (k * DT, k * DT + wait))
            power = self.firmware.tick(now, *self.read, self.np_random, self.close, was, wait)
            hard += self._fly(np.sign(power) * np.abs(power) ** self.chip.curve) > GENTLE
            rush += max(np.linalg.norm(self.vel) - GENTLE, 0.0) / SUBSTEPS
            self.read = self._read()
            if self.like_chip and self.quiet * DT > self.quiet_s - 1e-9:
                self.read[0] = 0.0
        self.on, self.heard = (go, TICK - late) if lands < np.inf else (self.on, self.heard + TICK)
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
        if self.chip.half_cone:
            seen = []
            for aim, half in zip(self.aims, self.chip[-2:]):
                way = self.heading + wobble + aim
                eye = nose + (self.radius - 0.001) * np.array([np.cos(way), np.sin(way)])
                walls = [[0, eye[1]], [self.room[0], eye[1]], [eye[0], 0], [eye[0], self.room[1]]]
                spots = np.vstack([walls, np.clip(eye, self.boxes[:, :2], self.boxes[:, 2:])]) - eye
                far = np.hypot(*spots.T)
                inside = far[spots @ [np.cos(way), np.sin(way)] > far * np.cos(half)]
                seen.append(min(MAX_M, min(*inside, *(lidar(eye, edge, self.room, self.boxes, 1, reach)[0] * reach for edge in (way - half, way + half))) - 0.001))
            return np.array(seen)
        return np.array([lidar(nose, self.heading + wobble + aim, self.room, self.boxes, 1, reach)[0] for aim in self.aims]) * reach - self.radius

    def _read(self):
        looks = [self._look() for _ in range(3 - round(self.clock / DT) % 2 if self.like_chip else 1)]
        self.close = np.min(looks, axis=0)
        self.quiet = 0 if any(front != 0 for front, _ in looks) else self.quiet + 1
        return looks[-1]

    def _look(self):
        if self.true_nose:
            nose = self._balloons(self.pos, self.heading)[0]
            saw = [sensor.look(*nose, self.heading + aim, self.radius, self.room, self.boxes, self.shine, self.eye) for aim in self.aims]
            seen = [sensor.passed_on(status, max(m + wobble * self.np_random.normal(), 0.0)) for status, m, wobble in saw]
            return np.where(self.fitted, seen, self.body["sensor_far_mm"] / 1000)
        rng, true = self.np_random, self.gaps()
        seen = np.where((rng.random(2) < self.body["sensor_dropout"]) | (true > MAX_M - 1e-9), MAX_M, true + rng.normal(0.0, self.body["sensor_noise_m"], 2))
        return np.where(self.fitted, seen, self.body["sensor_far_mm"] / 1000)

    def _remember(self, move, before):
        seen = None if before is None else sensed(before, self.fitted)
        self.looks = np.vstack([self.looks[1:], look(*sensed(self.read, self.fitted), move, seen, self.body["sensor_max_m"])]).astype(np.float32)
        return self.looks.ravel()

    def _fly(self, power):
        if body.spare_g(self.body) < 0:
            return 0.0
        p, prev, facing = self.physics, self.pos.copy(), self.heading
        speed, start, periods, phases = self.draft
        angle = start + np.sin(2 * np.pi * self.clock / periods + phases).sum()
        blow, carried = np.split(self.around, 2) if self.real_air else (speed * np.array([np.cos(angle), np.sin(angle)]), 0.0)
        through_air = self.vel - blow
        if self.like_chip:
            wind, swing = through_air @ [np.cos(facing), np.sin(facing)], self.spin * FLAP_ARM
            power = np.array([row(power[0], wind + swing, self.chip.fold), row(power[1], wind - swing, self.chip.fold)])
        push, turn = power.mean(), (power[0] - power[1]) / 2
        wind = p.spin_top / p.spin_up
        self.spin += (wind * turn - wind / p.spin_top ** 2 * self.spin * abs(self.spin)) * DT
        self.heading -= self.spin * DT
        ahead = np.array([np.cos(self.heading), np.sin(self.heading)])
        self.vel = self.vel + (p.thrust * push * ahead - p.drag * np.linalg.norm(through_air) * through_air + carried) * DT
        self.clock += DT
        self.pos = self.pos + self.vel * DT
        return self._collide(prev, facing)

    def _collide(self, prev, facing):
        """Push her out of walls and boxes, stop her into them, and give the fastest speed any balloon hit anything with.
        A balloon away from her middle also moves with her spin, and a swing into something stops the spin.
        If she can't be pushed clear, she goes back to where she was and stops, but she keeps her turn if she fits there turned.
        So a round balloon can always turn on the spot. That's a choice of this round model and a guess about the real one: her flaps stick out past the balloon and could catch."""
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
                gaps = E._gaps(self.boxes, middle)
                near = np.flatnonzero(gaps < r)
                for k in sorted(near, key=gaps.item) if self.like_chip else near:
                    lo, hi = self.boxes[k, :2], self.boxes[k, 2:]
                    away = middle - np.clip(middle, lo, hi)
                    gap = np.linalg.norm(away)
                    if gap == 0 or self.like_chip and gap >= r:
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
            self.pos, self.vel = prev, np.zeros(2)
            if self._inside(prev, self.heading):
                self.heading, self.spin = facing, 0.0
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
