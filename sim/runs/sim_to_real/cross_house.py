"""How far does Belfy get through a house with only the parts on her list? The plan is in CROSS_HOUSE_RULE.md, the answer in CROSS_HOUSE.md. Trains nothing.

Run: python cross_house.py --tune --senses all                                        (the same tries for every brain and idea, on homes 43100 to 43159)
     python cross_house.py ours.csv --players all --senses today second               (her parts: one line a trip)
     python cross_house.py ideas.csv --players look --senses all                      (every idea, on the same homes)
     python cross_house.py told.csv --players told --senses today "small reflex" --minutes 10
     python cross_house.py ours.csv ideas.csv --table                                 (the tables from those files)

She flies fast.py's like_chip body. Her push, drag, turning, Wi-Fi delay and air are picked again every trip from body.json's guess ranges, since nobody
has measured them. A door counts when her whole body is through it. Going back out counts again. Standing in the doorway counts nothing.
A minute is stuck when she never gets STUCK_M from where she began it. why() says what went wrong in a trip with no door in the first WHY_MIN minutes.

The look brain: turn all the way round, remember how far each way is clear, pick a gap she fits through (not the way she came), fly to just past it,
look again. Longest is the same but only wants the clearest way. Without a turn sensor she guesses how far she has turned from her own pushes and the
middle body. With the 8x8 sensor she also steers for the widest gap while she flies. The wall brain keeps a wall on her left: with the second sensor it
steers by that reading, with her nose alone it stops to peek left. The told pilot knows the map, where she is and how fast she goes, so it shows what
her slow body could do with perfect senses.
SENSES adds the ideas one at a time to today's nose sensor. The extra readings have their own dice. Her reflex keeps using what it uses today.
Nothing here is cached: numba keeps the old fast.py inside a cached function when fast.py changes."""
import argparse
import collections
import copy
import csv
import functools
import json
import math
import pathlib
import pickle
import sys
import tempfile
from typing import NamedTuple

HERE = pathlib.Path(__file__).resolve().parent
MAIN = pathlib.Path("C:/Users/john4/Claude/Projects/HeyBelfy/sim/runs/notes-1223/models/hb399b_t1.zip")
sys.path[:0] = [str(HERE.parent / "brain_race"), str(HERE.parent / "real_body"), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import homes
import judge
import numpy as np
import pilot
import real_home
import simple_pilot
from fast import KNOBS, FastEnv, crossing, njit, ray, sight, step
from real_body import MAX_M, SLOTS, TICK

simple_pilot.think, pilot.think = njit(simple_pilot.think), njit(pilot.think)
MINUTES = 50
MARKS = (5, 10, 20, 30, 40, 50)
WHY_MIN = 10
STUCK_M = 0.25
PER_LEVEL = 100
IN_REAL = 50
SKIP = 100
HOMES = range(40_000, 43_000)
PRACTICE = range(43_000, 44_000)
BRAINS = ("look", "longest", "wall", "told")
PLAYERS = {"simple": "pilot", "careful": f"{HERE.parent / 'real_body' / 'pilot.py'}:Pilot", "t1": str(MAIN), "random": "random"}
TUNED = HERE / "knobs.json"
TUNE_ON, TUNE_TRIES, TUNE_MIN = range(43_100, 43_160), 40, 10
IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)
SCAN, AIM, GO = range(3)
HEADING, SPIN, SPEED, PHASE, COUNT, TARGET, TURNED, CAME, LEG, FLOWN = range(10)
BINS = 72
BODY_R = 0.349
MIDDLE = np.array([0.48, 11.0, 0.0053, 0.29, 2.0])
LEVEL = math.degrees(math.atan(math.tan(math.radians(13.5)) / math.sqrt(2)))
KNOB_NAMES = ("bonus", "back", "wild", "near", "cruise", "tol", "past", "leg", "fit")
START = np.array([2.0, 2.0, 0.5, 0.25, 0.045, 0.12, 0.5, 2.5, 0.36])
LOW = np.array([0.0, 0.0, 0.0, 0.05, 0.02, 0.06, 0.1, 0.8, 0.30])
HIGH = np.array([5.0, 4.0, 2.0, 0.60, 0.06, 0.35, 1.0, 5.0, 0.45])


class Senses(NamedTuple):
    """The first `own` beams are her real sensors, read as her brain reads them. The rest are extra, half wide each side and good to far."""
    grams: float
    eyes: str = "front"
    aims: tuple = (0.0,)
    own: int = 1
    half: float = LEVEL
    far: float = 3.0
    turn: bool = False
    reflex_mm: float = 0.0
    knobs: str = ""


ZONES = {"aims": tuple((k - 3.5) * 45 / 8 for k in range(8)), "own": 0, "half": 45 / 16, "far": 2.6}
SENSES = {
    "today": Senses(0),
    "small reflex": Senses(0, reflex_mm=150),
    "narrow beam": Senses(0, own=0, half=7.1, far=2.54),
    "turn": Senses(0.6, turn=True),
    "second": Senses(2.4, "28", (0, 28), 2),
    "second+small reflex": Senses(2.4, "28", (0, 28), 2, reflex_mm=150),
    "second+turn": Senses(3.0, "28", (0, 28), 2, turn=True),
    "second+right": Senses(4.8, "28", (0, 28, -28), 2),
    "8x8": Senses(0.5, **ZONES),
    "8x8+turn": Senses(1.1, turn=True, **ZONES),
    "8x8+turn+small reflex": Senses(1.1, turn=True, reflex_mm=150, **ZONES),
    "8x8+turn, daylight": Senses(1.1, turn=True, knobs="8x8+turn", **{**ZONES, "far": 1.1}),
}


class Plan(NamedTuple):
    name: str
    house: dict
    rooms: list
    doors: list


class Trip(NamedTuple):
    home: str
    seed: int
    player: str
    senses: str
    path: str
    hits: str
    stuck: str
    why: str
    metres: float
    met: str
    start: str


def practice(seed, level):
    if seed not in HOMES and seed not in PRACTICE:
        raise SystemExit(f"home {seed} is not yours, only {HOMES.start} to {PRACTICE.stop - 1} are")
    h = homes.make_home(seed, level)
    bed, *rest = ([r] for r in h["rooms"])
    rooms = [bed, *rest] if level < 9 else [bed, rest[0] + rest[2], rest[1], rest[3]]
    return Plan(f"level {level}", {**h, "boxes": homes.boxes(h).tolist()}, rooms, h["doors"])


@functools.cache
def real(stem):
    kept = pathlib.Path(tempfile.gettempdir()) / f"cross_house_{stem}.pkl"
    if not kept.exists():
        house, h, _ = real_home.build(real_home.PLANS / f"{stem}.json")
        kept.write_bytes(pickle.dumps(Plan(stem.partition("_")[0], {**h, "boxes": homes.boxes(h).tolist()}, [r["rects"] for r in house["rooms"]], h["doors"])))
    return pickle.loads(kept.read_bytes())


def gap(at, rect):
    return math.hypot(max(rect[0] - at[0], at[0] - rect[2], 0.0), max(rect[1] - at[1], at[1] - rect[3], 0.0))


def count(trace, plan, r):
    """Every room she got her whole body into, as (look, room, through a door). The first is where she began. trace is her middle at every look."""
    here = next(k for at in trace for k, room in enumerate(plan.rooms) if any(gap(at, rect) == 0 for rect in room))
    path, door = [(0, here, False)], None
    for t, (at, last) in enumerate(zip(trace[1:], trace), 1):
        if math.dist(at, last) > 0.1:
            raise ValueError(f"she went from {last} to {at} in one look, through a wall")
        inside = next((d for d in plan.doors if gap(at, d) == 0), None)
        if inside is not None:
            door = inside
            continue
        room = next((k for k, rects in enumerate(plan.rooms) if any(gap(at, rect) == 0 for rect in rects)), here)
        if room != here and (min(gap(at, rect) for rect in plan.rooms[here]) if door is None else gap(at, door)) >= r - 0.001:
            path.append((t, room, door is not None))
            here, door = room, None
    return path


def stuck_minutes(trace):
    minute = round(60 / TICK)
    return [bool(np.hypot(*(b - b[0]).T).max() < STUCK_M) for b in (trace[i:i + minute] for i in range(0, len(trace) - minute + 1, minute))]


@njit()
def points_at(log, door, room, boxes, weak):
    """At every look, does her nose point through this door, with no wall before it?"""
    hits = np.zeros(len(log), np.bool_)
    for t in range(len(log)):
        x, y, way = log[t, 0], log[t, 1], log[t, 2]
        dx, dy = math.cos(way), math.sin(way)
        dx, dy = 1e-12 if abs(dx) < 1e-12 else dx, 1e-12 if abs(dy) < 1e-12 else dy
        near, far = crossing(x, y, dx, dy, door)
        hits[t] = near <= far and far > 0 and ray(x, y, way, room, boxes, 99.0, weak) >= near
    return hits


def why(log, plan, r):
    """What went wrong in a trip with no door. The first of these that's true:
    backed off: her reflex pushed her away with her skin within 0.45 m of a door and her nose pointing through it.
    missed it: her skin got that close and she never went through.
    stuck: at least half the minutes were stuck.
    never went for it: she never flew forward for 5 s with her nose pointing through a door.
    circled: she flew at a door for 5 s, turned off before she reached it."""
    here = count(log[:, :2], plan, r)[0][1]
    room, boxes = np.array(plan.house["size"], float), np.array(plan.house["boxes"], float)
    doors = [d for d in plan.doors if any(gap(((d[0] + d[2]) / 2, (d[1] + d[3]) / 2), rect) < 0.3 for rect in plan.rooms[here])]
    aimed = np.array([points_at(log, np.array(d, float), room, boxes, np.zeros(4 + len(boxes), bool)) for d in doors])
    close = np.array([[gap(at, d) < r + 0.45 for at in log[:, :2]] for d in doors])
    if (aimed & close & (log[:, 3] > 0)).any():
        return "backed off"
    if close.any():
        return "missed it"
    stuck = stuck_minutes(log[:, :2])
    if 2 * sum(stuck) >= len(stuck):
        return "stuck"
    ahead = np.append(np.einsum("ij,ij->i", np.diff(log[:, :2], axis=0), np.stack([np.cos(log[:-1, 2]), np.sin(log[:-1, 2])], 1)), 0) / TICK > 0.01
    long = round(5 / TICK)
    return "circled" if any(np.convolve(a & ahead, np.ones(long), "valid").max() >= long for a in aimed) else "never went for it"


@njit()
def wrap(angle):
    return (angle + math.pi) % (2 * math.pi) - math.pi


@njit()
def clear_ahead(dist, offs, fit):
    """How far her middle can go straight on before something dist from it, at the angles offs, touches her."""
    best = 9.0
    for d, off in zip(dist, offs):
        if d < 9 and abs(off) < 1.5 and d * abs(math.sin(off)) < fit:
            best = min(best, d * math.cos(off))
    return best


@njit()
def pick(ring, far, came, knobs):
    """The way to go and how far, from how far each way is clear. A gap has something close on both sides and she fits through."""
    bonus, back, wild, near, _, _, past, leg, fit = knobs
    n = len(ring)
    turn, best, way, how_far = 2 * math.pi / n, -1e9, 0.0, 0.0
    dist = np.where(ring >= far - 0.05, 99.0, ring + BODY_R)
    for i in range(n):
        offs = np.array([wrap((j - i) * turn) for j in range(n)])
        ahead = min(clear_ahead(dist, offs, fit), far + BODY_R)
        left = right = 99.0
        for d, off in zip(dist, offs):
            side, along = d * math.sin(off), d * math.cos(off)
            if d < 9 and abs(off) < 1.5 and fit <= abs(side) <= 0.75 and 0.2 < along < ahead - 0.35:
                left, right = (min(left, along), right) if side > 0 else (left, min(right, along))
        gap_there = left < 9 and right < 9 and abs(left - right) < 0.6
        go = min(ahead - BODY_R - near, max(left, right) + BODY_R + past if gap_there else leg)
        score = 0.3 * min(ahead, 3.0) + bonus * gap_there + wild * np.random.random() - 3 * (go < 0.3)
        if came < 90:
            score -= back * max(0.0, 1 - abs(wrap(i * turn - came)) / 0.8)
        if score > best:
            best, way, how_far = score, i * turn, go
    return way, how_far


@njit()
def steer(err, spin, wind, tol):
    """The turn, if any, that ends err radians further round. Her heading falls when spin is positive."""
    end = wrap(err + spin * abs(spin) / (2 * wind))
    if abs(end) <= tol:
        return IDLE if abs(spin) < 0.05 else LEFT if spin > 0 else RIGHT
    return LEFT if end > 0 else RIGHT


@njit()
def feel(close, front, was_front, last, measured, stop, slow, s):
    """Her guess of her heading, spin and speed from her own pushes and her reflex, or from the turn sensor when measured isn't nan.
    close is the nearest thing her reflex saw at the last look."""
    spin_top, spin_up, thrust, drag, curve = MIDDLE
    turn, push = 0.6 * ((last == RIGHT) - (last == LEFT)), 0.6 * ((last == FORWARD) - (last == BACK))
    if last > 0 and close < stop:
        push, turn = -0.6, 0.0
    elif push > 0 and close < slow:
        push, turn = push * 0.3, turn + 0.4
    spin = s[SPIN] + spin_top / spin_up * (math.copysign(abs(turn) ** curve, turn) - s[SPIN] * abs(s[SPIN]) / spin_top ** 2) * TICK if math.isnan(measured) else measured
    s[HEADING] = wrap(s[HEADING] - (spin + s[SPIN]) / 2 * TICK)
    s[TURNED] += abs(spin) * TICK
    s[SPIN] = spin
    s[SPEED] += (thrust * math.copysign(abs(push) ** curve, push) - drag * s[SPEED] * abs(s[SPEED])) * TICK
    if front < 3 and was_front < 3 and abs(front - was_front) < 0.1 and abs(spin) < 0.12:
        s[SPEED] += 0.15 * ((was_front - front) / TICK - s[SPEED])
    s[COUNT] += 1


@njit()
def go_or_turn(front, s, knobs):
    turn = steer(wrap(s[TARGET] - s[HEADING]), s[SPIN], MIDDLE[0] / MIDDLE[1] * 0.6 ** MIDDLE[4], knobs[5])
    return IDLE if front <= 0.5 else turn if turn != IDLE else FORWARD if s[SPEED] < knobs[4] else IDLE


@njit()
def look_brain(beams, was_beams, aims, half, far, front, s, ring, knobs):
    turn = 2 * math.pi / len(ring)
    if s[PHASE] == SCAN:
        for see, aim in zip(np.minimum(beams, was_beams), aims):
            middle, wide = s[HEADING] + s[SPIN] * TICK / 2 + aim, max(half - abs(s[SPIN]) * TICK / 2, turn / 2)
            for i in range(math.floor((middle - wide) / turn + 0.5), math.floor((middle + wide) / turn + 0.5) + 1):
                ring[i % len(ring)] = max(ring[i % len(ring)], see)
        if s[TURNED] < 6.5 - (aims.max() - aims.min()) and s[COUNT] < 400:
            return RIGHT
        s[TARGET], s[LEG] = pick(ring, far, s[CAME], knobs)
        s[PHASE], s[COUNT] = AIM, 0
    if s[PHASE] == AIM:
        way = steer(wrap(s[TARGET] - s[HEADING]), s[SPIN], MIDDLE[0] / MIDDLE[1] * 0.6 ** MIDDLE[4], knobs[5])
        if way != IDLE and s[COUNT] < 200:
            return way
        s[PHASE], s[COUNT], s[FLOWN] = GO, 0, 0.0
    s[FLOWN] += s[SPEED] * TICK
    if front < knobs[3] or s[FLOWN] >= s[LEG] or s[COUNT] > 400:
        s[PHASE], s[COUNT], s[TURNED], s[CAME] = SCAN, 0, 0.0, wrap(s[HEADING] + math.pi)
        ring[:] = 0
        return IDLE
    if len(beams) == 8 and beams.min() < 1.8:
        see, best = np.minimum(beams, was_beams), -1.0
        dist = np.where(see >= far - 0.05, 99.0, see + BODY_R)
        for c in range(-4, 5):
            ahead = min(clear_ahead(dist, aims - c * 0.07, knobs[8]), 2.5) - 0.15 * abs(c)
            if ahead > best:
                best, s[TARGET] = ahead, wrap(s[HEADING] + c * 0.07)
    return go_or_turn(front, s, knobs)


@njit()
def wall_brain(front, left, s, knobs):
    """left is nan with her nose alone. knobs in this order: turn away by, turn to peek by, nothing, wall is near, cruise, tol, how far to keep the wall,
    fly this far between peeks, nothing."""
    s[FLOWN] += s[SPEED] * TICK
    if s[PHASE] == AIM:
        way = steer(wrap(s[TARGET] - s[HEADING]), s[SPIN], MIDDLE[0] / MIDDLE[1] * 0.6 ** MIDDLE[4], knobs[5])
        if way != IDLE and s[COUNT] < 200:
            return way
        s[PHASE], s[FLOWN], s[COUNT] = GO, 0.0, 0
    peek = s[FLOWN] > (knobs[7] / 2 if math.isnan(left) else 0.1)
    if front < 2 * knobs[3] or peek or s[COUNT] > 300:
        s[TARGET] = wrap(s[HEADING] + (-knobs[0] / 2 if front < 2 * knobs[3] else knobs[1] / 2 if math.isnan(left) else max(-0.5, min(knobs[1] / 2, left - 0.5 - knobs[6]))))
        s[PHASE], s[COUNT] = AIM, 0
        return IDLE
    return go_or_turn(front, s, knobs)


@njit()
def see(now, aims, half, room, boxes, weak, r):
    """What a beam at each of these angles reads, with no noise."""
    return np.array([sight(now[0], now[1], now[4] + a, half, r, room, boxes, weak) for a in aims])


@njit()
def trip(rng, dice, seed, ticks, wall, aims, own, half, far, turn_sensor, knobs, r, now, room, boxes, cells, unseen, drawn, draft, obs, body, weak):
    np.random.seed(seed)
    s, ring, was_beams, log = np.zeros(10), np.zeros(BINS), np.zeros(len(aims)), np.zeros((ticks + 1, 5))
    last, was_front, was_close, off = -1, MAX_M, MAX_M, dice.normal(0, math.radians(0.2))
    s[CAME] = 99
    log[0, :3] = now[0], now[1], now[4]
    for t in range(ticks):
        front, left = MAX_M * float(obs[-10]), MAX_M * float(obs[-9]) if len(aims) > 1 and own == 2 else math.nan
        beams = np.append(MAX_M * obs[-10:-10 + own], see(now, aims[own:], half, room, boxes, weak, r)) if own else see(now, aims, half, room, boxes, weak, r)
        for b in range(len(beams)):
            if b >= own:
                beams[b] = MAX_M if dice.random() < 0.05 else beams[b] + dice.normal(0, 0.02)
            beams[b] = min(far, beams[b])
        feel(was_close, front, was_front, last, now[5] + off + dice.normal(0, math.radians(0.3)) if turn_sensor else math.nan, body[1] / 1000, body[5] / 1000, s)
        move = wall_brain(front, left, s, knobs) if wall else look_brain(beams, was_beams, aims, half, far, front, s, ring, knobs)
        hard = step(rng, move, now, room, boxes, cells, unseen, drawn, draft, obs, body, weak, True)[1]
        was_beams, last, was_front, was_close = beams, move, front, front if math.isnan(left) else min(front, left)
        log[t + 1] = now[0], now[1], now[4], now[8], float(hard)
    return log


class Told:
    """Knows the map, where she is, which way she faces and how fast she goes. Heads for the nearest room she hasn't been in, then starts over."""

    def __init__(self, plan):
        self.plan, self.boxes, self.maps, self.seen, self.goal = plan, np.array(plan.house["boxes"]), {}, set(), None

    def map_to(self, k):
        if k not in self.maps:
            spots = [(x, y) for x0, y0, x1, y1 in self.plan.rooms[k] for x in np.arange(x0 + 0.1, x1, 0.1) for y in np.arange(y0 + 0.1, y1, 0.1)]
            w, h = self.plan.house["size"]
            middle, E.RADIUS = E.RADIUS, 0.36
            try:
                self.maps[k] = E.path_distance_map(np.array(max(spots, key=lambda p: min(E._gaps(self.boxes, np.array(p)).min(), p[0], p[1], w - p[0], h - p[1]))), self.boxes, (w, h))
            finally:
                E.RADIUS = middle
        return self.maps[k]

    def move(self, env):
        at = env.pos
        here = next((k for k, rects in enumerate(self.plan.rooms) if any(gap(at, rect) == 0 for rect in rects)), None)
        if here is not None and min(gap(at, d) for d in self.plan.doors) > 0.36:
            self.seen.add(here)
        if len(self.seen) == len(self.plan.rooms):
            self.seen = {here}
        if self.goal is None or self.goal in self.seen:
            self.goal = min(set(range(len(self.plan.rooms))) - self.seen, key=lambda k: np.nanmin(self.map_to(k)[0] + 4 * np.hypot(*(self.map_to(k)[1] - at).transpose(2, 0, 1))))
        far, spots = self.map_to(self.goal)
        close = (np.hypot(*(spots - at).transpose(2, 0, 1)) < 0.6) & np.isfinite(far)
        if not close.any():
            return FORWARD
        for i in np.argsort(far[close]):
            to = spots[close][i] - at
            if min(E._gaps(self.boxes, at + share * to).min() for share in (0.2, 0.4, 0.6, 0.8, 1.0)) >= 0.33:
                break
        way = to / max(np.linalg.norm(to), 1e-9)
        want = 0.05 * way - (env.vel - (env.vel @ way) * way)
        turn = steer(wrap(math.atan2(want[1], want[0]) - env.heading), env.spin, env.physics.spin_top / env.physics.spin_up * 0.6 ** env.chip.curve, 0.12)
        return turn if turn != IDLE else FORWARD if env.vel @ [math.cos(env.heading), math.sin(env.heading)] < 0.055 else IDLE


def start(plan, seed, senses, folder):
    eyes = SENSES[senses].eyes
    env = FastEnv(homes=[plan.house], air=0.05, shake=True, like_chip=True, body_path=judge.bodies([eyes], folder)[eyes])
    env.reset(seed=seed)
    if SENSES[senses].reflex_mm:
        env.knobs[KNOBS.index("stop_mm")], env.knobs[KNOBS.index("slow_mm")] = SENSES[senses].reflex_mm, 2 * SENSES[senses].reflex_mm
    return env


def tuned(name, senses):
    kept = json.loads(TUNED.read_text(encoding="utf-8")) if TUNED.exists() else {}
    return np.array(kept.get(f"{name}, {SENSES[senses].knobs or senses}", START), float)


def fly_brain(env, seed, name, senses, minutes, knobs):
    eyes = SENSES[senses]
    if name == "longest":
        knobs = np.where(np.isin(KNOB_NAMES, ("bonus", "back")), 0.0, knobs)
    return trip(copy.deepcopy(env.np_random), np.random.default_rng([seed, 7]), seed, round(minutes * 60 / TICK), name == "wall", np.radians(np.array(eyes.aims, float)), eyes.own,
                math.radians(eyes.half), eyes.far, eyes.turn, knobs, env.radius, env.now.copy(), env.room, env.boxes, env._floor, env._unseen,
                np.array((*env.physics, *env.trouble, *env.chip), float), env.air_now, env.obs.copy(), env.knobs, env.weak)


def fly_other(env, plan, name, minutes):
    who, obs = Told(plan) if name == "told" else judge.player(PLAYERS[name]), env.obs.copy()
    if name != "told":
        who.reset()
    log = [(*env.pos, env.heading, 0.0, 0.0)]
    for _ in range(round(minutes * 60 / TICK)):
        obs, _, _, _, info = env.step(who.move(env) if name == "told" else int(who.pick(who.observe(obs[-len(SLOTS):]))))
        log.append((*env.pos, env.heading, env.now[8], info["hard"]))
    return np.array(log)


def fly(plan, seed, name, senses, minutes, folder):
    env = start(plan, seed, senses, folder)
    met, spot = judge.fingerprint(env), " ".join(f"{v:.4f}" for v in (*env.pos, env.heading, *env.physics))
    log = fly_brain(env, seed, name, senses, minutes, tuned(name, senses)) if name in ("look", "longest", "wall") else fly_other(env, plan, name, minutes)
    path, first = count(log[:, :2], plan, env.radius), round(WHY_MIN * 60 / TICK)
    lost = len(log) > first and not any(door for t, _, door in path if t <= first)
    return Trip(plan.name, seed, name, senses, " ".join(f"{t * TICK / 60:.2f}{'>' if door else '~'}{room}" for t, room, door in path), " ".join(f"{t * TICK / 60:.2f}" for t in np.flatnonzero(log[:, 4])),
                "".join(str(int(s)) for s in stuck_minutes(log[:, :2])), why(log[:first + 1], plan, env.radius) if lost else "", round(float(np.hypot(*np.diff(log[:, :2], axis=0).T).sum()), 1), met, spot)


def one_home(job):
    seed, home, players, senses, minutes, folder = job
    plan = practice(seed, home) if type(home) is int else real(home)
    return [fly(plan, seed, name, sense, minutes, folder) for sense in senses for name in players if name != "told" or seed % 5 == 0 and type(home) is int]


def tune(folder, senses):
    """The same number of tries for every brain and idea, on homes nobody is scored on. Best is doors minus half her hard hits."""
    plans = [practice(seed, 7 + seed % 3) for seed in TUNE_ON]
    for name, sense in [(name, s) for s in senses if not SENSES[s].knobs for name in (("look", "longest", "wall") if s in ("today", "second") else ("look",))]:
        dice, flights = np.random.default_rng(0), [(plan, seed, start(plan, seed, sense, folder)) for plan, seed in zip(plans, TUNE_ON)]
        best, knobs = -1e9, START
        for k in range(TUNE_TRIES):
            again = START if k == 0 else np.clip(knobs + dice.normal(0, 0.2, len(START)) * (HIGH - LOW) * (dice.random(len(START)) < 0.5), LOW, HIGH)
            logs = [(plan, env, fly_brain(env, seed, name, sense, TUNE_MIN, again)) for plan, seed, env in flights]
            score = float(np.mean([sum(door for _, _, door in count(log[:, :2], plan, env.radius)) - log[:, 4].sum() / 2 for plan, env, log in logs]))
            if score > best:
                best, knobs = score, again
        kept = json.loads(TUNED.read_text(encoding="utf-8")) if TUNED.exists() else {}
        kept[f"{name}, {sense}"] = [round(float(v), 4) for v in knobs]
        TUNED.write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"{name}, {sense}: {best:.3f}", flush=True)


def jobs(first):
    """(seed, home) for every trip in the rule, or for a small practice run on homes from first up."""
    if first is None:
        yield from ((HOMES.start + 1000 * i + SKIP + k, level) for i, level in enumerate((7, 8, 9)) for k in range(PER_LEVEL))
        yield from ((HOMES.start + SKIP + k, plan.stem) for plan in real_home.plans() for k in range(IN_REAL))
    else:
        yield from ((first + k, 7 + k % 3) for k in range(60))


def share(hits, n):
    """The 95% range of a share, by Wilson's rule."""
    p, z = hits / n, 1.96
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    low, high = (mid - half) / (1 + z * z / n), (mid + half) / (1 + z * z / n)
    return f"{p:.0%} ({max(low, 0):.0%} to {high:.0%})"


def mean(values):
    return f"{values.mean():.2f} +-{judge.margin(values):.2f}"


class Seen(NamedTuple):
    rooms: int
    doors: int
    back: bool
    hard: int
    stuck: int


def by(row, minute):
    """What she'd done by this minute of the trip."""
    path = [(spot.partition(sep)[2], sep == ">") for spot in row["path"].split() for sep in (">" if ">" in spot else "~",) if float(spot.partition(sep)[0]) <= minute]
    return Seen(len({room for room, _ in path}), sum(door for _, door in path), path[0][0] in [room for room, _ in path[1:]], sum(float(h) <= minute for h in row["hits"].split()),
                row["stuck"][:minute].count("1"))


def blocks(rows):
    made = collections.defaultdict(list)
    for t in rows:
        made["practice" if t["home"].startswith("level") else "real", t["senses"], t["player"]].append(t)
    return sorted(made.items())


def lined(head, rows):
    return "\n".join("| " + " | ".join(map(str, cells)) + " |" for cells in (head, ["---"] * len(head), *rows))


def table(rows, minute):
    made = []
    for key, trips in blocks(rows):
        rooms, doors, back, hard, stuck = np.array([by(t, minute) for t in trips], float).T
        made.append([*key, len(trips), mean(rooms), *(share(int((doors >= k).sum()), len(trips)) for k in (1, 2, 3)), share(int(back.sum()), len(trips)), mean(doors), mean(hard), mean(stuck)])
    return lined(["homes", "senses", "player", "trips", "rooms seen", "1+ doors", "2+ doors", "3+ doors", "came home", "doors a trip", "hard hits", "stuck minutes"], made)


def minutes_table(rows):
    marks = [m for m in MARKS if m <= min(len(t["stuck"]) for t in rows)]
    return lined(["homes", "senses", "player", *(f"1+ doors by {m} min" for m in marks), *(f"doors by {m} min" for m in marks)],
                 [[*key, *(f"{np.mean([by(t, m).doors > 0 for t in trips]):.0%}" for m in marks), *(f"{np.mean([by(t, m).doors for t in trips]):.2f}" for m in marks)] for key, trips in blocks(rows)])


def why_table(rows):
    names = ("backed off", "missed it", "stuck", "never went for it", "circled")
    return lined(["homes", "senses", "player", "trips with no door", *names],
                 [[*key, len(lost), *(share(lost.count(name), len(lost)) if lost else "" for name in names)] for key, trips in blocks(rows) for lost in ([t["why"] for t in trips if t["why"]],)])


def change(gap):
    return f"{gap.mean():+.2f} ({gap.mean() - judge.margin(gap):+.2f} to {gap.mean() + judge.margin(gap):+.2f})"


def gains(rows, minute, player, senses=None):
    """Trip by trip on the same homes: everyone against this player with the same senses, or with senses named, this player's other senses against those."""
    trips = {(t["player"], t["senses"], t["home"], t["seed"]): by(t, minute) for t in rows}
    made = []
    for (group, sense, name), mine in blocks(rows):
        if sense != senses and (name == player) == bool(senses):
            pairs = [(trips[name, sense, t["home"], t["seed"]], trips[player, senses or sense, t["home"], t["seed"]]) for t in mine]
            doors, hard = (np.array([float(getattr(a, k) - getattr(b, k)) for a, b in pairs]) for k in ("doors", "hard"))
            grams = SENSES[sense].grams
            made.append([group, sense, name, change(doors), grams, f"{doors.mean() / grams:.2f}" if grams else "free", change(hard), "yes" if doors.mean() - judge.margin(doors) > 0 else "no"])
    return lined(["homes", "senses", "player", f"doors gained over {player}{', ' + senses if senses else ''}", "grams", "doors a gram", "hard hits gained", "counts"], made)


def main(argv):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("files", type=pathlib.Path, nargs="*")
    ask.add_argument("--players", nargs="+", choices=[*PLAYERS, *BRAINS, "all"], default=["all"])
    ask.add_argument("--senses", nargs="+", choices=[*SENSES, "all"], default=["today"])
    ask.add_argument("--first", type=int, help="a small practice run on 60 homes from this one up")
    ask.add_argument("--minutes", type=int, default=MINUTES)
    ask.add_argument("--table", action="store_true")
    ask.add_argument("--tune", action="store_true")
    said = ask.parse_args(argv)
    senses, players = list(SENSES) if "all" in said.senses else said.senses, [*PLAYERS, *BRAINS[:3]] if "all" in said.players else said.players
    if said.tune:
        with tempfile.TemporaryDirectory() as folder:
            return tune(folder, senses)
    if not said.table:
        with tempfile.TemporaryDirectory() as folder:
            trips = [t for seed, home in jobs(said.first) for t in one_home((seed, home, players, senses, said.minutes, folder))]
        half = said.files[0].with_suffix(".part")
        with half.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([Trip._fields, *trips])
        half.replace(said.files[0])
    rows = [row for path in said.files for row in csv.DictReader(path.open(encoding="utf-8"))]
    flew = {(t["player"], t["senses"]) for t in rows}
    print(*(table(rows, m) for m in (10, MINUTES) if m <= len(rows[0]["stuck"])), minutes_table(rows), why_table(rows), sep="\n\n")
    if all(("random", sense) in flew for _, sense in flew):
        print("\n" + gains(rows, WHY_MIN, "random"))
    if ("look", "today") in flew:
        print("\n" + gains(rows, WHY_MIN, "look", "today"))


if __name__ == "__main__":
    main(sys.argv[1:])
