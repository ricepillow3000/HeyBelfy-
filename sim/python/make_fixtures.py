"""Writes the file Godot checks itself against, so Godot's room math can't drift from belfy_env.py.
Run `python make_fixtures.py` here after you change the env, then commit sim/godot/fixtures/obs_cases.json.
"""
import json
import pathlib

import numpy as np

import belfy_env as E
import export_brain

OUT = pathlib.Path(__file__).resolve().parents[1] / "godot" / "fixtures" / "obs_cases.json"
# headings near 0, +pi/2, -pi/2 and pi, so a flipped axis in Godot can't hide
HEADINGS = [0.0, 0.05, np.pi / 2, np.pi / 2 + 0.1, -np.pi / 2, -np.pi / 2 - 0.1, np.pi, np.pi - 0.1, -np.pi + 0.1, 1.0]
CASES = 30
STACK = 4
STACK_SEED = 3
RANDOM_OBS = 50
ROOM_SEEDS = [11, 23, 29, 55]
ROOM_CASES = 8
LAYOUT_SEED = 4  # a layout with a tight spot (a box near a wall), so Belfy can get squeezed and the revert is tested
SQUEEZE = ([0.6, 2.9], 0.785398, [(E.FORWARD, 100)])  # start, heading, actions: flies into that tight spot
ROLLOUT_STEPS = [(E.FORWARD, 50), (E.LEFT, 4), (E.FORWARD, 40), (E.RIGHT, 8), (E.BACK, 10), (E.FORWARD, 30)]


def _r(a):
    return np.round(np.asarray(a, dtype=float), 6).tolist()


class _Env(E.BlankRoomEnv):
    reverts = 0  # how many steps found her squeezed between obstacles and put her back

    def _overlaps_a_box(self):
        squeezed = super()._overlaps_a_box()
        self.reverts += squeezed
        return squeezed


def _env(pos, heading, vel, goal, boxes, room=(E.ROOM, E.ROOM), senses="v1"):
    env = _Env(senses=senses)
    env.room = np.array(room)
    env.pos, env.heading, env.vel, env.goal = np.array(pos), heading, np.array(vel), np.array(goal)
    env.boxes = np.array(boxes).reshape(-1, 4)
    return env


def room_layout():
    """The boxes Godot's room uses: a seeded Python layout that leaves her start (the room's middle) free."""
    env = E.BlankRoomEnv(n_boxes=E.LEVEL2_BOXES)
    env.reset(seed=LAYOUT_SEED)
    assert all(env._gap(b, np.array([E.ROOM / 2, E.ROOM / 2])) >= E.BOX_CLEARANCE for b in env.boxes), "pick a layout seed that leaves the middle free"
    return _r(env.boxes)


def _first_look(brain, obs):
    """What a brain sees on the first step of a trip: zeros for the looks she hasn't had yet, then this one."""
    return np.concatenate([np.zeros(len(obs) * (brain.get("n_stack", 1) - 1)), obs])


def _cases():
    brain = json.loads(export_brain.BRAIN.read_text(encoding="utf-8"))  # so these actions go stale when the brain changes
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
        cases.append({"pos": pos, "heading": heading, "vel": vel, "goal": goal, "boxes": boxes, "obs": _r(obs), "obs_v2": _r(_env(pos, heading, vel, goal, boxes, senses="v2")._obs()), "action": export_brain.pick(brain, _first_look(brain, obs)), "scores": _r(export_brain.scores(brain, _first_look(brain, obs)))})
    return cases


def _rollouts(boxes):
    """Fly her into the boxes with fixed actions, so Godot's push-out and squeeze revert must land where Python's do."""
    runs = []
    for i, (x0, y0, x1, y1) in enumerate(boxes):  # approach each box from the left, below or the right
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        sides = [([x0 - 0.6, cy], 0.0), ([cx, y0 - 0.6], np.pi / 2), ([x1 + 0.6, cy], np.pi)]
        legal = [(p, h) for p, h in sides if E.RADIUS <= min(p) and max(p) <= E.ROOM - E.RADIUS
                 and all(_Env._gap(b, np.array(p)) >= E.RADIUS for b in boxes)]
        assert legal, f"no legal start next to box {i}"
        runs.append((f"box{i}", legal[0][0], legal[0][1], ROLLOUT_STEPS))
    runs.append(("squeeze", SQUEEZE[0], SQUEEZE[1], SQUEEZE[2]))
    out = []
    for name, (x, y), heading, steps in runs:
        (x, y), heading = _r([x, y]), float(_r(heading))
        env = _env([x, y], heading, [0, 0], [E.ROOM / 2, E.ROOM / 2], boxes)
        env.steps = 0
        actions = [a for a, n in steps for _ in range(n)]
        touched = False
        for n, a in enumerate(actions):
            env.step(a)
            touched = touched or bool(env.reverts) or any(env._gap(b, env.pos) < E.RADIUS + 1e-6 for b in env.boxes)
            if name == "squeeze" and env.reverts:  # stop right on the revert, so its effect is the end state
                actions = actions[:n + 1]
                break
        out.append({"name": name, "start": {"pos": _r([x, y]), "heading": float(_r(heading)), "vel": [0.0, 0.0]},
                    "actions": actions, "touched": touched, "reverts": env.reverts, "end": {"pos": _r(env.pos), "vel": _r(env.vel)}})
    return out


def _rooms():
    """Rooms of other sizes from the same seeds the env makes, each with its boxes, nest and a few looks Godot must reproduce."""
    rng = np.random.default_rng(61)
    out = []
    for seed in ROOM_SEEDS:
        env = E.BlankRoomEnv(n_boxes=E.LEVEL2_BOXES, room_sizes=True)
        env.reset(seed=seed)
        size, boxes, goal = [float(v) for v in env.room], env.boxes, env.goal
        assert all(env._gap(b, env.room / 2) >= E.BOX_CLEARANCE for b in boxes), f"seed {seed} leaves no room for her start in the middle"
        cases = []
        for i in range(ROOM_CASES):
            pos, heading = env.pos, HEADINGS[i]
            if i >= ROOM_CASES // 2:
                x0, y0, x1, y1 = boxes[0]
                left = x0 - 0.5 >= E.RADIUS
                pos = np.array([x0 - 0.5 if left else x1 + 0.5, (y0 + y1) / 2])
                heading = (0.0 if left else np.pi) + rng.uniform(-0.3, 0.3)
            vel = rng.uniform(-0.35, 0.35, size=2)
            pos, heading, vel = _r(pos), float(_r(heading)), _r(vel)
            obs = _env(pos, heading, vel, goal, boxes, size)._obs()
            cases.append({"pos": pos, "heading": heading, "vel": vel, "goal": _r(goal), "obs": _r(obs), "obs_v2": _r(_env(pos, heading, vel, goal, boxes, size, "v2")._obs())})
        out.append({"seed": seed, "size": size, "layout": _r(boxes), "nest": _r(goal), "cases": cases})
    return out


def _random_obs():
    """Seeded random inputs (as many as the brain senses) with its scores, so every weight and bias matters."""
    brain = json.loads(export_brain.BRAIN.read_text(encoding="utf-8"))
    obs = np.round(np.random.default_rng(60).uniform(-1, 1, size=(RANDOM_OBS, brain["inputs"])), 6)
    return [{"obs": o.tolist(), "action": export_brain.pick(brain, o), "scores": _r(export_brain.scores(brain, o))} for o in obs]


def _moves(boxes):
    """One state, then each of the 5 moves through Python's step: Godot must move her the same way for each number."""
    start = {"pos": [2.0, 2.0], "heading": 0.7, "vel": [0.2, -0.1]}
    out = []
    for k in range(5):
        env = _env(start["pos"], start["heading"], start["vel"], [E.ROOM / 2, E.ROOM / 2], boxes)
        env.steps = 0
        env.step(k)
        out.append({"pos": _r(env.pos), "heading": float(_r(env.heading)), "vel": _r(env.vel)})
    return {"start": start, "after": out}


def _stack():
    """One trip with fixed actions and a small made-up 4-look brain: Godot's last 4 looks must come out in SB3's order (oldest first, zeros at the start)."""
    rng = np.random.default_rng(63)
    sizes = [E.LOOK["v1"] * STACK, 6, 5]
    brain = {"inputs": sizes[0], "n_stack": STACK, "layers": [
        {"w": _r(rng.normal(0, 0.3, (sizes[i + 1], sizes[i]))), "b": _r(rng.normal(0, 0.3, sizes[i + 1])), "act": "tanh" if i == 0 else "none"} for i in range(2)]}
    env = E.BlankRoomEnv(n_boxes=E.LEVEL2_BOXES)
    obs, _ = env.reset(seed=STACK_SEED)
    actions = [E.FORWARD] * 5 + [E.LEFT] * 3 + [E.FORWARD] * 4
    looks, seen, inputs = [np.zeros_like(obs)] * (STACK - 1) + [obs], [obs], []
    for a in [None] + actions:
        if a is not None:
            obs = env.step(a)[0]
            looks, seen = looks[1:] + [obs], seen + [obs]
        inputs.append(np.concatenate(looks))
    return {"seed": STACK_SEED, "n_stack": STACK, "actions": actions, "brain": brain, "obs": _r(seen), "inputs": _r(inputs),
            "picks": [export_brain.pick(brain, np.array(i)) for i in _r(inputs)]}


def build():
    layout = room_layout()
    return {"stack": _stack(), "layout": layout, "cases": _cases(), "rollouts": _rollouts(layout), "random": _random_obs(), "moves": _moves(layout), "rooms": _rooms()}


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(build(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT)
