import json

import flight
import numpy as np
from belfy_env import FORWARD, IDLE, LEFT, RIGHT
from crew import HERE

BRAINS = HERE / "brains"
MEMORY = 128


class Always:
    def __init__(self, move):
        self.move = move

    def pick(self, crew):
        return np.full(len(crew.home), self.move)


class Map:
    def pick(self, crew):
        told = crew.told()
        off = np.arctan2(told[:, 18], told[:, 17]) + crew.now[:, 5] * 5.0
        return np.where(np.abs(off) < 0.3, FORWARD, np.where(off > 0, LEFT, RIGHT))


class Brain:
    def __init__(self, layers, n):
        self.layers = {name: np.array(numbers) for name, numbers in layers.items()}
        self.sees_note = self.layers["eye.weight"].shape[1] == flight.LOOKS + flight.NOTE
        self.said = self.kept = np.zeros((n, MEMORY))

    def pick(self, crew):
        p, seen = self.layers, np.hstack([crew.looks, crew.door_note()]) if self.sees_note else crew.looks
        eye = np.tanh(seen.clip(-5, 5) @ p["eye.weight"].T + p["eye.bias"])
        gates = eye @ p["cell.weight_ih"].T + p["cell.bias_ih"] + self.said @ p["cell.weight_hh"].T + p["cell.bias_hh"]
        let_in, keep, new, out = np.split(gates, 4, 1)
        self.kept = self.kept / (1 + np.exp(-keep)) + np.tanh(new) / (1 + np.exp(-let_in))
        self.said = np.tanh(self.kept) / (1 + np.exp(-out))
        return np.argmax(np.hstack([eye, self.said]) @ p["will.weight"].T + p["will.bias"], 1)


def brain_layers(name):
    path = BRAINS / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"there's no pilot called {name}. Pick map, never, forward or a file in brains, like calm_1")
    return json.loads(path.read_text(encoding="utf-8"))["layers"]


def pilot(name, n):
    simple = {"map": Map(), "never": Always(IDLE), "forward": Always(FORWARD)}
    return simple[name] if name in simple else Brain(brain_layers(name), n)
