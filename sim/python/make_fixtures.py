"""Writes the file Godot checks itself against, so Godot's room math can't drift from belfy_env.py.
Run `python make_fixtures.py` here after you change the env, then commit sim/godot/fixtures/obs_cases.json.
"""
import json
import pathlib

import numpy as np

import belfy_env as E

OUT = pathlib.Path(__file__).resolve().parents[1] / "godot" / "fixtures" / "obs_cases.json"
# headings near 0, +pi/2, -pi/2 and pi, so a flipped axis in Godot can't hide
HEADINGS = [0.0, 0.05, np.pi / 2, np.pi / 2 + 0.1, -np.pi / 2, -np.pi / 2 - 0.1, np.pi, np.pi - 0.1, -np.pi + 0.1, 1.0]
CASES = 30
ROLLOUT_STEPS = [(E.FORWARD, 50), (E.LEFT, 4), (E.FORWARD, 40), (E.RIGHT, 8), (E.BACK, 10), (E.FORWARD, 30)]


def _r(a):
    return np.round(np.asarray(a, dtype=float), 6).tolist()


def _env(pos, heading, vel, goal, boxes):
    env = E.BlankRoomEnv()
    env.pos, env.heading, env.vel, env.goal = np.array(pos), heading, np.array(vel), np.array(goal)
    env.boxes = np.array(boxes).reshape(-1, 4)
    return env


def room_layout():
    """The boxes Godot's room uses: the first seeded layout that leaves her start (the room's middle) free."""
    middle = np.array([E.ROOM / 2, E.ROOM / 2])
    for seed in range(1000):
        env = E.BlankRoomEnv(n_boxes=E.LEVEL2_BOXES)
        env.reset(seed=seed)
        if all(env._gap(b, middle) >= E.BOX_CLEARANCE for b in env.boxes):
            return _r(env.boxes)
    raise RuntimeError("no layout leaves the middle free")


def _cases():
    rng = np.random.default_rng(59)
    cases = []
    for i in range(CASES):
        env = E.BlankRoomEnv(n_boxes=E.LEVEL2_BOXES)
        env.reset(seed=i)
        pos, heading, goal, boxes = env.pos, env.heading, env.goal, env.boxes
        if i < len(HEADINGS):
            heading = HEADINGS[i]
        if i >= 20:  # stand a little way from a box and look at it, so feelers touch it
            x0, y0, x1, y1 = boxes[0]
            left = x0 - 0.5 >= E.RADIUS
            pos = np.array([x0 - 0.5 if left else x1 + 0.5, (y0 + y1) / 2])
            heading = (0.0 if left else np.pi) + rng.uniform(-0.3, 0.3)
        vel = rng.uniform(-0.35, 0.35, size=2)
        pos, heading, vel, goal, boxes = _r(pos), float(_r(heading)), _r(vel), _r(goal), _r(boxes)
        obs = _env(pos, heading, vel, goal, boxes)._obs()
        cases.append({"pos": pos, "heading": heading, "vel": vel, "goal": goal, "boxes": boxes, "obs": _r(obs)})
    return cases


def _rollouts(boxes):
    """Fly her into the boxes with fixed actions, so Godot's push-out has to land where Python's does."""
    starts = []
    for i, (x0, y0, x1, y1) in enumerate(boxes):  # approach each box from the left, below, then the right
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        starts.append([(max(x0 - 0.6, E.RADIUS), cy, 0.0), (cx, max(y0 - 0.6, E.RADIUS), np.pi / 2), (min(x1 + 0.6, E.ROOM - E.RADIUS), cy, np.pi)][i % 3])
    out = []
    for i, (x, y, heading) in enumerate(starts):
        env = _env([x, y], heading, [0, 0], [E.ROOM / 2, E.ROOM / 2], boxes)
        env.steps = 0
        actions = [a for a, n in ROLLOUT_STEPS for _ in range(n)]
        touched = False
        for a in actions:
            env.step(a)
            touched = touched or any(env._gap(b, env.pos) < E.RADIUS + 1e-6 for b in env.boxes)
        out.append({"name": f"box{i}", "start": {"pos": _r([x, y]), "heading": float(_r(heading)), "vel": [0.0, 0.0]},
                    "actions": actions, "touched": touched, "end": {"pos": _r(env.pos), "vel": _r(env.vel)}})
    return out


def build():
    layout = room_layout()
    return {"layout": layout, "cases": _cases(), "rollouts": _rollouts(layout)}


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(build(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT)
