"""Belfy's trained flying brain on the robot, with numpy only so it runs on a Raspberry Pi.
It reads the JSON that sim/python/export_brain.py writes and does the same math as sim/godot/belfy_brain.gd.
"""
import json
import pathlib

import numpy as np

MOVES = ("idle", "forward", "back", "left", "right")


def _fits(inputs, n_stack, look, layers):
    if not (type(n_stack) is int and type(look) is int and n_stack >= 1 and look >= 1 and inputs == look * n_stack and layers):
        return False
    width = inputs
    for w, b, act in layers:
        if not (w.ndim == 2 and w.shape[1] == width and b.shape == (w.shape[0],) and act in ("tanh", "none")
                and np.isfinite(w).all() and np.isfinite(b).all()):
            return False
        width = w.shape[0]
    return width == len(MOVES)


class Brain:
    def __init__(self, path):
        try:
            data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
            inputs, n_stack, look = data.get("inputs"), data.get("n_stack", 1), data.get("look", 21)
            layers = [(np.array(layer["w"], dtype=float), np.array(layer["b"], dtype=float), layer["act"]) for layer in data["layers"]]
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as e:
            raise ValueError(f"{path} is not a brain ({e}): run export_brain.py in sim/python") from e
        if not _fits(inputs, n_stack, look, layers):
            raise ValueError(f"{path} is not a brain for {look} numbers per look and {len(MOVES)} moves: run export_brain.py in sim/python")
        self.look, self.n_stack = look, n_stack
        self.layers = [(w, b, act == "tanh") for w, b, act in layers]
        self.reset()

    def reset(self):
        self.looks = np.zeros(self.look * self.n_stack, dtype=np.float32)

    def observe(self, look):
        look = np.asarray(look, dtype=np.float32)
        if look.shape != (self.look,) or not np.isfinite(look).all():
            raise ValueError(f"this brain takes {self.look} real numbers per look, not {look.tolist()}")
        self.looks = np.concatenate([self.looks[self.look:], look])
        return self.looks

    def scores(self, obs):
        x = np.asarray(obs, dtype=float)
        for w, b, tanh in self.layers:
            x = w @ x + b
            if tanh:
                x = np.tanh(x)
        return x

    def pick(self, obs):
        return int(np.argmax(self.scores(obs)))
