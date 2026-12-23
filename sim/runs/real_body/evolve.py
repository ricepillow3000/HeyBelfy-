"""Practice for pilot.py: try many sets of knobs on whole trips, keep the best few, try again near them (the cross entropy method).
Run: python evolve.py MINUTES OUT.json [START.json]
Houses: seeds 10100 to 10399, half of the trips on level 11 (household homes), the rest shared by levels 0, 5, 9 and 10. The last 60 houses only pick the winner.
Each trip draws its start, her body from body.json's ranges (half of the trips, the rest fly the middle body) and a room air from still to TOP_AIR m/s.
All sets of knobs in a round fly the same trips. A trip pays its new floor in m2 minus HIT_PRICE for each hard hit."""
import json
import multiprocessing
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import fast
import homes
import numpy as np
from fast import FastEnv
from house_by_house import ready
from numba import njit
from pilot import BODY_NUMBERS, KNOBS, START, STATE, Pilot, think
from real_body import TICK, TRIP_S, shaken

TOP_AIR, HIT_PRICE = 0.15, 4.0
TRAIN, PICK = range(10_100, 10_340), range(10_340, 10_400)
LEVELS = (11, 0, 11, 5, 11, 9, 11, 10)
WORKERS, TRIES, KEEP, ROUND_TRIPS = 4, 32, 8, 480
REACH = {"near": (0.3, 2.5), "per_speed": (0, 20), "slow": (-0.05, 0.08), "cruise": (0.02, 0.2), "mix": (0.1, 0.95), "cone": (0.1, 3.2), "back_cone": (0, 2),
         "aim": (0.02, 0.6), "still": (0.005, 0.2), "turn_cost": (0, 6), "side": (0, 1), "away": (-1, 4), "unknown": (0, 4), "forget": (0, 0.05), "patience": (5, 200),
         "trust": (0, 0.6), "air": (0, 0.3), "guard": (0.02, 0.5)}
LOW, HIGH = np.array([REACH[k] for k in KNOBS], float).T
quick = njit(think)


@njit
def trip(rng, knobs, numbers, now, room, boxes, cells, unseen, physics, air, obs, body_knobs):
    memory, seen, hits = np.zeros(STATE), 0, 0
    for _ in range(round(TRIP_S / TICK)):
        new, hard, _ = fast.step(rng, quick(obs, memory, knobs, numbers), now, room, boxes, cells, unseen, physics, air, obs, body_knobs)
        seen += new
        hits += hard
    return seen, hits


def make_trips(job):
    """starts trips in each of these houses, ready to fly: the state of a fresh trip and the dice to go on with."""
    seeds, starts, salt = job
    out = []
    for seed in seeds:
        level = LEVELS[seed % len(LEVELS)]
        home = ready(homes.make_home(seed, level))
        for k in range(starts):
            env, rng = FastEnv(homes=[home]), np.random.default_rng([seed, k, salt])
            env.reset(seed=int(rng.integers(1 << 31)) + 10_000)
            env.air_now[0] = rng.uniform(0, TOP_AIR)
            physics = shaken(rng) if rng.random() < 0.5 else env.physics
            out.append((level, int(rng.integers(1 << 62)), env.now, env.room, env.boxes, env._floor, env._unseen, np.array(physics, float), env.air_now, env.obs, env.knobs))
    return out


def pay(knobs, trips):
    """Floor and hits of every trip for one set of knobs."""
    out = []
    for level, dice, now, room, boxes, cells, unseen, physics, air, obs, body_knobs in trips:
        seen, hits = trip(np.random.default_rng(dice), knobs, BODY_NUMBERS, now.copy(), room, boxes, cells, unseen.copy(), physics, air, obs.copy(), body_knobs)
        out.append((level, air[0], seen * E.FLOOR_CELL ** 2, hits))
    return np.array(out)


def hold(*made):
    global TRIPS
    TRIPS = made


def fly_all(job):
    which, knobs, at = job
    return pay(knobs, [TRIPS[which][i] for i in at])


def worth(flown):
    return float((flown[:, 2] - HIT_PRICE * flown[:, 3]).mean())


def main(minutes, out, start=None):
    begin, rng = time.time(), np.random.default_rng(0)
    with multiprocessing.Pool(WORKERS) as crew:
        practice, picking = (sum(crew.map(make_trips, [([seed], starts, salt) for seed in seeds], 5), []) for seeds, starts, salt in ((TRAIN, 6, 1), (PICK, 12, 2)))
    print(f"{len(practice)} practice trips and {len(picking)} picking trips ready after {time.time() - begin:.0f} s", flush=True)
    untrained, middle, spread, best, round_no = Pilot().knobs, Pilot(start).knobs, 0.15 * (HIGH - LOW), [], 0
    with multiprocessing.Pool(WORKERS, hold, (practice, picking)) as crew:
        while time.time() - begin < 60 * float(minutes):
            at = rng.choice(len(practice), ROUND_TRIPS, replace=False)
            tries = np.clip(middle + rng.normal(size=(TRIES, len(KNOBS))) * spread, LOW, HIGH)
            tries[0] = middle
            old, *flown = crew.map(fly_all, [(0, knobs, at) for knobs in (untrained, *tries)], 1)
            scores = np.array([worth(f) for f in flown])
            top = tries[np.argsort(-scores)[:KEEP]]
            middle, spread = 0.4 * middle + 0.6 * top.mean(0), np.maximum(0.4 * spread + 0.6 * top.std(0), 0.02 * (HIGH - LOW))
            round_no += 1
            print(f"round {round_no} at {time.time() - begin:.0f} s: untrained pilot {worth(old):.2f}, middle {scores[0]:.2f}, best {scores.max():.2f}, average {scores.mean():.2f}", flush=True)
            if round_no % 5 == 0:
                old, new = crew.map(fly_all, [(1, knobs, range(len(picking))) for knobs in (untrained, middle)], 1)
                best.append((worth(new), middle))
                print(f"  picking houses: untrained pilot {worth(old):.2f} ({old[:, 2].mean():.2f} m2, {old[:, 3].mean():.3f} hits), now {worth(new):.2f} ({new[:, 2].mean():.2f} m2, {new[:, 3].mean():.3f} hits)", flush=True)
                knobs = max(best, key=lambda b: b[0])[1]
                pathlib.Path(out).write_text(json.dumps({"knobs": {k: round(float(v), 4) for k, v in zip(KNOBS, knobs)}}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("kept", pathlib.Path(out).read_text(encoding="utf-8"))


if __name__ == "__main__":
    main(*sys.argv[1:])
