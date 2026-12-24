"""Would a memory network that guesses her speed and the walls she can't see be worth building? Tell two pilots the truth instead, and count hard hits.

Run: python ceiling.py FIRST LAST TRIPS [RAW.npz] [NAME=VALUE ...]     (homes 20000 to 39999 only, RAW keeps every trip)
NAME=VALUE changes a value of body.json for this run, so the same command can fly another body.
The careful pilot with the middle body almost never hits, so it flies TRIPS trips in each home. Everybody else flies the first of those trips.

Both pilots think with the very code on main. What they are told, and nothing else, changes:
  nothing: only her own looks.
  speed: how fast she really flies ahead, slides sideways and spins, so she stops guessing it.
  walls: how far her whole width can really fly ahead, as her front reading, and which side has more room 45 degrees off her nose when she picks a side to turn to.
         Her left reading stays her own.
  both: speed and walls.
The bodies are the middle of body.json, and one drawn from its guess ranges for every trip. The air is 0.05 m/s.
ceiling_rule.txt says what counts as a win, and when the run may stop half way."""
import copy
import itertools
import json
import math
import multiprocessing
import pathlib
import sys
import tempfile

import judge
import numpy as np
import pilot
import simple_pilot
from belfy_env import FLOOR_CELL
from fast import njit, ray, step
from real_body import MAX_M, SLOTS, TICK, TRIP_S

HOMES = range(20_000, 40_000)
SIDE = math.radians(45)
EYES, BODIES, LEVELS = ("front", "28"), ("as she is", "wrong body"), (0, 9)
PILOTS, TOLD = ("simple", "careful"), ("nothing", "speed", "walls", "both")
NEW_TRIP = 1_000_000
CREW, ENOUGH = 2, 20
LOOKS = 2 * len(SLOTS)
GO, BRAKE, TURN = range(3)
simple_think, careful_think = njit()(simple_pilot.think), njit()(pilot.think)


@njit()
def simple(looks, mind, _, knobs, numbers, dice):
    return simple_think(looks, mind, knobs, numbers)


@njit()
def careful(looks, _, memory, knobs, numbers, dice):
    did = looks[-6:-1]
    last = int(np.argmax(did)) if did.any() else -1
    front, left, was_front, was_left = [MAX_M * float(looks[k]) for k in (-10, -9, -20, -19)]
    return careful_think(front, left, was_front, was_left, last, memory[0], knobs, numbers, dice)


def minds(name):
    """The pilot's move, where its memory keeps her speed, its own mind, and a mind that is told her speed so it adds nothing of its own."""
    if name == "simple":
        own, deaf = np.array([simple_pilot.START[k] for k in simple_pilot.KNOBS], float), simple_pilot.BODY_NUMBERS.copy()
        told = own.copy()
        told[simple_pilot.KNOBS.index("trust")] = 0.0
        deaf[-4:] = 0.0, 0.0, 1.0, math.inf
        mind = [np.zeros(simple_pilot.STATE) for _ in range(2)]
        return simple, 3, (mind[0], mind[0], own, simple_pilot.BODY_NUMBERS), (mind[1], mind[1], told, deaf)
    memory = [np.zeros(1, pilot.MEMORY) for _ in range(2)]
    own, numbers = pilot.Knobs(), pilot.Body()
    return (careful, pilot.MEMORY.names.index("ahead"), (memory[0].view(float), memory[0], own, numbers),
            (memory[1].view(float), memory[1], own._replace(fade=0.0), numbers._replace(thrust=0.0, drag=0.0, spin_top=1.0, spin_up=math.inf)))


@njit()
def way(now, room, boxes, weak, r, turn):
    """How far her whole width can fly that way before it touches a wall, a flat side or a corner."""
    px, py, angle, free = now[0], now[1], now[4] + turn, MAX_M
    c, s = math.cos(angle), math.sin(angle)
    for o in (r * c, -r * c, r * s, -r * s):
        free = min(free, ray(px - o * s, py + o * c, angle, room, boxes, MAX_M + r, weak) - math.sqrt(r * r - o * o))
    for box in boxes:
        for x, y in ((box[0], box[1]), (box[0], box[3]), (box[2], box[1]), (box[2], box[3])):
            ahead, aside = (x - px) * c + (y - py) * s, (y - py) * c - (x - px) * s
            if ahead > 0 and abs(aside) < r:
                free = min(free, ahead - math.sqrt(r * r - aside * aside))
    return max(free, 0.0)


@njit()
def true_speed(now):
    c, s = math.cos(now[4]), math.sin(now[4])
    return now[2] * c + now[3] * s, now[3] * c - now[2] * s, now[5]


@njit()
def flight(ticks, pick, at, own, other, speed, walls, dice, spare, rng, now, room, boxes, cells, unseen, physics, draft, obs, knobs, trouble, weak):
    hits, mind, was_free = 0, other[0], 0.0
    luck = spare if speed or walls else dice
    moves = np.zeros(ticks, np.int8)
    for t in range(ticks):
        move = pick(obs[-LOOKS:], *own, luck)
        if speed or walls:
            ahead, aside, spin = true_speed(now) if speed else (own[0][at], own[0][at + 1], own[0][at + 2])
            c, s = math.cos(spin * TICK), math.sin(spin * TICK)
            mind[at], mind[at + 1], mind[at + 2] = ahead * c + aside * s, aside * c - ahead * s, spin
            looks, phase = obs[-LOOKS:].copy(), mind[0]
            if walls:
                free, left, right = [way(now, room, boxes, weak, knobs[12], turn) for turn in (0.0, SIDE, -SIDE)]
                looks[-20], looks[-10] = was_free, free / MAX_M
                was_free = looks[-10]
            move = pick(looks, *other, dice)
            if walls and phase == GO and mind[0] in (BRAKE, TURN):
                mind[2] = simple_pilot.LEFT if left > right else simple_pilot.RIGHT
                if mind[0] == TURN:
                    move = int(mind[2])
        moves[t] = move
        hits += step(rng, move, now, room, boxes, cells, unseen, physics, draft, obs, knobs, trouble, weak)[1]
    return hits, moves


def fly(env, name, told, dice, seconds=TRIP_S):
    """Floor seen, hard hits and every move of one trip, from where env stands. env stays as it was."""
    unseen = env._unseen.copy()
    hits, moves = flight(round(seconds / TICK), *minds(name), told in ("speed", "both"), told in ("walls", "both"), np.random.default_rng(dice), np.random.default_rng(0),
                         copy.deepcopy(env.np_random), env.now.copy(), env.room, env.boxes, env._floor, unseen, np.array(env.physics, float), env.air_now, env.obs.copy(),
                         env.knobs, np.array(env.trouble, float), env.weak)
    return (~unseen).sum() * FLOOR_CELL ** 2, hits, moves


def fly_home(seed, trips, paths):
    """Floor and hits of every trip in one home: trip, level, body, eyes, pilot, told."""
    houses, got = [judge.home(seed, level) for level in LEVELS], []
    for k, house, body, eyes in itertools.product(range(trips), houses, BODIES, EYES):
        if k and body != BODIES[0]:
            got += [(np.nan, np.nan)] * len(PILOTS) * len(TOLD)
            continue
        house["seed"] = seed + NEW_TRIP * k
        env = judge.start(house, body, paths[eyes])
        got += [fly(env, name, told, [11, house["seed"]])[:2] if not k or name == "careful" else (np.nan, np.nan) for name in PILOTS for told in TOLD]
    return np.array(got, np.float32).reshape(trips, len(LEVELS), len(BODIES), len(EYES), len(PILOTS), len(TOLD), 2)


def try_home(job):
    """The home's trips, or why it can't be flown."""
    try:
        return fly_home(*job)
    except (RuntimeError, ValueError) as why:
        return f"{job[0]} ({why})"


def clear_cut(got):
    """True when half the homes already settle it: with enough hits untold, told both hits at most a fifth in all four sums, or in one of them no less than untold."""
    told, untold = (np.nansum(got[:, :, :, :, 0, :, t, 1], (0, 1, 2)) for t in (3, 0))
    enough = untold >= ENOUGH
    return bool((enough & (told <= untold / 5)).all() or (enough & (told >= untold)).any())


def fall(told, untold):
    """Hits told as a share of hits untold, with its 95% range from drawing the homes again 4,000 times."""
    dice = np.random.default_rng(0)
    draws = np.array([[told[i].sum(), untold[i].sum()] for i in dice.integers(len(told), size=(4000, len(told)))])
    low, high = np.percentile(draws[:, 0] / np.maximum(draws[:, 1], 1), (2.5, 97.5))
    return told.sum() / max(untold.sum(), 1), low, high


def table(got):
    """got is home, trip, level, body, eyes, pilot, told, (floor, hits)."""
    lines, by_home = [], np.nanmean(got, 1)
    hits = np.nansum(got[..., 1], (1, 2))
    for e, b, p in itertools.product(range(len(EYES)), range(len(BODIES)), range(len(PILOTS))):
        lines += ["", f"{('front sensor only', 'both sensors')[e]}, {('middle body', 'body drawn from the guesses')[b]}, {PILOTS[p]} pilot, {np.isfinite(got[:, :, 0, b, e, p, 0, 0]).sum()} trips a number",
                  f"{'told':<9}{'empty: hits in 1000 trips':<32}{'floor m2':<15}{'furnished: hits in 1000 trips':<32}{'floor m2':<15}hits next to told nothing"]
        for t, told in enumerate(TOLD):
            cells = []
            for v in range(len(LEVELS)):
                floor, hard = by_home[:, v, b, e, p, t].T
                cells += [f"{1000 * hard.mean():.2f} +-{1000 * judge.margin(hard):.2f} ({np.nansum(got[:, :, v, b, e, p, t, 1]):.0f})".ljust(32), f"{floor.mean():.2f} +-{judge.margin(floor):.2f}".ljust(15)]
            share = "" if not t else "{:.0%} ({:.0%} to {:.0%})".format(*fall(hits[:, b, e, p, t], hits[:, b, e, p, 0]))
            lines.append(f"{told:<9}{''.join(cells)}{share}")
    shares = [fall(hits[:, b, 0, p, 3], hits[:, b, 0, p, 0])[0] for b in range(len(BODIES)) for p in range(len(PILOTS))]
    return "\n".join([*lines, "", "BUILD THE GUESSER" if max(shares) <= 0.5 else "DROP IT"])


def change(path, settings):
    """Her body file with these values changed. A name it doesn't have stops the run, or she would quietly fly the old body."""
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    for name, value in settings.items():
        if name not in raw:
            raise SystemExit(f"body.json has no {name}")
        raw[name]["value"] = json.loads(value)
    pathlib.Path(path).write_text(json.dumps(raw), encoding="utf-8")


def main(argv):
    first, last, trips = map(int, argv[:3])
    settings, out = dict(a.split("=", 1) for a in argv[3:] if "=" in a), [a for a in argv[3:] if "=" not in a]
    if first not in HOMES or last not in HOMES:
        raise SystemExit("practice homes 20000 to 39999 only")
    with tempfile.TemporaryDirectory() as folder:
        paths = judge.bodies(EYES, folder)
        for path in paths.values():
            change(path, settings)
        jobs = [(seed, trips, paths) for seed in range(first, last + 1)]
        half = len(jobs) // 2
        with multiprocessing.Pool(CREW) as crew:
            flown = list(crew.imap(try_home, jobs[:half]))
            stopped = half > 0 and clear_cut(np.array([home for home in flown if not isinstance(home, str)]))
            flown += [] if stopped else crew.imap(try_home, jobs[half:])
    done, skipped = [home for home in flown if not isinstance(home, str)], [why for why in flown if isinstance(why, str)]
    if out:
        np.savez_compressed(out[0], got=np.array(done))
    print(f"homes {first} to {last}, {trips} trips each, body.json {settings or 'as it is'}, {len(done)} homes flown, {len(skipped)} can't be built and are skipped for everyone: {', '.join(skipped) or 'none'}. {'Stopped half way, it was clear cut' if stopped else 'Flown to the end'}")
    print(table(np.array(done)))


if __name__ == "__main__":
    main(sys.argv[1:])
