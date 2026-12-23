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
LOW = np.array([0.8, 0.5, 0.0, -0.03, 20, 0.03, 1.5, 8, -0.5, 0.005, 5, 0.0, 0.0, 0.0, 0.0, 0.02, 0])
HIGH = np.array([2.9, 2.9, 15.0, 0.06, 200, 0.2, 3.2, 60, 1.0, 0.08, 60, 0.6, 0.6, 0.3, 0.3, 0.3, 40])
WHOLE = [KNOBS.index(k) for k in ("brake_ticks", "turn_ticks", "unspin_ticks", "drift_ticks")]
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


def worker(jobs, answers, seeds, starts):
    trips = [make_trips((seeds, starts, 1)), make_trips((PICK, 6, 2))]
    answers.put(None)
    while (job := jobs.get()) is not None:
        n, which, knobs, at = job
        chosen = trips[which] if at is None else [trips[which][i] for i in at]
        answers.put((n, pay(knobs, chosen)))


def worth(flown):
    return float((flown[:, 2] - HIT_PRICE * flown[:, 3]).mean())


def main(minutes, out, start=None):
    begin, rng = time.time(), np.random.default_rng(int(time.time()))
    first = Pilot(start).knobs.clip(LOW, HIGH)
    jobs, answers = multiprocessing.Queue(), multiprocessing.Queue()
    crew = [multiprocessing.Process(target=worker, args=(jobs, answers, TRAIN, 4), daemon=True) for _ in range(WORKERS)]
    for w in crew:
        w.start()
    for _ in crew:
        answers.get()
    print(f"{len(TRAIN) * 4} practice trips and {len(PICK) * 6} picking trips ready after {time.time() - begin:.0f} s", flush=True)

    def ask(which, sets, at=None):
        for n, knobs in enumerate(sets):
            jobs.put((n, which, knobs, at))
        back = dict(answers.get() for _ in sets)
        return [back[n] for n in range(len(sets))]

    simple = np.array([START[k] for k in KNOBS], float)
    middle, spread, best, round_no = first, 0.15 * (HIGH - LOW), [], 0
    while time.time() - begin < 60 * float(minutes):
        at = rng.choice(len(TRAIN) * 4, ROUND_TRIPS, replace=False)
        tries = np.clip(middle + rng.normal(size=(TRIES, len(KNOBS))) * spread, LOW, HIGH)
        tries[0] = middle
        tries[:, WHOLE] = tries[:, WHOLE].round()
        flown = ask(0, [simple, *tries], at)
        scores = np.array([worth(f) for f in flown[1:]])
        top = tries[np.argsort(-scores)[:KEEP]]
        middle, spread = 0.4 * middle + 0.6 * top.mean(0), np.maximum(0.4 * spread + 0.6 * top.std(0), 0.02 * (HIGH - LOW))
        round_no += 1
        print(f"round {round_no} at {time.time() - begin:.0f} s: simple pilot {worth(flown[0]):.2f}, middle {scores[0]:.2f}, best {scores.max():.2f}, average {scores.mean():.2f}", flush=True)
        if round_no % 5 == 0:
            now = middle.copy()
            now[WHOLE] = now[WHOLE].round()
            base, new = ask(1, [simple, now])
            best.append((worth(new), now))
            print(f"  picking houses: simple pilot {worth(base):.2f} ({base[:, 2].mean():.2f} m2, {base[:, 3].mean():.3f} hits), now {worth(new):.2f} ({new[:, 2].mean():.2f} m2, {new[:, 3].mean():.3f} hits)", flush=True)
            knobs = max(best, key=lambda b: b[0])[1]
            whole = {k: int(v) if n in WHOLE else round(float(v), 4) for n, (k, v) in enumerate(zip(KNOBS, knobs))}
            pathlib.Path(out).write_text(json.dumps({"knobs": whole}, indent=1) + "\n", encoding="utf-8", newline="\n")
    for _ in crew:
        jobs.put(None)
    print("kept", pathlib.Path(out).read_text(encoding="utf-8"))


if __name__ == "__main__":
    main(*sys.argv[1:])
