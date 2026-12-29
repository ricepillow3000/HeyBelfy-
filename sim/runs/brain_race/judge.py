"""One fair scoreboard: every player flies the same homes, in the same air, with the same broken parts. Trains nothing.

Run: python judge.py                                                        (homes 13000 to 14199, all players, all rounds)
     python judge.py --homes 13000-13099 --players pilot path/to/roomba.py:Roomba my_brain.json
     python judge.py --eyes 28 45 60 --rounds "as she is" --players pilot   (her second sensor at three angles)

A player is a name below, a brain's .json, its saved .zip, or file.py:Class. It needs reset(), observe(look), whose answer goes to pick(looks), which gives a move 0 to 4.
--eyes front is her nose sensor only. A number adds the second sensor, that many degrees to her left.
Hard hits and flapping are counted like score.py does. A soft touch is a new one, after 1 s of touching nothing, that isn't a hard hit.
Every +- is the 95% range of the average over homes. 0 hits in n trips still allows up to 3/n a trip.
New rooms are counted with her whole body in them. The room she starts in doesn't count, and neither does going back.
Name something twice, even spelled two ways, or two brains that would print the same name, and there's no table.
Change a brain or our code while it flies and there's no table, even if you put it back.
A brain's files are checked when a home loads it, after every reset and at the end. Our code and body.json are checked in every home and at the end, and there saving a file again counts as a change, even with nothing new in it.
These still get past, so don't touch any of it while a race flies:
  a brain's file that's swapped and back again within one load or one reset, or that's read in the middle of a trip and back before the next reset
  a file a player first opens in the middle of a trip, outside the sealed and race homes
  a file that's opened by C code, torch.jit or another program, in any home
  our code, if it's moved away and moved back while a worker starts, or with --jobs 1 if it's saved in the seconds before the first line prints
A player that remembers things between homes in a helper file scores differently with --jobs 1 and 2, because each job has its own copy.
"over X" is how many more rooms or m2 a player got than X, the first player you name, home by home. All of its range above 0 means it really got more.
Homes 50000 to 59999 judge the race, so t1 must be named first there. In the sealed homes it's brain, the repo's old one.
Homes 2000 to 2199 are sealed. Ask for them and it prints one line naming every player's fingerprint and every setting of that run.
They open only once that line is in PREREG.md and pushed. Change a brain, a setting, the simulator or her body and it's another line.
In them and in the race homes a player that opens a file its fingerprint doesn't hold gets no table, so load everything in __init__ or reset().
A player that fails, or a trip that's missing or there twice, stops the run with no table. One that calls os._exit while loading, or with --jobs 1, ends it without a word.
Every run compiles the simulator again in a new, empty folder, because numba's saved code can hold old numbers. That takes about 6 s.
Every trip flies like_chip and the true nose, both at the top of real_body.py. Each home has its own chip, light and paint, the same for every player and every round,
but "all mixed" is always sunny. A table whose first line doesn't name the truer nose flew the old one, so don't compare it with new ones."""
import argparse
import concurrent.futures
import functools
import hashlib
import importlib.util
import itertools
import json
import math
import multiprocessing
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import zlib
from typing import NamedTuple

HERE = pathlib.Path(__file__).resolve().parent
REAL_BODY = HERE.parent / "real_body"
sys.path[:0] = [str(REAL_BODY), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]
if multiprocessing.current_process().name == "MainProcess":
    FRESH = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    os.environ["NUMBA_CACHE_DIR"] = FRESH.name
COMPILED = os.environ["NUMBA_CACHE_DIR"]

import belfy_env as E
import numpy as np
from brain import Brain
from fast import GAPS, KNOBS, MIDDLE_AIR, TOP_AIR, FastEnv
from simple_pilot import Pilot
from real_body import SLOTS, TICK, TRIP_S, check_brain, chip, pool, sensor, shaken

BRAIN = REAL_BODY / "real_body_brain.json"
PREREG = REAL_BODY / "PREREG.md"
QUIET = 4
SUNNY = 13.6, sensor.RANGES["light"][1]
RACE, T1 = range(50_000, 60_000), "41749211869ed5b6"
READ = []
sys.addaudithook(lambda event, args: READ.append((str(args[0]), os.path.isfile(args[0]))) if event == "open" and not isinstance(args[0], int) and not str(args[0]).startswith(COMPILED) else None)


class Round(NamedTuple):
    what: str
    trouble: dict = {}
    knobs: dict = {}
    air: float = MIDDLE_AIR
    weak: float = 0.0
    uneven: float = 0.0
    wrong_body: bool = False
    gaps: tuple = ()
    sunny: bool = False


ROUNDS = {
    "still air": Round("the middle body in air that doesn't move, so every new room is her own work", air=0.0),
    "as she is": Round(f"the middle body in {MIDDLE_AIR:.2f} m/s air, like score.py's judged"),
    "frozen 5 s a minute": Round("her front sensor goes quiet for 5 s, once a minute, so her flaps stop", {"freeze_every_s": 60.0, "freeze_for_s": 5.0}),
    "frozen for good": Round("it goes quiet 10 to 59 s into the trip and never comes back", {"freeze_every_s": math.inf}),
    "1 wrong in 100": Round("1 reading in 100 says 0, her firmware's broken reading", {"broken": 0.01}),
    "weak echoes": Round("1 wall or box in 5 is black cloth and sends no light back", weak=0.2),
    "room air": Round(f"{TOP_AIR:.2f} m/s air", air=TOP_AIR),
    "uneven flaps": Round("one side pushes 20% less", uneven=0.2),
    "wrong body": Round(f"push, drag, turning, how push grows with flap speed (a guess), how much her flaps fold and Wi-Fi delay (a guess) drawn from their guess ranges, in 0 to {TOP_AIR:.2f} m/s air", wrong_body=True, gaps=("air",)),
    "reflex off": Round("her firmware never backs her away or slows her down", knobs={"stop_mm": -math.inf, "slow_mm": -math.inf}),
    "all mixed": Round(f"push from body.json's guess range, how it grows with flap speed (a guess), how much her flaps fold, Wi-Fi delay (a guess), a sunny room (light {SUNNY[0]} to {SUNNY[1]:.0f}, an office is 5), 1 reading in 100 says 0, one side 0 to 20% weaker and 0 to {TOP_AIR:.2f} m/s air", gaps=GAPS, sunny=True),
}


class Random:
    """Its dice start from the home's paint, so it flies its own way even in a home where she hears nothing."""
    start = 0

    def reset(self):
        self.seen = Random.start

    def observe(self, look):
        self.seen = zlib.crc32(look.tobytes(), self.seen)
        return look

    def pick(self, _):
        return self.seen % 5


class Always:
    def __init__(self, move):
        self.move = move

    def reset(self):
        pass

    def observe(self, look):
        return look

    def pick(self, _):
        return self.move


PLAYERS = {"brain": lambda: Brain(BRAIN), "random": Random, "forward": lambda: Always(E.FORWARD), "still": lambda: Always(E.IDLE), "pilot": Pilot}


class Trip(NamedTuple):
    eyes: str
    level: int
    trouble: str
    player: str
    rooms: int
    floor: float
    hard: int
    soft: int
    flapping: float
    met: str
    home: int = -1


@functools.cache
def unzip(name):
    """The brain in a saved .zip, loaded once because that takes seconds. fly() resets it before every trip."""
    from real_body import export_brain
    from stable_baselines3 import PPO
    model, looks = PPO.load(name, device="cpu"), np.random.default_rng(0).uniform(-1, 1, (200, 40)).astype(np.float32)
    with tempfile.TemporaryDirectory() as folder:
        export_brain(model, f"{folder}/brain.json")
        brain = Brain(f"{folder}/brain.json")
        READ[:] = [(file, there) for file, there in READ if not pathlib.Path(file).is_relative_to(folder)]
    if [brain.pick(look) for look in looks] != model.predict(looks, deterministic=True)[0].tolist():
        raise SystemExit(f"{name} picks other moves once export_brain has written it out, so it can't be judged from the .zip")
    return brain


def player(name):
    if name in PLAYERS:
        return PLAYERS[name]()
    if name.endswith(".json"):
        check_brain(name)
        return Brain(name)
    if name.endswith(".zip"):
        return unzip(name)
    path, _, kind = name.rpartition(":")
    if not path.endswith(".py"):
        raise SystemExit(f"{name}? Say {', '.join(PLAYERS)}, a brain's .json or .zip, or file.py:Class")
    sys.path.append(str(pathlib.Path(path).resolve().parent))
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, kind)()


def unchanged(name, now, mark):
    if now != mark:
        raise RuntimeError(f"{name} changed while it was flying, so there's no table")


def loaded(name, files, mark):
    """The player, if its files still have the fingerprint they had at the start. Every reset checks them again."""
    who = player(name)

    def reset():
        who.reset()
        unchanged(name, sha(files), mark)

    unchanged(name, sha(files), mark)
    return types.SimpleNamespace(reset=reset, observe=lambda look: who.observe(look), pick=lambda looks: who.pick(looks))


def bodies(eyes, folder):
    """A copy of body.json for each set of eyes."""
    raw, made = json.loads((REAL_BODY / "body.json").read_text(encoding="utf-8")), {}
    for name in eyes:
        raw["left_present"]["value"] = name != "front"
        if name != "front":
            raw["sensor2_left_deg"]["value"] = float(name)
        made[name] = str(pathlib.Path(folder) / f"body_{name}.json")
        pathlib.Path(made[name]).write_text(json.dumps(raw), encoding="utf-8")
    return made


def home(seed, level):
    return pool([seed], [level])[0]


def freeze_at(seed):
    return 10.0 + seed % 50


def start(house, trouble, body_path, sealed=False):
    """Her at the start of a trip. Everything here comes from the home's own seed, so no player can change it."""
    seed, broken = house["seed"], ROUNDS[trouble]
    sun = {"light": float(np.exp(np.random.default_rng([seed, 2]).uniform(*np.log(SUNNY))))} if broken.sunny else {}
    env = FastEnv(homes=[house], held_out=sealed, body_path=body_path, air=broken.air, gaps=broken.gaps, like_chip=True, true_nose=True, nose_fixed=sun)
    env.reset(seed=seed)
    Random.start = zlib.crc32(env.shine.tobytes())
    for key, value in broken.knobs.items():
        env.knobs[KNOBS.index(key)] = value
    dice = np.random.default_rng([seed, 1])
    env.weak = dice.random(len(env.weak)) < broken.weak
    side = ("left_push", "right_push")[dice.integers(2)]
    env.trouble = env.trouble._replace(**broken.trouble, **({side: 1 - broken.uneven} if broken.uneven else {}))
    if "freeze_every_s" in broken.trouble:
        env.trouble = env.trouble._replace(freeze_at_s=freeze_at(seed))
    if broken.wrong_body:
        env.physics = shaken(dice, env.ranges)
        env.chip = chip(env.body, dice, env.physics.thrust)
    return env


def fingerprint(env):
    parts = (env.room, env.boxes, env.now, env.air_now, env.physics, env.chip, env.knobs, env.trouble, env.weak, env.eye, env.shine)
    return hashlib.sha256(b"".join(np.asarray(p, float).tobytes() for p in parts)).hexdigest()[:16]


def soft_touches(looks):
    """looks is (hard hits, contacts) for every look of a trip."""
    soft, last = 0, -QUIET - 1
    for t, (hard, contacts) in enumerate(looks):
        if contacts:
            soft += t - last > QUIET and not hard
            last = t
    return soft


def new_rooms(trace, rooms, r):
    """trace is her middle at every look. Two parts of a hallway that touch are one room."""
    rooms, spots = np.array(rooms, float), np.asarray(trace)[:, None]
    part = [next(a for a in range(len(rooms)) if (rooms[a, :2] <= rooms[b, 2:]).all() and (rooms[b, :2] <= rooms[a, 2:]).all()) for b in range(len(rooms))]
    inside = ((rooms[:, :2] + r - 1e-6 <= spots) & (spots <= rooms[:, 2:] - r + 1e-6)).all(2).any(0)
    return max(len({part[k] for k in np.flatnonzero(inside)}) - 1, 0)


def fly(who, house, trouble, body_path, seconds=TRIP_S, sealed=False, label=("", 0, "", "")):
    env = start(house, trouble, body_path, sealed)
    met, obs, looks, flaps, trace = fingerprint(env), env.obs.copy(), [], 0, [env.pos]
    who.reset()
    for _ in range(round(seconds / TICK)):
        move = int(who.pick(who.observe(obs[-len(SLOTS):])))
        if move not in range(5):
            raise ValueError(f"it picked move {move}, and she only has 0 to 4")
        obs, _, _, _, info = env.step(move)
        looks.append((info["hard"], info["contacts"]))
        flaps += move != E.IDLE
        trace.append(env.pos)
    return Trip(*label, new_rooms(trace, house["rooms"], env.radius), env.floor_seen(), sum(hard for hard, _ in looks), soft_touches(looks), flaps / len(looks), met)


def installed(path):
    return any(map(path.is_relative_to, (sys.prefix, sys.base_prefix)))


def held(file, locked):
    """A .pyc that Python saved in __pycache__ counts as the .py it was made from."""
    path = pathlib.Path(file).resolve()
    if path.parent.name == "__pycache__" and path.suffix == ".pyc":
        path = path.parent.parent / f"{path.name.partition('.')[0]}.py"
    return path in locked or installed(path)


def one_home(job):
    """Every player through every round in one home. sealed is every file the fingerprints hold, or nothing in an open home."""
    seed, level, files, prints, rounds, paths, seconds, sealed, ours, built = job
    house, trips, locked = home(seed, level), [], {pathlib.Path(file).resolve() for file in (*sealed, *paths.values())}
    READ.clear()

    def let(name, do, *args):
        try:
            done = do(*args)
        except (Exception, SystemExit) as no:
            raise RuntimeError(f"{name} failed in home {seed} level {level}: {no!r}") from no
        late = [file for file, there in READ if sealed and there and not held(file, locked)]
        READ.clear()
        if late:
            raise RuntimeError(f"{name} read {late[0]} in home {seed} level {level}, which its fingerprint doesn't hold, so there's no table")
        return done

    team = {name: let(name, loaded, name, files[name], prints[name]) for name in files}
    unchanged("the simulator", saved(ours), built)
    for (eyes, path), trouble in itertools.product(paths.items(), rounds):
        trips += [let(name, fly, who, house, trouble, path, seconds, bool(sealed), (eyes, level, trouble, name))._replace(home=seed) for name, who in team.items()]
        if len({t.met for t in trips[-len(team):]}) != 1:
            raise RuntimeError(f"unfair: home {seed} level {level}, {trouble}, was not the same for every player")
    return trips


def margin(values):
    return 1.96 * values.std(ddof=1) / math.sqrt(len(values)) if len(values) > 1 else math.nan


def short(name):
    return pathlib.Path(name.rpartition(":")[2]).stem


def table(trips):
    blocks = {}
    for t in trips:
        blocks.setdefault((t.eyes, t.level), {}).setdefault((t.trouble, t.player), []).append((t.rooms, t.floor, t.hard, t.soft, t.flapping))
    lines = []
    for (eyes, level), rows in blocks.items():
        sight = "front sensor only" if eyes == "front" else f"second sensor {eyes} degrees left"
        first = next(iter(rows))[1]
        lines += ["", f"{sight}, level {level} ({'empty room' if level == 0 else 'furnished home'}), {len(next(iter(rows.values())))} homes",
                  f"{'round':<20} {'player':<12} {'new rooms':<14} {f'over {short(first)}':<15} {'floor m2':<14} {f'over {short(first)}':<15} {'hard hits a trip (all)':<24} {'soft in 100 trips':<18} flapping"]
        for (trouble, name), got in rows.items():
            rooms, floor, hard, soft, flap = np.array(got, float).T
            found, more = (np.array(got, float) - np.array(rows[trouble, first]))[:, :2].T
            hits = f"{hard.mean():.3f} +-{margin(hard):.3f} ({hard.sum():.0f})"
            lines.append(f"{trouble:<20} {short(name):<12} {rooms.mean():5.2f} +-{margin(rooms):<6.2f} {found.mean():+5.2f} +-{margin(found):<7.2f} {floor.mean():5.2f} +-{margin(floor):<6.2f} {more.mean():+5.2f} +-{margin(more):<7.2f} {hits:<24} {100 * soft.mean():6.0f} +-{100 * margin(soft):<9.0f} {flap.mean():.0%} +-{margin(flap):.0%}")
    return "\n".join(lines)


def sha(files):
    ours = {p for p in map(pathlib.Path, files) if p.is_file() and not installed(p)}
    return hashlib.sha256(b"".join(sorted(p.read_bytes().replace(b"\r\n", b"\n") for p in ours))).hexdigest()[:16]


def simulator():
    """All our code that's loaded, and body.json."""
    files = (str(REAL_BODY / "body.json"), *(getattr(m, "__file__", None) for m in list(sys.modules.values())))
    return [file for file in files if file and not installed(pathlib.Path(file))]


def saved(files):
    """What these files hold and when each was saved, so one that changed and was put back shows too."""
    return sha(files), [os.stat(file).st_mtime_ns for file in files if os.path.isfile(file)]


def opened(players):
    """Every player's own file and every file it opens to load and reset."""
    files = {}
    for name in players:
        READ.clear()
        try:
            player(name).reset()
        except SystemExit as no:
            raise SystemExit(no.code if isinstance(no.code, str) else f"{name} quit while it was loading, so there's no table") from no
        files[name] = [name, name.rpartition(":")[0], *(f for f, _ in READ if not f.endswith(".py") and "__pycache__" not in f)]
    return files


def refuse_sealed(homes, said, files, prints, ours):
    """Every file the fingerprints hold when sealed or race homes may be opened, nothing for other homes. Stops the run otherwise.
    A player's fingerprint is every file opened() lists. The simulator's is every file simulator() lists."""
    holds = [*ours, *(file for file in itertools.chain(*files.values()) if file and not installed(pathlib.Path(file)))]
    if not any(seed in homes for seed in (*E.VALIDATION_SEEDS, *E.EXAM_SEEDS)):
        return holds if any(seed in RACE for seed in homes) else ()
    if said.players[0] != "brain":
        raise SystemExit("this opens sealed homes, so name brain first: the repo's old brain, which the winner has to beat")
    team = [f"{pathlib.Path(name).name}={mark}" for name, mark in prints.items()]
    line = (f"judge.py --homes {homes.start}-{homes.stop - 1} --levels {said.levels} --eyes {said.eyes} --rounds {said.rounds} --seconds {said.seconds} "
            f"--players {' '.join(team)} simulator={sha(ours)}")
    if line not in PREREG.read_text(encoding="utf-8") or not subprocess.run(["git", "log", "--remotes", "--oneline", f"-S{line}", "--", str(PREREG)], cwd=PREREG.parent, capture_output=True, text=True, check=True).stdout:
        raise SystemExit(f"homes {homes.start} to {homes.stop - 1} hold sealed ones. Put this line in PREREG.md and push it first:\n{line}")
    return holds


def main(argv):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--homes", default="13000-14199")
    ask.add_argument("--levels", nargs="+", type=int, default=[0, 9])
    ask.add_argument("--eyes", nargs="+", default=["front", "28"])
    ask.add_argument("--players", nargs="+", default=list(PLAYERS))
    ask.add_argument("--rounds", nargs="+", choices=ROUNDS, default=list(ROUNDS))
    ask.add_argument("--seconds", type=float, default=TRIP_S)
    ask.add_argument("--jobs", type=int, default=2)
    said = ask.parse_args(argv)
    first, _, last = said.homes.partition("-")
    homes = range(int(first), int(last or first) + 1)
    if any(seed in RACE for seed in homes) and sha(said.players[:1]) != T1:
        raise SystemExit(f"homes {RACE.start} to {RACE.stop - 1} judge the race, so name t1 first: hb399b_t1.zip, fingerprint {T1}")
    files = opened(said.players)
    for name in said.players if any(seed in RACE for seed in homes) else ():
        if why := getattr(player(name), "barred", ""):
            raise SystemExit(f"{name} can't enter the race: {why}")
    same = [(next((p.resolve() for p in map(pathlib.Path, files[name]) if p.is_file()), name), name.partition(".py:")[2]) for name in said.players]
    for asked in (said.levels, [eye if eye == "front" else float(eye) for eye in said.eyes], same, said.rounds, list(map(short, said.players))):
        if len(set(asked)) < len(asked):
            raise SystemExit(f"{[str(name) for name in asked]} names one twice, which would count its homes twice or print two players as one")
    prints, ours = {name: sha(files[name]) for name in files}, simulator()
    unzip.cache_clear()
    built = saved(ours)
    sealed = refuse_sealed(homes, said, files, prints, ours)
    print(f"homes {homes.start} to {homes.stop - 1}, {said.seconds:.0f} s trips with the truer nose, second sensor and levels as each block says")
    for name in said.rounds:
        print(f"  {name}: {ROUNDS[name].what}")
    with tempfile.TemporaryDirectory() as folder:
        paths = bodies(said.eyes, folder)
        jobs = [(seed, level, files, prints, said.rounds, paths, said.seconds, sealed, ours, built) for level in said.levels for seed in homes]
        if said.jobs == 1:
            done = [one_home(job) for job in jobs]
        else:
            with concurrent.futures.ProcessPoolExecutor(said.jobs) as crew:
                done = list(crew.map(one_home, jobs))
    for name in files:
        unchanged(name, sha(files[name]), prints[name])
    unchanged("the simulator", saved(ours), built)
    trips, asked = list(itertools.chain(*done)), list(itertools.product(said.levels, homes, paths, said.rounds, files))
    if [(t.level, t.home, t.eyes, t.trouble, t.player) for t in trips] != asked:
        raise RuntimeError(f"{len(trips)} trips came back, not each of the {len(asked)} trips asked for once, so there's no table")
    print(table(trips))


if __name__ == "__main__":
    main(sys.argv[1:])
