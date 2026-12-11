"""Compare random moves with the trained Belfy over 100 seeded episodes. Run: python evaluate.py"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from stable_baselines3 import PPO

from belfy_env import BlankRoomEnv, GOAL_RADIUS, LEVEL2_BOXES, RADIUS, ROOM

SIM = Path(__file__).resolve().parent.parent
PNG = Path(__file__).resolve().parents[1] / "runs" / "sim-paths.png"
N = 100


def run_episode(env, pick, seed):
    obs, _ = env.reset(seed=seed)
    path, hits, done = [env.pos.copy()], 0, False
    while not done:
        obs, _, terminated, truncated, info = env.step(pick(obs))
        path.append(env.pos.copy())
        hits += info["wall_hit"]
        done = terminated or truncated
    return info["reached_goal"], hits, env.steps, np.array(path), env.goal.copy(), env.boxes.copy()


def score(name, pick):
    env = BlankRoomEnv(n_boxes=LEVEL2_BOXES)
    runs = [run_episode(env, pick, seed=1000 + i) for i in range(N)]
    print(f"{name:8s} success {100 * np.mean([r[0] for r in runs]):5.1f}%   "
          f"wall hits {np.mean([r[1] for r in runs]):5.2f}   steps {np.mean([r[2] for r in runs]):6.1f}")
    return runs


model = PPO.load(SIM / "models" / "belfy_ppo", device="cpu")
rng = np.random.default_rng(0)
score("random", lambda obs: int(rng.integers(5)))
trained = score("trained", lambda obs: int(model.predict(obs, deterministic=True)[0]))

fig, axes = plt.subplots(1, 4, figsize=(14, 3.8))
for ax, (ok, hits, steps, path, goal, boxes) in zip(axes, trained[:4]):
    for x0, y0, x1, y1 in boxes:
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, color="gray"))
    ax.plot(*path.T, "-", color="tab:blue")
    ax.plot(*path[0], "o", color="gray", label="start")
    ax.add_patch(plt.Circle(goal, GOAL_RADIUS, color="tab:green", alpha=0.4, label="nest"))
    ax.add_patch(plt.Circle(path[-1], RADIUS, color="tab:blue", alpha=0.6))
    ax.set(xlim=(0, ROOM), ylim=(0, ROOM), aspect="equal", title=f"{'reached' if ok else 'missed'} in {steps} steps")
axes[0].legend(loc="lower left", fontsize=7)
PNG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(PNG, dpi=100, bbox_inches="tight")
print("saved", PNG)
