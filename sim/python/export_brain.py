"""Copies Belfy's trained brain into a JSON file Godot can read. Run: python export_brain.py
Needs ../models/belfy_ppo.zip (python train.py makes it), or name another zip in ../models, like gentle_flying_seed0.zip, then add v2 if it learned the v2 senses. Writes ../godot/brain/belfy_brain.json
"n_stack" is how many of her last looks the brain sees at once (inputs = look * n_stack).
"senses" and "look" say what one look holds (v1 is 21 numbers, v2 is 31; a file without them is v1).
Each layer is {"w": [out][in] weights, "b": biases, "act": "tanh" or "none"}.
"""
import json
import pathlib
import sys

import numpy as np

from belfy_env import LOOK

SIM = pathlib.Path(__file__).resolve().parent.parent
MODEL = SIM / "models" / "belfy_ppo.zip"
BRAIN = SIM / "godot" / "brain" / "belfy_brain.json"


def export(model, out, senses="v1"):
    inputs, look = model.observation_space.shape[0], LOOK[senses]
    if inputs % look:
        sys.exit(f"this brain senses {inputs} numbers but Belfy's room gives {look} each look: run `python train.py` to teach her again, or pass v2 if she learned the v2 senses")
    policy = model.policy
    layers = [(m, "tanh") for m in policy.mlp_extractor.policy_net if hasattr(m, "weight")]  # each Linear there is followed by a Tanh
    layers.append((policy.action_net, "none"))
    brain = {"inputs": inputs, "n_stack": inputs // look, "senses": senses, "look": look, "layers": [
        {"w": m.weight.detach().numpy().astype(float).tolist(), "b": m.bias.detach().numpy().astype(float).tolist(), "act": act}
        for m, act in layers]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(brain, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def scores(brain, obs):
    """Her brain's score for each move: the same math belfy_brain.gd runs."""
    x = np.asarray(obs, dtype=float)
    for layer in brain["layers"]:
        x = np.asarray(layer["w"]) @ x + layer["b"]
        if layer["act"] == "tanh":
            x = np.tanh(x)
    return x


def pick(brain, obs):
    """The move her brain picks (0..4 = idle, forward, back, left, right)."""
    return int(np.argmax(scores(brain, obs)))


if __name__ == "__main__":
    from stable_baselines3 import PPO
    model = MODEL.parent / pathlib.Path(sys.argv[1]).name if len(sys.argv) > 1 else MODEL
    if not model.is_file():
        sys.exit(f"no brain at {model}: run `python train.py` first")
    export(PPO.load(model, device="cpu"), BRAIN, sys.argv[2] if len(sys.argv) > 2 else "v1")
    print("wrote", BRAIN)
