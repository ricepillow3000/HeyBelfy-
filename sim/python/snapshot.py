"""A picture of Belfy flying a home: her path, the solid and see-through furniture, and a red dot where she bumped.
Run: python snapshot.py passed-backup/<brain>.zip (a path inside sim/models) --level 5 --seeds 2000 2001 2002 --out <png>"""
import argparse
import subprocess
from collections import deque
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Rectangle

import gate
import homes
from belfy_env import GOAL_RADIUS, LOOK, BlankRoomEnv

MODELS = Path(__file__).resolve().parents[1] / "models"


def load(name):
    brain = (MODELS / name).resolve()
    if not brain.is_relative_to(MODELS.resolve()):
        raise SystemExit(f"load brains only from {MODELS}: {name}")
    from stable_baselines3 import PPO

    model = PPO.load(brain, device="cpu")
    if model.observation_space.shape[0] % LOOK["v2"]:
        raise SystemExit(f"{name} takes {model.observation_space.shape[0]} inputs, not a multiple of {LOOK['v2']}: only 31-sense brains fly here")
    return model, gate.stack_of(model, "v2")


def layout(home):
    return {"seed": home["seed"], "size": home["size"], "boxes": homes.boxes(home).tolist(), "nest": home["nest"]}


def fly(pick, level, seed, stack=1):
    home = homes.make_home(seed, level)
    env = BlankRoomEnv(senses="v2", held_out=True, homes=[layout(home)])
    obs, _ = env.reset(seed=seed)
    looks = deque([np.zeros_like(obs)] * (stack - 1) + [obs], maxlen=stack)
    path, hit_at, done = [env.pos.copy()], [], False
    while not done:
        obs, _, terminated, truncated, info = env.step(pick(np.concatenate(list(looks))))
        looks.append(obs)
        path.append(env.pos.copy())
        if info["wall_hit"]:
            hit_at.append(env.pos.copy())
        done = terminated or truncated
    return {"home": home, "seed": seed, "level": level, "reached": info["reached_goal"], "hits": len(hit_at), "steps": env.steps, "path": np.array(path), "hit_at": np.array(hit_at).reshape(-1, 2)}


def draw(trips, title):
    if not 1 <= len(trips) <= 3:
        raise ValueError(f"draw 1 to 3 trips, got {len(trips)}")
    fig, axes = plt.subplots(1, len(trips), figsize=(5.5 * len(trips), 5.5), squeeze=False)
    for ax, trip in zip(axes[0], trips):
        home = trip["home"]
        w, h = home["size"]
        ax.add_patch(Rectangle((0, 0), w, h, fill=False, edgecolor="black", linewidth=2))
        for x0, y0, x1, y1 in home["walls"]:
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color="black", gid="wall"))
        solid = homes.boxes(home)
        for piece in home["furniture"]:
            x0, y0, x1, y1 = piece["rect"]
            kind = "solid" if any(np.allclose(piece["rect"], b) for b in solid) else "visual"
            style = {"facecolor": "#333333"} if kind == "solid" else {"facecolor": "#e8e8e8", "hatch": "//", "edgecolor": "#999999"}
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, gid=kind, label=kind if kind not in ax.get_legend_handles_labels()[1] else None, **style))
        ax.add_patch(Circle(home["nest"], GOAL_RADIUS, color="green", alpha=0.5, label="nest"))
        ax.plot(*trip["path"][0], "o", color="gray", label="start")
        pairs = np.stack([trip["path"][:-1], trip["path"][1:]], axis=1)
        trail = LineCollection(pairs, cmap="viridis", label="path")
        trail.set_array(np.arange(len(pairs)))
        ax.add_collection(trail)
        ax.scatter(trip["hit_at"][:, 0], trip["hit_at"][:, 1], color="red", zorder=5, label="hits")
        ax.set_xlim(0, w)
        ax.set_ylim(0, h)
        ax.set_aspect("equal")
        ax.set_title(f"seed {trip['seed']} level {trip['level']}: {'home' if trip['reached'] else 'missed'}, {trip['hits']} bump{'' if trip['hits'] == 1 else 's'}, {trip['steps']} steps", fontsize=9)
        ax.legend(loc="upper right", fontsize=7)
    fig.suptitle(title)
    return fig


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("brain", help="a zip inside sim/models")
    ap.add_argument("--level", type=int, default=5)
    ap.add_argument("--seeds", type=int, nargs="+", default=[2000, 2001, 2002])
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    model, stack = load(args.brain)
    pick = lambda obs: int(model.predict(obs, deterministic=True)[0])
    trips = [fly(pick, args.level, seed, stack) for seed in args.seeds]
    commit = subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True, text=True, cwd=Path(__file__).parent).stdout.strip()
    fig = draw(trips, f"{Path(args.brain).name} @ {commit}")
    fig.savefig(args.out, dpi=110, bbox_inches="tight")
    for t in trips:
        print(f"seed {t['seed']}: {'home' if t['reached'] else 'missed'}, {t['hits']} bump{'' if t['hits'] == 1 else 's'}, {t['steps']} steps")
    print("saved", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
