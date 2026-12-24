"""How far does Belfy get through a house with only the parts on her list? The plan is in CROSS_HOUSE_RULE.md, the answer in CROSS_HOUSE.md. Trains nothing.

Run: python cross_house.py OUT.csv --players simple careful t1 random --senses today      (every home in the rule, one line a trip)
     python cross_house.py OUT.csv --table                                                (the tables from that file)

She flies fast.py's like_chip body. Middle is body.json's middle numbers in 0.05 m/s air. Drawn picks her push, drag, turning, Wi-Fi delay and
air again every trip from body.json's guess ranges, since nobody has measured them.
A door counts when her whole body is through it. Going back out counts again. Standing in the doorway counts nothing.
A minute is stuck when she never gets STUCK_M from where she began it."""
import argparse
import collections
import csv
import functools
import math
import multiprocessing
import pathlib
import pickle
import sys
import tempfile
from typing import NamedTuple

HERE = pathlib.Path(__file__).resolve().parent
MAIN = pathlib.Path("C:/Users/john4/Claude/Projects/HeyBelfy/sim/runs/notes-1223/models/hb399b_t1.zip")
sys.path[:0] = [str(HERE.parent / "brain_race"), str(HERE.parent / "real_body"), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import homes
import judge
import numpy as np
import real_home
from fast import FastEnv
from real_body import SLOTS, TICK

SECONDS = 600
STUCK_M = 0.25
PER_LEVEL = 100
IN_REAL = 50
HOMES = range(40_000, 43_000)
PRACTICE = range(43_000, 44_000)
PLAYERS = {"simple": "pilot", "careful": f"{HERE.parent / 'real_body' / 'pilot.py'}:Pilot", "t1": str(MAIN), "random": "random"}
EYES = {"today": "front"}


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
    body: str
    rooms: int
    doors: int
    back: bool
    stuck: int
    hard: int
    floor: float
    metres: float
    met: str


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
    """Rooms she was in (the first counts), doors she got her whole body through, whether she came home, and stuck minutes.
    trace is her middle at every look."""
    here = start = next(k for at in trace for k, room in enumerate(plan.rooms) if any(gap(at, rect) == 0 for rect in room))
    seen, doors, back, door = {here}, 0, False, None
    for at, last in zip(trace[1:], trace):
        if math.dist(at, last) > 0.1:
            raise ValueError(f"she went from {last} to {at} in one look, through a wall")
        inside = next((d for d in plan.doors if gap(at, d) == 0), None)
        if inside is not None:
            door = inside
            continue
        room = next((k for k, rects in enumerate(plan.rooms) if any(gap(at, rect) == 0 for rect in rects)), here)
        if room != here and (min(gap(at, rect) for rect in plan.rooms[here]) if door is None else gap(at, door)) >= r - 0.001:
            here, doors, door = room, doors + (door is not None), None
            seen.add(here)
            back |= here == start
    minute = round(60 / TICK)
    blocks = [trace[i:i + minute] for i in range(0, len(trace) - minute + 1, minute)]
    return len(seen), doors, back, sum(np.hypot(*(b - b[0]).T).max() < STUCK_M for b in blocks)


def start(plan, seed, body, senses, folder):
    env = FastEnv(homes=[plan.house], air=0.05, shake=body == "drawn", like_chip=True, body_path=judge.bodies([EYES[senses]], folder)[EYES[senses]])
    env.reset(seed=seed)
    return env


def fly(who, plan, seed, name, senses, body, seconds, folder):
    env = start(plan, seed, body, senses, folder)
    met, obs, trace, hard = judge.fingerprint(env), env.obs.copy(), [env.pos.copy()], 0
    who.reset()
    for _ in range(round(seconds / TICK)):
        obs, _, _, _, info = env.step(int(who.pick(who.observe(obs[-len(SLOTS):]))))
        trace.append(env.pos)
        hard += info["hard"]
    trace = np.array(trace)
    rooms, doors, back, stuck = count(trace[:-1], plan, env.radius)
    return Trip(plan.name, seed, name, senses, body, rooms, doors, back, stuck, hard, round(env.floor_seen(), 2), round(float(np.hypot(*np.diff(trace, axis=0).T).sum()), 1), met)


def one_home(job):
    seed, home, players, senses, bodies, seconds, folder = job
    plan = practice(seed, home) if type(home) is int else real(home)
    return [fly(judge.player(PLAYERS[name]), plan, seed, name, sense, body, seconds, folder) for body in bodies for sense in senses for name in players]


def jobs(first):
    """(seed, home) for every trip in the rule, or for a small practice run on homes from first up."""
    if first is None:
        yield from ((HOMES.start + 1000 * i + k, level) for i, level in enumerate((7, 8, 9)) for k in range(PER_LEVEL))
        yield from ((HOMES.start + k, plan.stem) for plan in real_home.plans() for k in range(IN_REAL))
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


def table(rows):
    blocks = collections.defaultdict(list)
    for t in rows:
        blocks[t["body"], "practice" if t["home"].startswith("level") else "real", t["senses"], t["player"]].append(t)
    lines = ["| body | homes | senses | player | trips | rooms seen | 1+ doors | 2+ doors | 3+ doors | came home | doors a trip | hard hits | stuck minutes | metres |", "|" + "---|" * 14]
    for key, trips in sorted(blocks.items()):
        rooms, doors, hard, stuck, metres = (np.array([float(t[k]) for t in trips]) for k in ("rooms", "doors", "hard", "stuck", "metres"))
        n, back = len(trips), sum(t["back"] == "True" for t in trips)
        cells = [*key, n, mean(rooms), *(share(int((doors >= k).sum()), n) for k in (1, 2, 3)), share(back, n), mean(doors), mean(hard), mean(stuck), mean(metres)]
        lines.append("| " + " | ".join(map(str, cells)) + " |")
    return "\n".join(lines)


def main(argv):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("out", type=pathlib.Path)
    ask.add_argument("--players", nargs="+", choices=PLAYERS, default=list(PLAYERS))
    ask.add_argument("--senses", nargs="+", choices=EYES, default=["today"])
    ask.add_argument("--bodies", nargs="+", choices=("middle", "drawn"), default=["middle", "drawn"])
    ask.add_argument("--first", type=int, help="a small practice run on 60 homes from this one up")
    ask.add_argument("--seconds", type=float, default=SECONDS)
    ask.add_argument("--jobs", type=int, default=1)
    ask.add_argument("--table", action="store_true")
    said = ask.parse_args(argv)
    if not said.table:
        with tempfile.TemporaryDirectory() as folder:
            todo = [(seed, home, said.players, said.senses, said.bodies, said.seconds, folder) for seed, home in jobs(said.first)]
            if said.jobs == 1:
                trips = [t for job in todo for t in one_home(job)]
            else:
                with multiprocessing.Pool(said.jobs) as crew:
                    trips = [t for done in crew.imap(one_home, todo) for t in done]
        half = said.out.with_suffix(".part")
        with half.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([Trip._fields, *trips])
        half.replace(said.out)
    print(table(csv.DictReader(said.out.open(encoding="utf-8"))))


if __name__ == "__main__":
    main(sys.argv[1:])
