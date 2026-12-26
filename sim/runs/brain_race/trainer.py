"""One run of the brain race, by race rule 2 in PLAN.md.
Run: python trainer.py memory 0 front            (method, seed, and which sensors: front or both)
     python trainer.py memory 0 front --trial 2  (two minutes on a few homes, never a race result)
The same command carries on after a crash. Runs live in belfy-brains in your home folder, not in the repo, so deleting a worktree can't delete a brain.
A run's folder ends up with brain.json and with run.json, which says how that brain was made, and how never moving, random, always forward (the one to beat) and t1 did on the same picking trips.
memory, the only method so far, is a small network with a memory that learns from zero. Nobody shows her how: no simple pilot was worth copying (saved/copying.txt).
Rules below is the one place for the budget and for what a new race may change: how long a trip is, which kinds of home she flies in and what she gets paid for.
ROOM below is the one place for what she practises in: a new body, new air and every fault drawn for each trip. Turn a real home's air (home_air.py) on there, and in judge.py's "wrong body" round, where she is picked.
Practice moves count for the budget of moves. Picking only counts for the minutes, because fair picking takes more moves than the whole budget.
The homes and the other players' flights are worked out once and kept in belfy-brains/ready. You can delete that folder any time.
judge.py flies a finished brain by this name: trainer.py:memory-0-front"""
import argparse
import contextlib
import hashlib
import json
import math
import os
import pathlib
import pickle
import sqlite3
import subprocess
import sys
import time
import zlib
from importlib import metadata
from typing import NamedTuple

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body"), str(HERE.parents[1] / "python")]

import fast
import judge
import numpy as np
import torch
from gymnasium import spaces
from real_body import HIT_COST, SLOTS, TICK, pool
from sb3_contrib import RecurrentPPO
from sb3_contrib.common.recurrent.policies import RecurrentActorCriticPolicy
from stable_baselines3.common.env_util import make_vec_env

RUNS = pathlib.Path.home() / "belfy-brains"
T1 = pathlib.Path.home() / "Claude/Projects/HeyBelfy/sim/runs/notes-1223/models/hb399b_t1.zip"
PRACTICE, PICKING = range(10_000, 10_200), range(60_000, 60_400)
SENSORS = {"front": "front", "both": "28"}
LOOK = len(SLOTS)
ROOM = {"like_chip": True, "shake": True, "gaps": fast.GAPS}
SAME_ROOM = (0, 1, 2, 1, 3)
clock = time.monotonic


class Rules(NamedTuple):
    """trips are the practice trips in a lesson, picks the trips in each picking home. trip_s is a trip's length in seconds.
    levels are the kinds of home, 0 empty and 9 furnished. pay is what each thing in step()'s info is worth: 10 for a new room is a guess."""

    moves: int = 10_000_000
    minutes: float = 60.0
    saves: int = 5
    trips: int = 160
    practice: range = PRACTICE
    picking: range = PICKING
    picks: int = 3
    trip_s: float = 600.0
    levels: tuple = (9,)
    pay: dict = {"new_room": 10.0, "new_floor": 1.0, "hard": -HIT_COST}

    @property
    def trip(self):
        return round(self.trip_s / TICK)


TRIAL = Rules(saves=1, practice=PRACTICE[:20], picking=PICKING[:20], picks=1)


class Bell:
    """Rung on every move, in practice and when picking, so a run stops at its last minute."""

    end = math.inf

    def __call__(self):
        if clock() > self.end:
            raise TimeoutError


class Rooms:
    """The rooms her whole body has been in. A furnished home's hallway is in two pieces, but it's one room. The room she starts in is no news."""

    def __init__(self, env):
        home = next(home for home in env.homes if home["map"] is env._dmap)
        self.r, self.rooms, self.doors = env.radius, home["rooms"], np.array(home["doors"], float).reshape(-1, 4)
        self.been = self.here(env.pos)

    def here(self, at):
        x, y = map(float, at)
        return {SAME_ROOM[k] for k, (left, low, right, high) in enumerate(self.rooms) if left <= x <= right and low <= y <= high}

    def news(self, at):
        new, first = self.here(at) - self.been, not self.been
        if not new or any(fast.gap(*at, door) < self.r for door in self.doors):
            return False
        self.been |= new
        return not first


class Practice(fast.FastEnv):
    """One practice trip after another, by the rules' length and pay. She gets only her last look: the older ones are for her memory to keep."""

    def __init__(self, bell, rules, **room):
        super().__init__(**room)
        self.bell, self.rules, self.observation_space = bell, rules, spaces.Box(-1.0, 1.0, (LOOK,), np.float32)

    def reset(self, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        self.visited = Rooms(self)
        return obs[-LOOK:], info

    def step(self, action):
        self.bell()
        obs, _, done, _, info = super().step(action)
        info["new_room"] = self.visited.news(self.pos)
        return obs[-LOOK:], sum(worth * info[thing] for thing, worth in self.rules.pay.items()), done, self.ticks >= self.rules.trip, info


def fly(who, home, body, rules, bell):
    """One picking trip, in the scoreboard's own "wrong body" round: new rooms and hard hits."""
    env, new, hits = judge.start(home, "wrong body", body), 0, 0
    obs, visited = env.obs, Rooms(env)
    who.reset()
    for _ in range(rules.trip):
        bell()
        obs, _, _, _, info = env.step(int(who.pick(who.observe(obs[-LOOK:]))))
        new, hits = new + visited.news(env.pos), hits + info["hard"]
    return new, hits


def exam(who, homes, body, rules, bell=lambda: None):
    """New rooms and hard hits a trip in every picking home. Each trip has its own dice, and a home's trips are averaged first, because luck counts by home."""
    return np.array([[fly(who, {**home, "seed": home["seed"] + 1000 * k}, body, rules, bell) for k in range(rules.picks)] for home in homes], float).mean(1)


def graded(got, others):
    """How a save did beside the safer of random and t1. bumps is how many more hard hits a trip she had, or 0 when it can't be told from luck: the 95% range, home by home, has zero in it."""
    safer = min((others[name] for name in ("random", "t1") if name in others), key=lambda other: other[:, 1].sum())
    more = got[:, 1] - safer[:, 1]
    return {"rooms": float(got[:, 0].mean()), "hits": float(got[:, 1].mean()), "bumps": float(more.mean()) if more.mean() > judge.margin(more) else 0.0}


def rank(save):
    """The smallest is kept. First the ones that don't hit hard more often than the safer of random and t1, then the most new rooms. If they all do, the fewest more."""
    return save["bumps"], -save["rooms"]


class Remembering(RecurrentActorCriticPolicy):
    @staticmethod
    def _process_sequence(features, lstm_states, episode_starts, lstm):
        """The stock one walks look by look when a trip starts. A sequence only ever starts a trip at its first look, so this gives the same numbers in one go."""
        n = lstm_states[0].shape[1]
        kept = 1 - episode_starts.reshape(n, -1)[:, 0].view(1, n, 1)
        out, states = lstm(features.reshape(n, -1, lstm.input_size).swapaxes(0, 1), tuple(kept * s for s in lstm_states))
        return out.transpose(0, 1).flatten(0, 1), states


class Memory:
    """Flies a saved memory network with numpy only."""

    def __init__(self, layers):
        self.layers = [np.array(layer) for layer in layers]
        self.reset()

    def reset(self):
        self.said = self.kept = np.zeros(len(self.layers[2]) // 4)

    def observe(self, look):
        return np.asarray(look, float)

    def pick(self, look):
        see, recall, a, b, choose, c = self.layers
        gates = (see @ look[-LOOK:] + recall @ self.said + a + b).reshape(4, -1)
        let_in, keep, let_out = 1 / (1 + np.exp(-gates[[0, 1, 3]]))
        self.kept = keep * self.kept + let_in * np.tanh(gates[2])
        self.said = let_out * np.tanh(self.kept)
        return int(np.argmax(choose @ self.said + c))


class Net:
    """The learner."""

    def __init__(self, seed, rules, homes, bell, body, envs, parts, memory, **ppo):
        torch.set_num_threads(1)
        if rules.trip % parts or rules.trips % envs:
            raise SystemExit(f"she can't split a trip of {rules.trip} looks in {parts}, or {rules.trips} trips over {envs} at once")
        self.seed, self.moves = seed, rules.trips * rules.trip
        env = make_vec_env(Practice, n_envs=envs, env_kwargs={"bell": bell, "rules": rules, "homes": homes, "body_path": body, **ROOM})
        self.model = RecurrentPPO(Remembering, env, n_steps=rules.trip // parts, seed=seed, device="cpu", policy_kwargs={"net_arch": [], "lstm_hidden_size": memory}, **ppo)

    def lesson(self, number):
        self.model.set_random_seed(int(np.random.default_rng([self.seed, number]).integers(10_000, 1 << 31)))
        self.model.learn(self.moves)
        return float(np.mean([trip["r"] for trip in self.model.ep_info_buffer]))

    def brain(self):
        policy = self.model.policy
        return {"layers": [p.tolist() for part in (policy.lstm_actor, policy.action_net) for p in part.parameters()]}


METHODS = {"memory": {"envs": 32, "stats_window_size": 160, "parts": 4, "batch_size": 1200, "n_epochs": 5, "gamma": 0.995, "memory": 64, "learning_rate": 3e-4, "ent_coef": 0.01}}


def version():
    return subprocess.run(["git", "describe", "--always", "--dirty", "--abbrev=40", "--exclude=*"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()


def simulator():
    """A fingerprint of every file of ours that's loaded, and body.json. version() can't tell two unsaved changes apart, this can."""
    return judge.sha([judge.REAL_BODY / "body.json", *(getattr(module, "__file__", None) or "" for module in list(sys.modules.values()))])


def put(path, data):
    with open(path, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def keep(path, what):
    data = zlib.compress(pickle.dumps(what), 1)
    put(path, hashlib.sha256(data).digest() + data)


def kept(path):
    """What keep() put there, or None if it's missing, cut off or damaged: the file starts with its own checksum."""
    data = path.read_bytes() if path.is_file() else b""
    return pickle.loads(zlib.decompress(data[32:])) if hashlib.sha256(data[32:]).digest() == data[:32] else None


def once(make, *needs):
    """What make() gives. It's kept for every later run with the same code and the same needs."""
    path = RUNS / "ready" / f"{make.__name__}-{hashlib.sha256(repr((simulator(), *needs)).encode()).hexdigest()[:16]}.save"
    path.parent.mkdir(parents=True, exist_ok=True)
    made = kept(path)
    if made is None:
        keep(path, made := make())
    return made


def houses(rules):
    """The practice homes and the picking homes, in every kind the rules ask for, each with the map she starts from. Any other home is refused before one is built."""
    for seeds, allowed in ((rules.practice, PRACTICE), (rules.picking, PICKING)):
        wrong = [seed for seed in seeds if seed not in allowed]
        if wrong:
            raise SystemExit(f"home {wrong[0]} is not for this: practise on {PRACTICE[0]} to {PRACTICE[-1]}, pick on {PICKING[0]} to {PICKING[-1]}")

    def homes():
        built = pool(rules.practice, rules.levels), pool(rules.picking, rules.levels)
        for home in built[0] + built[1]:
            fast.FastEnv(homes=[home]).reset(seed=home["seed"])
        return built

    return once(homes, rules.practice, rules.picking, rules.levels)


@contextlib.contextmanager
def alone(out):
    """Holds a run's folder. The PC lets go of it by itself when the run ends or dies."""
    with contextlib.closing(sqlite3.connect(out / "lock", timeout=0)) as lock:
        try:
            lock.execute("begin exclusive")
        except sqlite3.OperationalError as busy:
            raise SystemExit(f"another run is flying in {out}. Wait for it, or use another folder with --out") from busy
        yield


def race(method, seed, sensors, out, rules=Rules(), trial=False):
    if not trial and (rules != Rules() or version().endswith("-dirty") or judge.sha([T1]) != judge.T1):
        raise SystemExit(f"a race run needs the race rules, code that is all committed and t1 in {T1}. For a quick look add --trial 2")
    out.mkdir(parents=True, exist_ok=True)
    with alone(out):
        run(method, seed, sensors, out, rules, trial)


def run(method, seed, sensors, out, rules, trial):
    """Every save is a new file, so nobody who has an old one open can stop the run. If a crash cuts one off, the one before it counts. Only the very first has none before it."""
    body = judge.bodies((SENSORS[sensors],), out)[SENSORS[sensors]]
    settings = {"method": method, "seed": seed, "sensors": sensors, "trial": trial, "how": METHODS[method], **{name: str(value) if isinstance(value, range) else value for name, value in rules._asdict().items()},
                "body": {name: value["value"] for name, value in json.loads(pathlib.Path(body).read_text(encoding="utf-8")).items()}, "room": ROOM,
                "code": version(), "simulator": simulator(), "tools": {name: metadata.version(name) for name in ("numpy", "numba", "torch", "stable_baselines3", "sb3_contrib")}}
    state = {"settings": settings, "saved": 0, "lessons": 0, "seconds": 0.0, "over": False, "saves": [], "best": None}
    saved = sorted(out.glob("state-*.save"), reverse=True)
    state = next(filter(None, map(kept, saved)), state)
    if saved and not state["saved"] and saved[0].name != "state-00001.save":
        raise SystemExit(f"every save in {out} is damaged. Use another folder with --out")
    if state["settings"] != settings:
        raise SystemExit(f"{out} was started with other settings or other code. Use another folder with --out")
    practice, picking = houses(rules)

    def flights():
        players = {"never moves": "still", "random": "random", "always forward": "forward", **({"t1": str(T1)} if judge.sha([T1]) == judge.T1 else {})}
        return {name: exam(judge.player(who), picking, body, rules) for name, who in players.items()}

    others, bell = once(flights, sensors, rules.picking, rules.levels, rules.picks, rules.trip, judge.sha([T1])), Bell()
    learner = Net(seed, rules, practice, bell, body, **METHODS[method])
    if "learner" in state:
        learner.model.set_parameters(state["learner"], device="cpu")
    saves, limit, lesson, picks = state["saves"], 60 * rules.minutes, rules.trips * rules.trip, len(picking) * rules.picks * rules.trip
    began = clock() - state["seconds"]
    bell.end = began + limit
    while not state["over"]:
        spent, moves = clock() - began, state["lessons"] * lesson
        last = moves > 0 and spent + spent / (moves + len(saves) * picks) * (lesson + 1.5 * picks) > limit
        try:
            if last or moves + lesson > (len(saves) + 1) * rules.moves / rules.saves:
                text = json.dumps({**learner.brain(), "settings": settings})
                saves.append({"moves": moves, **graded(exam(Memory(json.loads(text)["layers"]), picking, body, rules, bell), others)})
                if min(saves, key=rank) is saves[-1]:
                    state["best"] = text
                state["over"] = last or len(saves) == rules.saves
                print(f"save {len(saves)}: {saves[-1]}", flush=True)
            else:
                pay = learner.lesson(state["lessons"])
                state["lessons"] += 1
                print(f"{moves + lesson} moves, {(clock() - began) / 60:.1f} min, pay a trip {pay:.2f}", flush=True)
        except TimeoutError:
            state["over"] = True
        state.update(saved=state["saved"] + 1, seconds=clock() - began, learner=learner.model.get_parameters())
        keep(new := out / f"state-{state['saved']:05}.save", state)
        for old in set(out.glob("state-*.save")) - {new}:
            with contextlib.suppress(PermissionError):
                old.unlink()
    if not state["best"]:
        raise SystemExit("the time ran out before one brain was picked")
    brain = state["best"].encode()
    put(out / "brain.json", brain)
    best = min(saves, key=rank)
    note = {"trial": trial, "moves": state["lessons"] * lesson, "minutes": state["seconds"] / 60, "saves": saves, "kept": saves.index(best) + 1,
            "beside": {name: {"rooms": float(got[:, 0].mean()), "hits": float(got[:, 1].mean())} for name, got in others.items()},
            "brain_sha256": hashlib.sha256(brain).hexdigest(), "settings": settings}
    put(out / "run.json", json.dumps(note, indent=1).encode())
    for name, got in {**note["beside"], f"she, save {note['kept']}": best}.items():
        print(f"{name:<14} {got['rooms']:.3f} new rooms and {got['hits']:.3f} hard hits a trip")
    print(f"wrote {out / 'brain.json'}", flush=True)


def __getattr__(name):
    """judge.py asks for a player by name. Here the name is a run's folder."""
    out = (RUNS / name).resolve()
    if not (out / "run.json").is_file():
        raise AttributeError(name)
    brain, note = (out / "brain.json").read_bytes(), json.loads((out / "run.json").read_bytes())
    if hashlib.sha256(brain).hexdigest() != note["brain_sha256"]:
        raise SystemExit(f"the brain in {out} changed after its run wrote it")
    return lambda: Memory(json.loads(brain)["layers"])


def main(argv):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("method", choices=METHODS)
    ask.add_argument("seed", type=int)
    ask.add_argument("sensors", choices=SENSORS)
    ask.add_argument("--trial", type=float, metavar="MINUTES")
    ask.add_argument("--out", type=pathlib.Path)
    said = ask.parse_args(argv)
    trial = said.trial is not None
    name = f"{'trial-' if trial else ''}{said.method}-{said.seed}-{said.sensors}"
    race(said.method, said.seed, said.sensors, said.out or RUNS / name, TRIAL._replace(minutes=said.trial) if trial else Rules(), trial)


if __name__ == "__main__":
    main(sys.argv[1:])
