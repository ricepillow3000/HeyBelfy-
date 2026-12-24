"""Would a memory network that guesses her speed and the walls she can't see be worth building? Tell two pilots the truth instead, and count hard hits.

Run: python ceiling.py FIRST LAST FOLDER TRIPS TRIPS TRIPS TRIPS     (homes 20000 to 39999 only)
     python ceiling.py count TRIPS     (hits of the pilots told nothing on homes 29000 to 29149, front sensor only, to work out how many trips the run needs)
The four TRIPS are trips a home: the simple and the careful pilot on the middle body, then the same two on the drawn one.
FOLDER keeps every home as it lands, and a run started again picks up from there. Use a new folder when the body or this file changes.

Both pilots think with the very code on main. What they are told, and nothing else, changes:
  nothing: only her own looks.
  speed: how fast she really flies ahead, slides sideways and spins, so she stops guessing it.
  walls: how far her whole width can really fly ahead, as her front reading, and which side has more room 45 degrees off her nose when she picks a side to turn to.
         Her left reading stays her own.
  both: speed and walls.
Her body flies like her real chip (like_chip in real_body.py). It's the middle of body.json, or one drawn from its guess ranges for every trip. The air is 0.05 m/s.
ceiling_rule.txt says what counts as a win, and when the run may stop half way."""
import copy
import itertools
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
from fast import FastEnv, njit, ray, step
from real_body import MAX_M, SLOTS, TICK, TRIP_S

HOMES = range(20_000, 40_000)
SIDE = math.radians(45)
EYES, BODIES, LEVELS, AIR = ("front", "28"), ("middle", "drawn"), (0, 9), 0.05
PILOTS, TOLD = ("simple", "careful"), ("nothing", "speed", "walls", "both")
NEW_TRIP = 1_000_000
CREW, ENOUGH = 2, 20
COUNTED, HALF = range(29_000, 29_150), 47.1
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
def flight(ticks, pick, at, own, other, speed, walls, dice, spare, rng, now, room, boxes, cells, unseen, drawn, draft, obs, knobs, weak):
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
        hits += step(rng, move, now, room, boxes, cells, unseen, drawn, draft, obs, knobs, weak, True)[1]
    return hits, moves


def start(house, body, path):
    """Her at the start of a trip, flying like her chip. The drawn body is her push, drag, turning, push curve and Wi-Fi delay."""
    env = FastEnv(homes=[house], body_path=path, air=AIR, shake=body == "drawn", like_chip=True)
    env.reset(seed=house["seed"])
    env.air_now[0] = AIR
    return env


def fly(env, name, told, dice, seconds=TRIP_S):
    """Floor seen, hard hits and every move of one trip, from where env stands. env stays as it was."""
    unseen = env._unseen.copy()
    hits, moves = flight(round(seconds / TICK), *minds(name), told in ("speed", "both"), told in ("walls", "both"), np.random.default_rng(dice), np.random.default_rng(0),
                         copy.deepcopy(env.np_random), env.now.copy(), env.room, env.boxes, env._floor, unseen, np.array((*env.physics, *env.trouble, *env.chip), float),
                         env.air_now, env.obs.copy(), env.knobs, env.weak)
    return (~unseen).sum() * FLOOR_CELL ** 2, hits, moves


def fly_home(seed, trips, paths):
    """Floor and hits of every trip in one home: trip, level, body, eyes, pilot, told. trips is how many for each body and pilot."""
    houses = [judge.home(seed, level) for level in LEVELS]
    got = np.full((np.max(trips), len(LEVELS), len(BODIES), len(EYES), len(PILOTS), len(TOLD), 2), np.nan, np.float32)
    for (b, body), (v, house) in itertools.product(enumerate(BODIES), enumerate(houses)):
        for k, (e, eyes) in itertools.product(range(max(trips[b])), enumerate(EYES)):
            house["seed"] = seed + NEW_TRIP * k
            env = start(house, body, paths[eyes])
            for (p, name), (t, told) in itertools.product(enumerate(PILOTS), enumerate(TOLD)):
                if k < trips[b][p]:
                    got[k, v, b, e, p, t] = fly(env, name, told, [11, house["seed"]])[:2]
    return got


def count_home(job):
    """Hits of the pilots told nothing in one home: level, body, pilot."""
    seed, trips, path = job
    hits = np.zeros((len(LEVELS), len(BODIES), len(PILOTS)))
    for (v, level), (b, body) in itertools.product(enumerate(LEVELS), enumerate(BODIES)):
        house = judge.home(seed, level)
        for k in range(trips):
            house["seed"] = seed + NEW_TRIP * k
            env = start(house, body, path)
            hits[v, b] += [fly(env, name, "nothing", [11, house["seed"]])[1] for name in PILOTS]
    return hits


def count(trips, homes=COUNTED):
    """Hits told nothing in every sum of the rule, and the trips it takes to see them fall by half, with judge's 95% range."""
    with tempfile.TemporaryDirectory() as folder:
        hits = np.array([count_home((seed, trips, judge.bodies(EYES[:1], folder)["front"])) for seed in homes])
    for b, p in itertools.product(range(len(BODIES)), range(len(PILOTS))):
        sums = hits[:, :, b, p].sum(1) / (2 * trips)
        need = [f"{HALF / rate:,.0f}" if rate > 0 else "no end of" for rate in (sums.mean(), sums.mean() + judge.margin(sums), sums.mean() - judge.margin(sums))]
        print(f"{BODIES[b]} body, {PILOTS[p]} pilot: {hits[:, :, b, p].sum():.0f} hits in {2 * trips * len(hits):,} trips (empty {hits[:, 0, b, p].sum():.0f}, furnished {hits[:, 1, b, p].sum():.0f}), "
              f"{sums.mean():.5f} +-{judge.margin(sums):.5f} a trip. Seeing half takes {need[0]} trips, {need[1]} to {need[2]}")


def try_home(job):
    """The home's trips, from its file when it already flew, or why it can't be flown."""
    seed, trips, paths, folder = job
    file = pathlib.Path(folder) / f"{seed}.npy"
    if not file.exists():
        try:
            got = fly_home(seed, trips, paths)
        except (RuntimeError, ValueError) as why:
            return f"{seed} ({why})"
        np.save(file.with_suffix(".part.npy"), got)
        file.with_suffix(".part.npy").replace(file)
    return np.load(file)


def clear_cut(got):
    """True when half the homes already settle it: with enough hits untold, told both hits at most a fifth in all four sums, or in one of them no less than untold."""
    told, untold = (np.nansum(got[:, :, :, :, 0, :, t, 1], (0, 1, 2)) for t in (3, 0))
    enough = untold >= ENOUGH
    return bool((enough & (told <= untold / 5)).all() or (enough & (told >= untold)).any())


def fall(told, untold):
    """Hits told as a share of hits untold, with its 95% range from drawing the homes again 4,000 times. No hits untold means nothing can fall."""
    if not untold.sum():
        return math.nan, math.nan, math.nan
    dice = np.random.default_rng(0)
    draws = np.array([[told[i].sum(), untold[i].sum()] for i in dice.integers(len(told), size=(4000, len(told)))])
    low, high = np.percentile(draws[:, 0] / np.maximum(draws[:, 1], 1), (2.5, 97.5))
    return told.sum() / untold.sum(), low, high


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
            share = "" if not t else "{:.0%} ({:.0%} to {:.0%})".format(*fall(hits[:, b, e, p, t], hits[:, b, e, p, 0])).replace("nan% (nan% to nan%)", "no hits to compare")
            lines.append(f"{told:<9}{''.join(cells)}{share}")
    shares = [fall(hits[:, b, 0, p, 3], hits[:, b, 0, p, 0])[0] for b in range(len(BODIES)) for p in range(len(PILOTS))]
    few = "" if hits[:, :, 0, :, 0].sum(0).min() >= ENOUGH else f", but one of the four sums has under {ENOUGH} hits told nothing, too few to be sure"
    return "\n".join([*lines, "", ("BUILD THE GUESSER" if all(share <= 0.5 for share in shares) else "DROP IT") + few])


def main(argv):
    if argv[0] == "count":
        return count(int(argv[1]))
    first, last, trips = int(argv[0]), int(argv[1]), np.array(argv[3:], int).reshape(len(BODIES), len(PILOTS))
    if first not in HOMES or last not in HOMES:
        raise SystemExit("practice homes 20000 to 39999 only")
    pathlib.Path(argv[2]).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        paths = judge.bodies(EYES, folder)
        jobs = [(seed, trips, paths, argv[2]) for seed in range(first, last + 1)]
        half = len(jobs) // 2
        with multiprocessing.Pool(CREW) as crew:
            flown = list(crew.imap(try_home, jobs[:half]))
            stopped = half > 0 and clear_cut(np.array([home for home in flown if not isinstance(home, str)]))
            flown += [] if stopped else crew.imap(try_home, jobs[half:])
    done, skipped = [home for home in flown if not isinstance(home, str)], [why for why in flown if isinstance(why, str)]
    print(f"homes {first} to {last}, {trips.tolist()} trips a home, flying like her chip, {len(done)} homes flown, {len(skipped)} can't be built and are skipped for everyone: {', '.join(skipped) or 'none'}. {'Stopped half way, it was clear cut' if stopped else 'Flown to the end'}")
    print(table(np.array(done)))


if __name__ == "__main__":
    main(sys.argv[1:])
