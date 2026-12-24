"""One run of the brain race, by the rules in part 4 of PLAN.md.
Run: python trainer.py METHOD SEED SENSORS      (METHOD: pilot, leash or memory. SENSORS: front or both)
     python trainer.py memory 0 front --trial 2 (two minutes on a few homes, never a race result)
The same command carries on after a crash. Runs live in belfy-brains in your home folder, not in the repo, so deleting a worktree can't delete a brain.
A run's folder ends up with brain.json and with run.json, which says how that brain was made.
  pilot: tunes the simple pilot's knobs. It works for any pay, and the untuned pilot is where it starts.
  leash: a small memory network copies the simple pilot first, then practises, and pays for each move the pilot wouldn't make.
  memory: the same network from zero, with no pilot.
Every move she flies counts for the budget, in practice, in a search and when picking. She practises with her body, air and sight drawn fresh each trip. ROOMS below is the one place that says which body she flies in.
Rules below is the one place for the budget and for what a new race may change: how long a trip is, which kinds of home she flies in and what she gets paid for.
judge.py flies a finished brain by this name: trainer.py:leash-0-front"""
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
from real_body import HIT_COST, SLOTS, STACK, TICK, TRIP_S, pool
from sb3_contrib import RecurrentPPO
from sb3_contrib.common.recurrent.policies import RecurrentActorCriticPolicy
from simple_pilot import KNOBS, START
from simple_pilot import Pilot as Simple
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor

RUNS = pathlib.Path.home() / "belfy-brains"
PRACTICE, PICKING = range(10_000, 10_200), range(60_000, 60_400)
SENSORS = {"front": "front", "both": "28"}
LOOK, SAID = len(SLOTS), 5
ROOMS = {"practice": {"like_chip": True, "shake": True, "gaps": fast.GAPS}, "picking": {"like_chip": True, "air": 0.05}}
NEEDED = {"push", "sun", "bad"}
FEW = 2
clock = time.monotonic


class Rules(NamedTuple):
    """trip_s is a trip's length in seconds. levels are the kinds of home, 0 empty and 9 furnished. pay is what each thing in step()'s info is worth."""

    moves: int = 10_000_000
    minutes: float = 60.0
    saves: int = 5
    trips: int = 160
    practice: range = PRACTICE
    picking: range = PICKING
    trip_s: float = TRIP_S
    levels: tuple = (0, 9)
    pay: dict = {"new_floor": 1.0, "hard": -HIT_COST}

    @property
    def trip(self):
        return round(self.trip_s / TICK)


TRIAL = Rules(saves=1, practice=PRACTICE[:20], picking=PICKING[:20])


class TimeUp(Exception):
    pass


class Meter:
    """Counts every move of a run, and stops it when the bell rings."""

    moves, bell = 0, math.inf

    def tick(self):
        if clock() > self.bell:
            raise TimeUp
        self.moves += 1


class Practice(fast.FastEnv):
    """One practice trip after another, by the rules' length and pay. With a pilot, each look also ends with the move it would make."""

    def __init__(self, meter, rules, pilot=False, **room):
        super().__init__(**room)
        self.meter, self.rules, self.pilot = meter, rules, Simple() if pilot else None
        self.observation_space = spaces.Box(-1.0, 1.0, (STACK * LOOK + SAID,), np.float32)

    def _told(self, obs):
        said = np.zeros(SAID, np.float32)
        if self.pilot:
            said[self.pilot.pick(self.pilot.observe(obs[-LOOK:]))] = 1
        return np.append(obs, said)

    def reset(self, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        if self.pilot:
            self.pilot.reset()
        return self._told(obs), info

    def step(self, action):
        self.meter.tick()
        obs, _, done, _, info = super().step(action)
        return self._told(obs), sum(worth * info[thing] for thing, worth in self.rules.pay.items()), done, self.ticks >= self.rules.trip, info


def fly(who, env, seed):
    """One whole trip: her pay and her hard hits."""
    (obs, _), paid, hits, late = env.reset(seed=seed), 0.0, 0, False
    who.reset()
    while not late:
        obs, pay, _, late, info = env.step(who.pick(who.observe(obs[-SAID - LOOK:-SAID])))
        paid, hits = paid + pay, hits + info["hard"]
    return paid, hits


class LastLook(BaseFeaturesExtractor):
    def __init__(self, space):
        super().__init__(space, LOOK)

    def forward(self, obs):
        return obs[:, -SAID - LOOK:-SAID]


class Remembering(RecurrentActorCriticPolicy):
    @staticmethod
    def _process_sequence(features, lstm_states, episode_starts, lstm):
        """The stock one walks look by look when a trip starts. A sequence only ever starts a trip at its first look, so this gives the same numbers in one go."""
        n = lstm_states[0].shape[1]
        kept = 1 - episode_starts.reshape(n, -1)[:, 0].view(1, n, 1)
        out, states = lstm(features.reshape(n, -1, lstm.input_size).swapaxes(0, 1), tuple(kept * s for s in lstm_states))
        return out.transpose(0, 1).flatten(0, 1), states


class Leashed(Remembering):
    def evaluate_actions(self, obs, actions, lstm_states, episode_starts):
        """Where the trainer wants entropy it gets how likely she finds the pilot's move, so ent_coef is the price of straying."""
        will, _ = self.get_distribution(obs, lstm_states.pi, episode_starts)
        leash = (obs[:, -SAID:] * will.distribution.logits).sum(1)
        return self.predict_values(obs, lstm_states.vf, episode_starts), will.log_prob(actions), leash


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


def player(brain):
    if brain["kind"] == "memory":
        return Memory(brain["layers"])
    who = Simple()
    who.knobs = np.array(brain["knobs"])
    return who


class Search:
    """Pushes all the pilot's knobs a little at random, flies the same trip with the push and with its opposite, and goes the way that paid more.
    pull adds up what each knob seems worth and luck how big pull would be by chance. The step shrinks to nothing when pull is no bigger than luck."""

    def __init__(self, seed, rules, room, push, from_zero, step, fade):
        self.seed, self.pairs, self.step, self.fade, self.env = seed, rules.trips // 2, step, fade, Practice(rules=rules, **room)
        self.middle = np.array([START[k] for k in KNOBS])
        self.size = np.where(self.middle == 0, from_zero, push * self.middle)
        self.pull, self.luck = np.zeros(len(KNOBS)), 0.0

    def lesson(self, number, share):
        dice = np.random.default_rng([self.seed, number])
        pushes, trips = dice.normal(size=(self.pairs, len(KNOBS))), dice.integers(10_000, 1 << 31, self.pairs).tolist()
        paid = np.array([[fly(player(self.brain(way * push)), self.env, trip)[0] for way in (1, -1)] for push, trip in zip(pushes, trips)])
        worth = (paid[:, :1] - paid[:, 1:]) * pushes
        self.pull = self.fade * self.pull + worth.mean(0)
        self.luck = self.fade ** 2 * self.luck + float(worth.var(0).sum()) / self.pairs
        strength = self.pull @ self.pull
        if strength > self.luck:
            self.middle = np.maximum(self.middle + self.step * (1 - self.luck / strength) * self.pull / math.sqrt(strength) * self.size, 0)
        return float(paid.mean())

    def state(self):
        return {"middle": self.middle.tolist(), "pull": self.pull.tolist(), "luck": self.luck}

    def load(self, state):
        self.middle, self.pull, self.luck = np.array(state["middle"]), np.array(state["pull"]), state["luck"]

    def brain(self, push=0.0):
        return {"kind": "simple", "knobs": np.maximum(self.middle + push * self.size, 0).tolist()}


class Net:
    def __init__(self, seed, rules, room, leash, copy, envs, parts, lr, copy_lr, copy_leash, ent_coef, **ppo):
        torch.set_num_threads(1)
        if rules.trip % parts or rules.trips % envs:
            raise SystemExit(f"she can't split a trip of {rules.trip} looks in {parts}, or {rules.trips} trips over {envs} at once")
        self.seed, self.moves, self.copy, self.lr, self.price = seed, rules.trips * rules.trip, copy, (copy_lr, lr), (copy_leash, ent_coef)
        env = make_vec_env(Practice, n_envs=envs, env_kwargs={"rules": rules, "pilot": leash, **room})
        look = {"features_extractor_class": LastLook, "net_arch": [], "lstm_hidden_size": ppo.pop("memory")}
        self.model = RecurrentPPO(Leashed if leash else Remembering, env, n_steps=rules.trip // parts, seed=seed, device="cpu", policy_kwargs=look, **ppo)

    def lesson(self, number, share):
        late = share >= self.copy
        self.model.ent_coef, self.model.lr_schedule = self.price[late], lambda _: self.lr[late]
        self.model.set_random_seed(int(np.random.default_rng([self.seed, number]).integers(10_000, 1 << 31)))
        self.model.learn(self.moves)
        return float(np.mean([trip["r"] for trip in self.model.ep_info_buffer]))

    def state(self):
        return self.model.get_parameters()

    def load(self, state):
        self.model.set_parameters(state, device="cpu")

    def brain(self):
        policy = self.model.policy
        return {"kind": "memory", "layers": [p.tolist() for part in (policy.lstm_actor, policy.action_net) for p in part.parameters()]}


NET = {"envs": 32, "stats_window_size": 160, "parts": 4, "batch_size": 1200, "n_epochs": 5, "gamma": 0.995, "memory": 64, "lr": 3e-4, "copy_lr": 1e-3, "copy_leash": 10.0}
METHODS = {"pilot": (Search, {"push": 0.25, "from_zero": 0.03, "step": 0.15, "fade": 0.9}),
           "leash": (Net, {**NET, "leash": True, "copy": 0.05, "ent_coef": 0.1}),
           "memory": (Net, {**NET, "leash": False, "copy": 0.0, "ent_coef": 0.01})}


def houses(rules):
    """The practice homes and the picking homes, each in every kind the rules ask for. Any other home is refused before one is built."""
    for seeds, allowed in ((rules.practice, PRACTICE), (rules.picking, PICKING)):
        wrong = [seed for seed in seeds if seed not in allowed]
        if wrong:
            raise SystemExit(f"home {wrong[0]} is not for this: practise on {PRACTICE[0]} to {PRACTICE[-1]}, pick on {PICKING[0]} to {PICKING[-1]}")
    homes = pool(rules.practice, rules.levels), pool(rules.picking, rules.levels)
    for home in homes[0] + homes[1]:
        fast.FastEnv(homes=[home]).reset(seed=home["seed"])
    return homes


def version():
    return subprocess.run(["git", "describe", "--always", "--dirty", "--abbrev=40", "--exclude=*"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()


def simulator():
    """A fingerprint of every file of ours that's loaded, and body.json. version() can't tell two unsaved changes apart, this can."""
    return judge.sha([judge.REAL_BODY / "body.json", *(getattr(module, "__file__", None) or "" for module in list(sys.modules.values()))])


def rank(save):
    """The smallest is kept: the most earned with at most FEW hard hits. If no save has that few, the fewest hits, then the most earned."""
    return max(save["hits"] - FEW, 0), -save["earned"]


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
    ready = all(room.get("like_chip") for room in ROOMS.values()) and NEEDED <= set(ROOMS["practice"].get("gaps", ())) and rules == Rules()
    if not trial and (not ready or version().endswith("-dirty")):
        raise SystemExit("a race run needs the race rules, a body like the chip, the push, sun and bad reading gaps, and code that is all committed. For a quick look add --trial 2")
    out.mkdir(parents=True, exist_ok=True)
    with alone(out):
        run(method, seed, sensors, out, rules, trial)


def run(method, seed, sensors, out, rules, trial):
    """Every save is a new file, so nobody who has an old one open can stop the run. If a crash cuts one off, the one before it counts. Only the very first has none before it."""
    body = judge.bodies((SENSORS[sensors],), out)[SENSORS[sensors]]
    numbers = {name: value["value"] for name, value in json.loads(pathlib.Path(body).read_text(encoding="utf-8")).items()}
    kind, how = METHODS[method]
    settings = {"method": method, "seed": seed, "sensors": sensors, "trial": trial, "how": how,
                **{name: str(value) if isinstance(value, range) else value for name, value in rules._asdict().items()},
                "body": json.loads(json.dumps({"rooms": ROOMS, "numbers": numbers})),
                "code": version(), "simulator": simulator(), "tools": {name: metadata.version(name) for name in ("numpy", "numba", "torch", "stable_baselines3", "sb3_contrib")}}
    state = {"settings": settings, "saved": 0, "lessons": 0, "moves": 0, "seconds": 0.0, "over": False, "saves": [], "best": None}
    saved = sorted(out.glob("state-*.save"), reverse=True)
    state = next(filter(None, map(kept, saved)), state)
    if saved and not state["saved"] and saved[0].name != "state-00001.save":
        raise SystemExit(f"every save in {out} is damaged. Use another folder with --out")
    if state["settings"] != settings:
        raise SystemExit(f"{out} was started with other settings or other code. Use another folder with --out")
    practice, picking = houses(rules)
    meter = Meter()
    learner = kind(seed, rules, {"meter": meter, "homes": practice, "body_path": body, **ROOMS["practice"]}, **how)
    if "learner" in state:
        learner.load(state["learner"])
    saves, limit, lesson, exam = state["saves"], 60 * rules.minutes, rules.trips * rules.trip, len(picking) * rules.trip
    began = clock() - state["seconds"]
    meter.moves, meter.bell = state["moves"], began + limit
    while not state["over"]:
        spent = clock() - began
        last = meter.moves > 0 and spent + spent / meter.moves * (lesson + 1.5 * exam) > limit
        try:
            if last or meter.moves + lesson + exam > (len(saves) + 1) * rules.moves / rules.saves:
                text = json.dumps({**learner.brain(), "settings": settings})
                who = player(json.loads(text))
                paid, hits = zip(*(fly(who, Practice(meter, rules, homes=[home], body_path=body, **ROOMS["picking"]), home["seed"]) for home in picking))
                saves.append({"moves": meter.moves, "hits": sum(hits), "earned": float(np.mean(paid)) - rules.pay.get("hard", 0) * sum(hits) / len(hits)})
                if min(saves, key=rank) is saves[-1]:
                    state["best"] = text
                state["over"] = last or len(saves) == rules.saves
                print(f"save {len(saves)}: {saves[-1]}", flush=True)
            else:
                pay = learner.lesson(state["lessons"], meter.moves / rules.moves)
                state["lessons"] += 1
                print(f"{meter.moves} moves, {(clock() - began) / 60:.1f} min, pay a trip {pay:.2f}", flush=True)
        except TimeUp:
            state["over"] = True
        state.update(saved=state["saved"] + 1, moves=meter.moves, seconds=clock() - began, learner=learner.state())
        keep(new := out / f"state-{state['saved']:05}.save", state)
        for old in set(out.glob("state-*.save")) - {new}:
            with contextlib.suppress(PermissionError):
                old.unlink()
    if not state["best"]:
        raise SystemExit("the time ran out before one brain was picked")
    brain = state["best"].encode()
    put(out / "brain.json", brain)
    note = {"trial": trial, "moves": state["moves"], "minutes": state["seconds"] / 60, "saves": saves, "kept": saves.index(min(saves, key=rank)) + 1,
            "brain_sha256": hashlib.sha256(brain).hexdigest(), "settings": settings}
    put(out / "run.json", json.dumps(note, indent=1).encode())
    print(f"kept save {note['kept']}, wrote {out / 'brain.json'}", flush=True)


def __getattr__(name):
    """judge.py asks for a player by name. Here the name is a run's folder."""
    out = (RUNS / name).resolve()
    if not (out / "run.json").is_file():
        raise AttributeError(name)
    brain, note = (out / "brain.json").read_bytes(), json.loads((out / "run.json").read_bytes())
    if hashlib.sha256(brain).hexdigest() != note["brain_sha256"]:
        raise SystemExit(f"the brain in {out} changed after its run wrote it")
    return lambda: player(json.loads(brain))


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
