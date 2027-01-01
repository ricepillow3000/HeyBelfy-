"""Door school: a small memory network learns to go from room to room. RULE.md says what is trained and scored, and was written first.

Run: python school.py learn told 0        (told: she knows everything. nose: only her nose sensor. both: her nose and the one 28 degrees left)
     python school.py score OUT.csv random wall saved/paddles/nose_0.json saved/paddles/nose_1.json --powers 0.6 1 --doors 0.9 0.71
     python school.py table OUT.csv        (the runs of one kind averaged, and how much they beat each rival, trip by trip)
     python school.py knows saved/paddles/nose_0.json   (what her memory knows, one thing at a time, in homes she never practised in)
     python school.py picks saved/paddles/nose_0.json   (how often she picks each move. The forward one is also how often she does the same as always forward)
     python school.py half OUT.csv         (for scores/air.csv: how fast she must be, for each air speed, to reach a new room in half of the trips)

Lessons start close to a door and facing it. When 60% of the last 2,000 lessons end in a new room, or a seventh of the tries are gone, the next ones start farther away. One lesson in four is an old one.
Whatever she knows, the part that only judges her in practice is told everything. It never flies.
Every brain is also saved early, after 30% of its tries. That's when a copying one has just let go of the pilot.
With --copy it first copies the hand made wall pilot, looking at its own flights, then lets go and learns from its own pay.
Every brain gets the same number of tries, not minutes, so a busy PC doesn't make a worse brain.
With --guess her memory also has to guess, in practice only, everything the told brain knows, like where the next door is.
A brain picks a move once every 4 looks, 1.2 s, from those 4 looks and its memory."""
import argparse
import csv
import ctypes
import hashlib
import io
import itertools
import json
import os
import pathlib
import sys
import time
from typing import NamedTuple

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import night

CODE = night.version()

import flock
import numpy as np
import torch
from torch import nn
from real_body import BODY, MAX_M

sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent / "sim_to_real"))
import cross_house

HERE = pathlib.Path(__file__).resolve().parent
torch.set_num_threads(1)
SENSES = {"told": ("front", flock.TOLD), "nose": ("front", flock.LOOKS), "both": ("28", flock.LOOKS)}
SIZE, MOVES, EARLY = 128, 5, 0.3
MOST_HITS, T95 = 20, (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31)
STOP = BODY["stop_mm"] / 1000
HOW = {"flock": 1024, "decisions": 64, "passes": 4, "parts": 4, "lr": 5e-4, "gamma": 0.995, "smooth": 0.95, "clip": 0.2, "curious": 0.01, "pass_mark": 0.6, "window": 2000, "copy": 0.0, "guess": 0.0, "hit": flock.HIT}


class Lesson(NamedTuple):
    near: float
    facing: float
    seconds: float


TRIPS = {"at a door": Lesson(2.0, 0.5, 300), "whole house": Lesson(np.inf, np.pi, 600)}
THINGS = ("speed ahead", "speed sideways", "spin", "left flap", "right flap", "backing off", "air ahead", "air sideways", "push", "drag", "top spin", "time to spin up", "push curve", "Wi-Fi delay", "way to go",
          *(f"way {far}, {side}" for far in ("soon", "later", "far") for side in ("ahead", "aside")), *(f"wall at {45 * k}" for k in range(8)), *(f"last look {k}" for k in range(10)),
          "time left", "a room left", "door ahead", "door aside", "door faces ahead", "door faces aside", "door width", "power", "fold")
MOVE_NAMES = ("nothing", "forward", "back", "left", "right")
LIGHTS = {"d": "dim", "o": "office", "s": "sunny"}
BRIGHTER = (3.7, 13.6)
LESSONS = (Lesson(2.0, 0.5, 120), Lesson(2.5, 1.0, 180), Lesson(3.5, 2.0, 300), Lesson(5.0, np.pi, 450), Lesson(np.inf, np.pi, 600))


class Net(nn.Module):
    def __init__(self, sees):
        super().__init__()
        self.eye, self.cell, self.will = nn.Linear(sees, SIZE), nn.LSTMCell(SIZE, SIZE), nn.Linear(2 * SIZE, MOVES)
        self.worth = nn.Sequential(nn.Linear(flock.TOLD + SIZE, SIZE), nn.Tanh(), nn.Linear(SIZE, SIZE), nn.Tanh(), nn.Linear(SIZE, 1))
        self.guess = nn.Linear(SIZE, flock.TOLD)
        nn.init.orthogonal_(self.will.weight, 0.01)

    def forward(self, seen, told, memory):
        eye = torch.tanh(self.eye(seen))
        memory = self.cell(eye, memory)
        return self.will(torch.cat([eye, memory[0]], 1)), self.worth(torch.cat([told, memory[0].detach()], 1))[:, 0], memory

    def look_back(self, seen, told, memory, fresh):
        """A whole piece of practice at once, much faster than move by move. fresh says where a trip began, so her memory starts empty there."""
        eye, kept = torch.tanh(self.eye(seen)), []
        for see, stay in zip(eye.unbind(), (1 - fresh)[:, :, None].unbind()):
            memory = self.cell(see, (memory[0] * stay, memory[1] * stay))
            kept.append(memory[0])
        kept = torch.stack(kept)
        return self.will(torch.cat([eye, kept], 2)), self.worth(torch.cat([told, kept.detach()], 2))[:, :, 0], kept

    def layers(self):
        return {name: np.round(p.detach().cpu().numpy().astype(float), 6).tolist() for name, p in self.named_parameters() if not name.startswith(("worth", "guess"))}


def plan(senses, seed, tries, seeds, doors, how):
    """What a run is asked to do, the way it's written in the brain it saves."""
    return {"senses": senses, "seed": seed, "tries": tries, "homes": str(seeds), "doors": list(doors), "how": how, "lessons": [list(map(float, x)) for x in LESSONS]}


def full(asked):
    """How many moves a run makes in all. It stops after the round that reaches its tries."""
    round_of = asked["how"]["flock"] * asked["how"]["decisions"]
    return -(-asked["tries"] // round_of) * round_of


def stamp(saved):
    return hashlib.sha256(json.dumps([saved["layers"], saved["settings"]], sort_keys=True).encode()).hexdigest()[:16]


def load(path):
    """A saved brain, or a plain sentence that says what's wrong with it."""
    try:
        saved = json.loads(pathlib.Path(path).read_text())
        layers, senses = dict(saved["layers"]), str(saved["settings"]["senses"])
    except (ValueError, KeyError, TypeError):
        raise SystemExit(f"{path} can't be read as a saved brain") from None
    if senses not in SENSES:
        raise SystemExit(f"{path} says it senses {senses}, and I only know {', '.join(SENSES)}")
    right = {name: p.shape for name, p in Net(SENSES[senses][1]).named_parameters() if not name.startswith(("worth", "guess"))}
    for name in sorted({*right, *layers}):
        try:
            layer = np.array(layers.get(name, []), float)
        except (ValueError, TypeError):
            layer = np.empty(0)
        if layer.shape != right.get(name):
            raise SystemExit(f"{path} is broken: {name} is the wrong size for a brain that senses {senses}")
        if not np.isfinite(layer).all():
            raise SystemExit(f"{path} is broken: something in {name} isn't a real number")
    if saved.get("fingerprint") != stamp(saved):
        raise SystemExit(f"{path} changed after it was saved, or it's from before 24 December and has no fingerprint. Those fly at commit 0e5675d")
    return saved


class Brain:
    """Flies a saved brain for a whole flock with numpy only."""

    def __init__(self, layers):
        self.layers = {name: np.array(p) for name, p in layers.items()}

    def reset(self, n):
        self.said = self.kept = np.zeros((n, SIZE))

    def pick(self, seen):
        p = self.layers
        eye = np.tanh(seen @ p["eye.weight"].T + p["eye.bias"])
        gates = eye @ p["cell.weight_ih"].T + p["cell.bias_ih"] + self.said @ p["cell.weight_hh"].T + p["cell.bias_hh"]
        let_in, keep, new, out = np.split(gates, 4, 1)
        self.kept = self.kept / (1 + np.exp(-keep)) + np.tanh(new) / (1 + np.exp(-let_in))
        self.said = np.tanh(self.kept) / (1 + np.exp(-out))
        return np.argmax(np.hstack([eye, self.said]) @ p["will.weight"].T + p["will.bias"], 1)


def sight(crew, senses):
    told = crew.told()
    return (told if senses == "told" else crew.looks.copy()), told


def put(path, data):
    with open(path.with_suffix(".tmp"), "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def keep(path, saved):
    try:
        put(path, json.dumps(saved).encode())
    except OSError as why:
        raise SystemExit(f"I couldn't save {path}: {why}. What I wrote is still there as {path.with_suffix('.tmp')}, with fingerprint {saved['fingerprint']}") from None


def learn(senses, seed, tries, seeds, doors, how, out):
    held = night.claim(out)
    if not held:
        raise SystemExit(f"{out.stem} is still being practised by another program, so I stopped")
    torch.manual_seed(seed)
    dice, device = np.random.default_rng([seed, 1]), "cuda" if torch.cuda.is_available() else "cpu"
    n, length = how["flock"], how["decisions"]
    place = flock.town(seeds, doors=doors)
    crew, net = flock.Flock(place, n, seed, SENSES[senses][0]), Net(SENSES[senses][1]).to(device)
    teacher = torch.optim.Adam(net.parameters(), how["lr"], eps=1e-5)
    stage, since, passed, which = 0, 0, [], np.zeros(n, int)

    def begin(who):
        which[who] = np.where(dice.random(len(who)) < 0.25, dice.integers(0, stage + 1, len(who)), stage)
        for e in who:
            crew.begin([e], [dice.integers(len(place.size))], *LESSONS[which[e]])

    begin(np.arange(n))
    crew.ticks[:] = dice.integers(0, crew.whole)
    counted = np.zeros(n, bool)
    memory, fresh = [torch.zeros(n, SIZE, device=device) for _ in range(2)], torch.ones(n, device=device)
    got, began, told_when, decisions = np.zeros(n), time.monotonic(), 0.0, 0
    wall, pull = Wall(), lambda: max(1 - decisions / tries / how["copy"], 0) if how["copy"] else 0
    wall.reset(n)
    settings = {**plan(senses, seed, tries, seeds, doors, how), "code": CODE}
    log = []
    if (now := night.version()) != CODE:
        raise SystemExit(f"the code moved from {CODE} to {now} while {out.stem} built its homes, so I didn't start")
    while decisions < tries:
        for group in teacher.param_groups:
            group["lr"] = how["lr"] * max(1 - decisions / tries, 0.1)
        start, rows = [m.clone() for m in memory], []
        for _ in range(length):
            seen, told = (torch.as_tensor(x, device=device).clamp(-5, 5) for x in sight(crew, senses))
            with torch.no_grad():
                memory = [m * (1 - fresh)[:, None] for m in memory]
                will, worth, memory = net(seen, told, memory)
                will = torch.distributions.Categorical(logits=will)
                move = will.sample()
            taught = torch.as_tensor(wall.pick(crew.looks), device=device) if pull() else move
            crew.step(move.cpu().numpy())
            got += crew.news
            over = crew.over.copy()
            rows.append((seen, told, fresh, taught, move, will.log_prob(move), worth, torch.as_tensor(crew.pay, dtype=torch.float32, device=device), torch.as_tensor(over, dtype=torch.float32, device=device)))
            fresh, done = rows[-1][-1], np.flatnonzero(over)
            passed += (got[done[(which[done] == stage) & counted[done]]] > 0).tolist()
            got[done], counted[done] = 0, True
            begin(done)
            wall.forget(done)
        seen, told, begun, taught, moves, said, worth, pay, over = map(torch.stack, zip(*rows))
        with torch.no_grad():
            last = net(*(torch.as_tensor(x, device=device).clamp(-5, 5) for x in sight(crew, senses)), [m * (1 - fresh)[:, None] for m in memory])[1]
            gain, better = torch.zeros(n, device=device), torch.zeros_like(pay)
            for t in reversed(range(length)):
                after = last if t == length - 1 else worth[t + 1]
                gain = pay[t] + how["gamma"] * after * (1 - over[t]) - worth[t] + how["gamma"] * how["smooth"] * (1 - over[t]) * gain
                better[t] = gain
        aim = better + worth
        for _ in range(how["passes"]):
            for part in torch.randperm(n, device=device).chunk(how["parts"]):
                will, value, kept = net.look_back(seen[:, part], told[:, part], [x[part] for x in start], begun[:, part])
                will, b = torch.distributions.Categorical(logits=will), better[:, part]
                ratio = (will.log_prob(moves[:, part]) - said[:, part]).exp()
                b = (b - b.mean()) / (b.std() + 1e-8)
                loss = -torch.min(b * ratio, b * ratio.clamp(1 - how["clip"], 1 + how["clip"])).mean()
                loss = loss + 0.5 * (value - aim[:, part]).square().mean() - how["curious"] * will.entropy().mean()
                if pull():
                    loss = loss - pull() * will.log_prob(taught[:, part]).mean()
                off = (net.guess(kept) - told[:, part]).square().mean()
                loss = loss + how["guess"] * off
                teacher.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(), 0.5)
                teacher.step()
        passed, spent, decisions = passed[-how["window"]:], time.monotonic() - began, decisions + n * length
        if spent - told_when > 60 or not log or decisions >= tries:
            told_when = spent
            log.append([round(spent / 60, 1), decisions, stage, round(float(np.mean(passed or [0])), 3), len(passed), round(will.entropy().mean().item(), 2), round(off.item(), 3)])
            print("min {}, decisions {}, lesson {}, passed {} of {}, entropy {}, guesses off by {}".format(*log[-1]), flush=True)
        good = len(passed) == how["window"] and np.mean(passed) > how["pass_mark"]
        if stage < len(LESSONS) - 1 and (good or decisions - since > tries / 7):
            stage, since, passed, counted[:] = stage + 1, decisions, [], False
        for at, path in ((EARLY * tries, out.parent / "early" / out.name), (tries, out)):
            if decisions - n * length < at <= decisions:
                saved = {"layers": net.layers(), "settings": {**settings, "practised": decisions}}
                saved = {**saved, "fingerprint": stamp(saved), "log": [*log, [round(spent / 60, 1), decisions, stage]]}
                path.parent.mkdir(parents=True, exist_ok=True)
                keep(path, saved)
                print(f"saved {path}, fingerprint {load(path)['fingerprint']}", flush=True)
    print(f"{out.stem} finished at {time.strftime('%d %b %H:%M:%S')}", flush=True)
    held.close()


class Random:
    """A new move every look, or one held for all of a decision's looks."""

    def __init__(self, held=False):
        self.held = held

    def reset(self, n):
        self.n, self.dice = n, np.random.default_rng(1)

    def pick(self, _):
        return self.dice.integers(0, MOVES, (self.n, 1 if self.held else flock.HOLD))


class Forward:
    def reset(self, n):
        self.n = n

    def pick(self, _):
        return np.ones(self.n, int)


class Still:
    def reset(self, n):
        self.n = n

    def pick(self, _):
        return np.zeros(self.n, int)


@flock.njit()
def keep_wall(seen, s, was, knobs, moves):
    for e in range(len(seen)):
        for look in seen[e].reshape(4, 10):
            did = np.flatnonzero(look[4:9])
            if len(did) == 0 and look[0] == 0:
                continue
            front = MAX_M * float(look[0])
            cross_house.feel(was[e], front, was[e], did[0] if len(did) else -1, np.nan, s[e])
            moves[e], was[e] = cross_house.wall_brain(front, np.nan, False, s[e], knobs), front


class Wall:
    """The hand made wall pilot from sim_to_real/cross_house.py, as it was when the brains here learned and scored, with its own knobs and her nose alone.
    It thinks at every look but only gets its way once a decision."""

    def __init__(self):
        self.knobs, self.new = cross_house.tuned("wall as it was", "today"), np.append(np.zeros(cross_house.ME), cross_house.BEFORE)
        self.new[cross_house.STOP] = STOP

    def reset(self, n):
        self.s, self.was = np.tile(self.new, (n, 1)), np.full(n, MAX_M)

    def forget(self, who):
        self.s[who], self.was[who] = self.new, MAX_M

    def pick(self, seen):
        moves = np.zeros(len(seen), np.int64)
        keep_wall(np.ascontiguousarray(seen[:, :flock.LOOKS]), self.s, self.was, self.knobs, moves)
        return moves


PLAYERS = {"random": Random, "random held": lambda: Random(True), "forward": Forward, "wall": Wall, "still": Still}


class Trips(NamedTuple):
    """One line a home: new rooms, hard hits, where she ended, a fingerprint of where and how she began, the wind then, the light in that home, the share of her moves that the wall pilot would make too, and how often she picked each move until her trip was over."""
    rooms: np.ndarray
    hits: np.ndarray
    ended: np.ndarray
    met: np.ndarray
    wind: str
    light: str
    alike: float
    picks: np.ndarray


def wind(crew):
    """One letter for each trip: d if the air blows her the way to the next room, u if it blows the other way, s if it blows sideways."""
    told = crew.told()
    push = np.cos(crew.draft[:, 1] - crew.now[:, 4] - np.arctan2(told[:, 20], told[:, 19]))
    return "".join("d" if p > 0.5 else "u" if p < -0.5 else "s" for p in push)


def lights(levels):
    """One letter for each trip: d for dim, o for like an office, s for sunny."""
    return "".join("dos"[k] for k in np.digitize(levels, BRIGHTER))


def trips(place, who, senses, power, lesson, seed=0, middle=True, air=0.0, forget=None):
    """One trip in every home of the town. Every player gets the same starts, body, air, light, paint and chip. forget wipes her memory every so many moves."""
    n = len(place.size)
    crew = flock.Flock(place, n, seed, SENSES[senses][0], power, middle, air)
    crew.light_dice = np.random.default_rng([seed, 3])
    crew.begin(range(n), range(n), *lesson)
    met = np.array([hashlib.sha256(b"".join(part[e].tobytes() for part in (crew.now, crew.drawn, crew.knobs, crew.draft, crew.shine))).hexdigest()[:8] for e in range(n)])
    blows = wind(crew)
    rooms, hits, flying = np.zeros(n, int), np.zeros(n, int), np.ones(n, bool)
    pilot, same, tries, moved, picks = Wall(), 0, 0, 0, np.zeros((n, MOVES), int)
    who.reset(n)
    pilot.reset(n)
    while flying.any():
        if forget and moved and moved % forget == 0:
            who.reset(n)
        moves, moved = who.pick(sight(crew, senses)[0].clip(-5, 5)), moved + 1
        first = np.reshape(moves, (n, -1))[:, 0]
        same, tries = same + ((first == pilot.pick(crew.looks)) & flying).sum(), tries + flying.sum()
        picks[np.arange(n), first] += flying
        crew.step(moves)
        rooms += crew.news * flying
        hits += crew.hits * flying
        flying &= ~crew.over
    return Trips(rooms, hits, crew.now[:, :2].copy(), met, blows, lights(crew.drawn[:, flock.BODY_ROW + flock.fast.sensor.Chip._fields.index("light")]), same / tries, picks)


def knows(place, who, senses, power, lesson):
    """What her memory says about each of the THINGS, one at a time: 1 is all of it, 0 is no better than always guessing the average.
    Straight line guesses, fitted to her memory in half of the homes and tested in the other half."""
    n = len(place.size)
    crew, rows = flock.Flock(place, n, 0, SENSES[senses][0], power, True), []
    crew.begin(range(n), range(n), *lesson)
    who.reset(n)
    flying = np.ones(n, bool)
    while flying.any():
        seen, told = sight(crew, senses)
        moves = who.pick(seen.clip(-5, 5))
        rows.append((np.hstack([who.said, np.ones((n, 1))]), told.clip(-5, 5).astype(float), np.where(flying, np.arange(n), -1)))
        crew.step(moves)
        flying &= ~crew.over
    memory, told, home = map(np.concatenate, zip(*rows))
    fit, test = (home >= 0) & (home < n // 2), home >= n // 2
    off = told[test] - memory[test] @ np.linalg.lstsq(memory[fit], told[fit], rcond=None)[0]
    left = np.square(told[test] - told[fit].mean(0)).mean(0)
    return np.where(left > 1e-9, 1 - np.square(off).mean(0) / np.maximum(left, 1e-9), np.nan)


def spread(values):
    """The average and its 95% range. The homes built from one seed share rooms, so each seed counts once."""
    seeds = np.asarray(values, float).reshape(-1, len(flock.LEVELS)).mean(1)
    return seeds.mean(), 1.96 * seeds.std(ddof=1) / np.sqrt(len(seeds))


def score(out, names, powers, doors, seeds, airs, kinds, middle, forget):
    """Every player flies every kind of trip on every power, air and door width. One line for each, with every home's rooms as one digit."""
    rows, brains = [], {name: load(name) for name in names if name.endswith(".json")}
    for door in doors:
        place = flock.town(seeds, doors=(door,))
        for power, air, kind in itertools.product(powers, airs, kinds):
            met = None
            for name in names:
                saved = brains.get(name)
                senses = saved["settings"]["senses"] if saved else "nose"
                done = trips(place, Brain(saved["layers"]) if saved else PLAYERS[name](), senses, power, TRIPS[kind], middle=middle, air=air, forget=forget)
                met = done.met if met is None else met
                if (met != done.met).any() and senses != "both":
                    raise RuntimeError(f"{name} didn't get the same trips as {names[0]}")
                rows.append({"door": door, "power": f"{power:g}" + ", drawn body" * (not middle), "air": air, "kind": kind, "player": pathlib.Path(name).stem, "homes": f"{seeds[0]}-{seeds[-1]}",
                             "hits": int(done.hits.sum()), "alike": round(float(done.alike), 3), "wind": done.wind, "light": done.light, "rooms": "".join(map(str, done.rooms))})
                print(door, power, air, kind, rows[-1]["player"], "{:.2f} +-{:.2f}".format(*spread(done.rooms)), "got out {:.0%} +-{:.0%}".format(*spread(done.rooms > 0)), f"hits {done.hits.sum()}, like the pilot {done.alike:.0%}", flush=True)
    text = io.StringIO()
    table = csv.DictWriter(text, rows[0], lineterminator="\n")
    table.writeheader()
    table.writerows(rows)
    put(out, text.getvalue().encode())


def flights(files):
    """{(door, speed or power, air, kind of trip): {player: its rows}}, with the runs of one kind of brain side by side."""
    cells = {}
    for row in itertools.chain.from_iterable(csv.DictReader(io.StringIO(f.read_text(encoding="utf-8"))) for f in files):
        name, _, run = row["player"].rpartition("_")
        cells.setdefault(tuple(row.values())[:4], {}).setdefault(name if run.isdigit() else row["player"], []).append(row)
    return cells


def rooms(rows):
    return np.array([list(map(int, row["rooms"])) for row in rows])


def table(files):
    """Downwind and upwind say how the air blew at the start. The last three are new rooms a trip in each kind of light, only to look at. A kind of brain gets a line for all its runs together, then one for each."""
    cells = flights(files)
    rivals = [name for name in PLAYERS if name != "still" and any(name in got for got in cells.values())]
    head = ["door m", "speed m/s or power", "air m/s", "trip", "player", "trips", "got to a new room", "started downwind", "started upwind", "new rooms a trip", *(f"over {name}" for name in rivals), "hard hits", "moves like the wall pilot", *(f"in {name} light" for name in LIGHTS.values())]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for cell, got in cells.items():
        for name, rows in got.items():
            for label, some in [(f"all {len(rows)} {name}", rows)] * (len(rows) > 1) + [(row["player"], [row]) for row in rows]:
                runs, blows = rooms(some), np.array(list(some[0]["wind"]))
                over = ["{:+.2f} +-{:.2f}".format(*spread(runs.mean(0) - rooms(got[r])[0])) if r in got and r != name else "" for r in rivals]
                alike = f"{np.mean([float(row['alike']) for row in some]):.0%}" if "alike" in some[0] else ""
                lit = np.array(list(some[0].get("light", "")))
                shone = [f"{runs[:, lit == kind].mean():.2f}" if kind in lit else "" for kind in LIGHTS]
                lines.append("| " + " | ".join([*cell, label, str(runs.size), "{:.0%} +-{:.0%}".format(*spread((runs > 0).mean(0))), *("{:.0%}".format((runs[:, blows == way] > 0).mean()) for way in "du"),
                                                "{:.2f} +-{:.2f}".format(*spread(runs.mean(0))), *over, str(sum(int(row["hits"]) for row in some)), alike, *shone]) + " |")
    return "\n".join(lines)


def versus(files):
    """Every kind with guessing against the same kind without, and who wins by RULE.md: hard hits first, then new rooms. Home by home asks if these brains are better, run by run if this way to practise is."""
    lines = ["| door m | power | air m/s | trip | runs with and without | new rooms over not guessing, home by home | the same, run by run | hard hits in 1,200 trips with | without | winner |", "|" + "---|" * 10]
    for cell, got in flights(files).items():
        for kind in [name for name in got if f"{name}_guess" in got]:
            a, b = rooms(got[f"{kind}_guess"]), rooms(got[kind])
            each, free = (a.mean(1), b.mean(1)), len(a) + len(b) - 2
            gap, sure = spread(a.mean(0) - b.mean(0))
            luck = T95[free - 1] * np.sqrt(sum(np.square(x - x.mean()).sum() for x in each) / free * (1 / len(a) + 1 / len(b))) if free else np.inf
            hits = [1200 * sum(int(row["hits"]) for row in got[name]) / runs.size for name, runs in ((f"{kind}_guess", a), (kind, b))]
            rough = [h > MOST_HITS for h in hits]
            if all(rough):
                winner = "nobody, both hit too much"
            elif any(rough):
                winner = ("without" if rough[0] else "with") + " guessing, the other hits too much"
            else:
                winner = "not proven" if abs(gap) <= max(sure, luck) else "with guessing" if gap > 0 else "without guessing"
            lines.append("| " + " | ".join([*cell, f"{len(a)} and {len(b)}", f"{gap:+.2f} +-{sure:.2f}", f"{gap:+.2f} +-{luck:.2f}" if free else "only 1 run each", *(f"{h:.0f}" for h in hits), winner]) + " |")
    return "\n".join(lines) if len(lines) > 2 else ""


def half(files):
    """For each air speed, the slowest she can be and still reach a new room in half of the trips, read off a straight line between the speeds flown."""
    def slowest(got):
        speeds = sorted(got)
        up = next((k for k, v in enumerate(speeds) if got[v] >= 0.5), None)
        if up is None:
            return f"over {speeds[-1] * 100:g}"
        if up == 0:
            return f"under {speeds[0] * 100:g}"
        a, b = speeds[up - 1], speeds[up]
        return f"{100 * (a + (b - a) * (0.5 - got[a]) / (got[b] - got[a])):.1f}"

    lines = ["| player | air cm/s | speed for half of the trips, cm/s | each run alone | share of trips at each speed |", "|---|---|---|---|---|"]
    share = {}
    for (_, speed, air, _), got in flights(files).items():
        for name, rows in got.items():
            if name not in PLAYERS:
                share.setdefault((name, float(air)), {})[float(speed)] = (rooms(rows) > 0).mean(1)
    for (name, air), got in sorted(share.items()):
        alone = ", ".join(slowest({v: runs[r] for v, runs in got.items()}) for r in range(len(next(iter(got.values())))))
        lines.append(f"| {name} | {air * 100:g} | {slowest({v: runs.mean() for v, runs in got.items()})} | {alone} | " + ", ".join(f"{v * 100:g}: {runs.mean():.0%}" for v, runs in sorted(got.items())) + " |")
    return "\n".join(lines)


def idle():
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)


def homes_in(words):
    first, _, last = words.partition("-")
    return range(int(first), int(last) + 1)


def order(said):
    return said.senses, said.seed, int(said.tries * 1e6), homes_in(said.homes), said.doors, {**HOW, "copy": said.copy, "guess": said.guess}


def read(argv=None):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    do = ask.add_subparsers(dest="do", required=True)
    study, exam = do.add_parser("learn"), do.add_parser("score")
    quiz = do.add_parser("knows")
    quiz.add_argument("players", nargs="+")
    quiz.add_argument("--homes", default="47400-47499")
    count = do.add_parser("picks")
    count.add_argument("players", nargs="+")
    count.add_argument("--homes", default="47200-47399")
    for name in ("table", "half"):
        do.add_parser(name).add_argument("files", type=pathlib.Path, nargs="+")
    study.add_argument("senses", choices=SENSES)
    study.add_argument("seed", type=int)
    study.add_argument("--tries", type=float, default=30, help="how many million moves it practises")
    study.add_argument("--homes", default="46500-46799")
    study.add_argument("--doors", type=float, nargs="+", default=list(flock.DOORS))
    study.add_argument("--copy", type=float, default=0.0, help="copy the wall pilot at first, and let go of it bit by bit over this share of the tries")
    study.add_argument("--guess", type=float, default=0.0, help="how much her memory also has to guess everything the told brain knows. The guesses never fly")
    study.add_argument("--out", type=pathlib.Path)
    exam.add_argument("out", type=pathlib.Path)
    exam.add_argument("players", nargs="+")
    exam.add_argument("--powers", type=float, nargs="+", default=[0.6, 1.0], help="how hard she flaps: 0.6 like her chip, 1 is all of it")
    exam.add_argument("--doors", type=float, nargs="+", default=[0.90])
    exam.add_argument("--homes", default="48000-48199")
    exam.add_argument("--air", type=float, nargs="+", default=[0.0], help="m/s")
    exam.add_argument("--drawn", action="store_true", help="a drawn body for every trip, not the middle one")
    exam.add_argument("--forget", type=int, help="wipe her memory every so many moves. 64 moves is 77 s, one piece of practice")
    exam.add_argument("--trips", nargs="+", choices=TRIPS, default=list(TRIPS))
    return ask.parse_args(argv)


def main(argv=None):
    said = read(argv)
    if said.do in ("table", "half"):
        print({"table": table, "half": half}[said.do](said.files))
        if said.do == "table" and (against := versus(said.files)):
            print("\n" + against)
        return
    idle()
    seeds = homes_in(said.homes)
    if said.do == "knows":
        place, saved = flock.town(seeds, doors=(0.9,)), [load(name) for name in said.players]
        share = [knows(place, Brain(one["layers"]), one["settings"]["senses"], 1.0, TRIPS["whole house"]) for one in saved]
        print("| what | " + " | ".join(pathlib.Path(name).stem for name in said.players) + " |\n|" + "---|" * (len(share) + 1))
        for thing, *row in zip(THINGS, *share):
            if np.isfinite(row).all():
                print(f"| {thing} | " + " | ".join(f"{x:.2f}" for x in row) + " |")
    elif said.do == "picks":
        place = flock.town(seeds)
        print("| brain | power | " + " | ".join(MOVE_NAMES) + " |\n|" + "---|" * (2 + MOVES))
        for name in said.players:
            saved = load(name)
            for power in (0.6, 1.0):
                picks = trips(place, Brain(saved["layers"]), saved["settings"]["senses"], power, TRIPS["whole house"]).picks.sum(0)
                print(f"| {pathlib.Path(name).stem} | {power:g} | " + " | ".join(f"{100 * share:.1f}%" for share in picks / picks.sum()) + " |", flush=True)
    elif said.do == "score":
        score(said.out, said.players, said.powers, said.doors, seeds, said.air, said.trips, not said.drawn, said.forget)
    else:
        out = said.out or HERE / "saved" / "paddles" / f"{said.senses}{'_copy' * (said.copy > 0)}{'_guess' * (said.guess > 0)}_{said.seed}.json"
        if out.exists() or out.with_suffix(".tmp").exists():
            raise SystemExit(f"{out.stem} is already saved in {out.parent}. Pick a new name with --out, or another seed, so no brain is lost")
        learn(*order(said), out)


if __name__ == "__main__":
    main()
