"""Turns Belfy's trained brain into a C header for the robot's chip. Run from sim/chip:
python export.py ../models/gentle_flying_seed0.zip belfy_weights.h
The header holds float32 weights, and int8 weights with one scale per output neuron (compile with -DBELFY_INT8 to use those).
belfy_brain.c runs the same math as SB3: each layer is weights x input + bias, tanh between layers, the biggest score wins."""
import sys
from pathlib import Path

import numpy as np


def layers(model):
    policy = model.policy
    linear = [m for m in policy.mlp_extractor.policy_net if hasattr(m, "weight")] + [policy.action_net]
    return [(m.weight.detach().numpy().astype(np.float32), m.bias.detach().numpy().astype(np.float32), m is not policy.action_net)
            for m in linear]


def quantize(w, bits=8):
    top = 2 ** (bits - 1) - 1
    scale = (np.abs(w).max(axis=1, keepdims=True) / top).astype(np.float32)
    scale[scale == 0] = 1.0
    return np.clip(np.round(w / scale), -top, top).astype(np.int8), scale


def scores(layers, obs):
    x = np.asarray(obs, dtype=float)
    for w, b, tanh in layers:
        x = x @ np.asarray(w, dtype=float).T + b
        if tanh:
            x = np.tanh(x)
    return x


def footprint(layers):
    weights = sum(w.size for w, _, _ in layers)
    neurons = sum(b.size for _, b, _ in layers)
    rest = 4 * neurons + 4 * (len(layers) + 1)
    ram = 4 * (layers[0][0].shape[1] + 2 * max(w.shape[0] for w, _, _ in layers[:-1]) + layers[-1][0].shape[0])
    return {"float": (4 * weights + rest, ram), "int8": (weights + 4 * neurons + rest, ram)}


def _array(kind, name, values, fmt):
    return f"static const {kind} {name}[] = {{\n" + ",\n".join(", ".join(fmt(v) for v in values[i:i + 8]) for i in range(0, len(values), 8)) + "\n};\n"


def header(layers):
    sizes = [layers[0][0].shape[1]] + [w.shape[0] for w, _, _ in layers]
    flat = np.concatenate([w.ravel() for w, _, _ in layers])
    q = [quantize(w) for w, _, _ in layers]
    real = lambda v: f"{float(v):.9e}f"
    return "\n".join([
        "#ifndef BELFY_WEIGHTS_H", "#define BELFY_WEIGHTS_H",
        f"#define BELFY_INPUTS {sizes[0]}", f"#define BELFY_MOVES {sizes[-1]}", f"#define BELFY_LAYERS {len(layers)}",
        f"#define BELFY_WIDEST {max(sizes[1:-1])}", "#endif", "#ifdef BELFY_BRAIN_C",
        _array("int", "belfy_sizes", sizes, str),
        _array("float", "belfy_b", np.concatenate([b for _, b, _ in layers]), real),
        "#ifdef BELFY_INT8",
        _array("signed char", "belfy_w", np.concatenate([w.ravel() for w, _ in q]), str),
        _array("float", "belfy_scale", np.concatenate([s.ravel() for _, s in q]), real),
        "#else",
        _array("float", "belfy_w", flat, real),
        "#endif", "#endif", ""])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("use: python export.py brain.zip belfy_weights.h")
    if not Path(sys.argv[1]).is_file():
        sys.exit(f"no brain at {sys.argv[1]}: run `python train.py` in sim/python first, or pass the path to a trained brain zip")
    from stable_baselines3 import PPO
    brain = layers(PPO.load(sys.argv[1], device="cpu"))
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
        f.write(header(brain))
    for kind, (flash, ram) in footprint(brain).items():
        print(f"{kind}: {flash} bytes of weights in flash, {ram} bytes of RAM for one forward pass")
    print("wrote", sys.argv[2])
