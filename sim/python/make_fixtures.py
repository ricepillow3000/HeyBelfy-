"""Writes the file Godot checks itself against, so Godot's room math can't drift from belfy_env.py.
Run `python make_fixtures.py` here after you change the env, then commit sim/godot/fixtures/obs_cases.json.
"""
import itertools
import json
import pathlib

import numpy as np

import belfy_env as E
import export_brain
import homes
from lidar import lidar

OUT = pathlib.Path(__file__).resolve().parents[1] / "godot" / "fixtures" / "obs_cases.json"
LIDAR_OUT = OUT.parent / "lidar_cases.json"
RULES_OUT = OUT.parent / "rule_cases.json"
RULES_SEED = 10000
RULE_STARTS, RULE_BRAINS, RULE_LOOKS = 60, 12, 8
FEEL_TRIPS, FEEL_STEPS = 100, 150
LIDAR_KINDS = [(8, 2.0), (8, 4.0), (36, 2.0), (36, 4.0)]
LIDAR_CASES = 50
# headings near 0, +pi/2, -pi/2 and pi, so a flipped axis in Godot can't hide
HEADINGS = [0.0, 0.05, np.pi / 2, np.pi / 2 + 0.1, -np.pi / 2, -np.pi / 2 - 0.1, np.pi, np.pi - 0.1, -np.pi + 0.1, 1.0]
CASES = 30
STACK = 4
STACK_SEED = 3
RANDOM_OBS = 50
ROOM_SEEDS = [11, 23, 29, 55]
ROOM_CASES = 8
LAYOUT_SEED = 4  # a layout with a tight spot (a box near a wall), so Belfy can get squeezed and the revert is tested
SQUEEZE = ([0.35, 3.0], -1.3, [(E.FORWARD, 100)])
BUMP_RULE = "slot 15 is 1.0 on a look when, at the spot she tried to move to this step (before any push-out), she touches or overlaps a wall or box she was not touching at her last try, and her speed into that new surface is at least bump_min_speed_change m/s; speed into a surface is her velocity along its outward normal, and only the new surfaces count"
BUMP_CONTACTS = "a contact is named by index: walls 0 to 3 are left (x=0), right (x=room width), bottom (y=0), top (y=room depth), then boxes are 4 plus their index in the boxes list (homes.json order for homes)"
STUCK_RULE = "slot 16: each look, her stuck count goes up by 1 when her net move (straight distance) from where she was stuck_window looks ago, or from the trip start before that many looks, is under stuck_move m; otherwise it goes back to 0; it is 0 at the start; slot 16 reads stuck_table[min(count, stuck_looks + 1)]"
STUCK_ACTIONS = [E.IDLE] * 30 + [E.FORWARD, E.BACK] * 15 + [E.FORWARD] * 25 + [E.LEFT, E.RIGHT] * 5
ROLLOUT_STEPS = [(E.FORWARD, 50), (E.LEFT, 4), (E.FORWARD, 40), (E.RIGHT, 8), (E.BACK, 10), (E.FORWARD, 30)]


def _r(a):
    return np.round(np.asarray(a, dtype=float), 6).tolist()


class _Env(E.BlankRoomEnv):
    reverts = 0  # how many steps found her squeezed between obstacles and put her back

    def _overlaps_a_box(self):
        squeezed = super()._overlaps_a_box()
        self.reverts += squeezed
        return squeezed


def _env(pos, heading, vel, goal, boxes, room=(E.ROOM, E.ROOM), senses="v1", memory=None, bump=0.0):
    env = _Env(senses=senses)
    if memory:
        env.nest_seen_at = None if memory["pos"] is None else np.array(memory["pos"])
        env.nest_since = memory["since"]
    env.room, env.bump = np.array(room), bump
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


def _memory(rng, room):
    """A made-up nest memory for one look: never seen one time in three, else a spot in the room and how long ago."""
    if rng.integers(3) == 0:
        return {"pos": None, "since": 0.0}
    return {"pos": _r(rng.uniform(0.2, room - 0.2)), "since": float(np.round(rng.uniform(0, 70), 1))}


def _cases():
    brain = json.loads(export_brain.BRAIN.read_text(encoding="utf-8"))  # so these actions go stale when the brain changes
    rng = np.random.default_rng(59)
    memory_rng = np.random.default_rng(67)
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
        memory = _memory(memory_rng, np.array([E.ROOM, E.ROOM]))
        bump = float(i % 3 == 1)
        cases.append({"pos": pos, "heading": heading, "vel": vel, "goal": goal, "boxes": boxes, "memory": memory, "bump": bump, "obs": _r(obs), "obs_v2": _r(_env(pos, heading, vel, goal, boxes, senses="v2", memory=memory, bump=bump)._obs()), "action": export_brain.pick(brain, _first_look(brain, obs)), "scores": _r(export_brain.scores(brain, _first_look(brain, obs)))})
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
    memory_rng = np.random.default_rng(68)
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
            memory = _memory(memory_rng, np.array(size))
            cases.append({"pos": pos, "heading": heading, "vel": vel, "goal": _r(goal), "memory": memory, "obs": _r(obs), "obs_v2": _r(_env(pos, heading, vel, goal, boxes, size, "v2", memory)._obs())})
        out.append({"seed": seed, "size": size, "layout": _r(boxes), "nest": _r(goal), "cases": cases})
    return out


def _los_cases():
    """Hand-placed v2 looks for the line of sight: a box beyond the nest, one behind her, and one in the way with and without a memory."""
    wall = [[1.8, 1.0, 2.2, 3.0]]
    specs = [
        ([2.0, 2.0], [[2.5, 1.5, 3.0, 2.5]], {"pos": None, "since": 0.0}),
        ([2.0, 2.0], [[0.2, 1.5, 0.6, 2.5]], {"pos": [3.0, 3.0], "since": 5.0}),
        ([3.0, 2.0], wall, {"pos": [3.0, 2.2], "since": 12.5}),
        ([3.0, 2.0], wall, {"pos": None, "since": 0.0}),
    ]
    out = []
    for goal, boxes, memory in specs:
        pos, heading, vel = [1.0, 2.0], 0.4, [0.1, -0.05]
        out.append({"pos": pos, "heading": heading, "vel": vel, "goal": goal, "boxes": boxes, "memory": memory, "obs_v2": _r(_env(pos, heading, vel, goal, boxes, senses="v2", memory=memory)._obs())})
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


def _stuck_trip():
    """A trip that hovers, dithers, flies off and twitches: Godot's slot 16 must follow the same count."""
    start = {"pos": [2.0, 2.0], "heading": 0.7, "vel": [0.0, 0.0], "goal": [0.5, 0.5]}
    env = _env(start["pos"], start["heading"], start["vel"], start["goal"], [], senses="v2")
    env.steps = 0
    pos, stuck = [], []
    for a in STUCK_ACTIONS:
        obs = env.step(a)[0]
        pos.append(_r(env.pos))
        stuck.append(float(_r(obs[16])))
    return {**start, "actions": STUCK_ACTIONS, "pos": pos, "stuck": stuck}


def lidar_cases():
    """Scans from random spots in seeded homes (and an empty 4 m room every tenth case), for each ray count and range Godot's lidar must match."""
    rng = np.random.default_rng(71)
    out = []
    for i in range(LIDAR_CASES):
        if i % 10 == 0:
            room, boxes = [E.ROOM, E.ROOM], []
        else:
            home = homes.make_home(homes.FIRST_TRAIN_SEED + i, int(rng.integers(homes.LEVELS + 1)))
            room, boxes = [float(v) for v in home["size"]], _r(homes.boxes(home))
        n_rays, max_range = LIDAR_KINDS[i % len(LIDAR_KINDS)]
        pos, heading = _r(rng.uniform(0.0, room)), float(_r(rng.uniform(-np.pi, np.pi)))
        out.append({"pos": pos, "heading": heading, "room": room, "boxes": boxes, "n_rays": n_rays, "max_range": max_range,
                    "expected": lidar(np.array(pos), heading, np.array(room), np.array(boxes), n_rays, max_range).tolist()})
    return out


def _rule_start(rng):
    while True:
        room = _r(rng.uniform(2.0, 8.0, 2))
        corners, sizes = rng.uniform(0.0, room, (int(rng.integers(5)), 2)), rng.uniform(0.2, 1.5, (4, 2))
        boxes = [_r([*c, *np.minimum(c + s, room)]) for c, s in zip(corners, sizes)]
        pos, speed, way = rng.uniform(E.RADIUS, np.array(room) - E.RADIUS), rng.uniform(0.0, 0.28), rng.uniform(-np.pi, np.pi)
        near = boxes[0] if boxes else [-1.0, 0.0, 0.0, room[1]]
        edge = np.clip(pos, near[:2], near[2:])
        if rng.random() < 0.7 and (off := pos - edge).any():
            off /= np.hypot(*off)
            pos, way = edge + off * (E.RADIUS + rng.uniform(0.001, 0.02)), np.arctan2(-off[1], -off[0])
        pos = _r(np.clip(pos, E.RADIUS, np.array(room) - E.RADIUS))
        start = {"room": room, "boxes": boxes, "pos": pos, "heading": float(_r(rng.uniform(-7.0, 7.0))), "vel": _r([speed * np.cos(way), speed * np.sin(way)])}
        if not _env(pos, start["heading"], start["vel"], room, boxes, room)._overlaps_a_box():
            return start


def _rule_brain(rng):
    look, stack = int(rng.integers(2, 7)), int(rng.integers(1, 5))
    widths = [look * stack, *(int(n) for n in rng.integers(2, 6, int(rng.integers(3)))), 5]
    layers = [{"w": _r(rng.normal(size=(b, a))), "b": _r(rng.normal(size=b)), "act": "none" if i == len(widths) - 2 else "tanh"}
              for i, (a, b) in enumerate(itertools.pairwise(widths))]
    brain = {"inputs": look * stack, "n_stack": stack, "look": look, "layers": layers}
    looks, trip = np.zeros((stack, look)), []
    for new in _r(rng.uniform(-1.0, 1.0, (RULE_LOOKS, look))):
        looks = np.vstack([looks[1:], new])
        trip.append({"look": new, "pick": export_brain.pick(brain, looks.ravel()), "scores": _r(export_brain.scores(brain, looks.ravel()))})
    return {"brain": brain, "trip": trip}


def _feel_trip(rng):
    start, actions = _rule_start(rng), []
    while len(actions) < FEEL_STEPS:
        actions += [int(rng.choice(5, p=[0.15, 0.5, 0.1, 0.125, 0.125]))] * int(rng.integers(1, 26))
    env = _env(start["pos"], start["heading"], start["vel"], start["room"], start["boxes"], start["room"], "v2")
    env.steps = 0
    looks = [env.step(a)[0] for a in actions[:FEEL_STEPS]]
    return {"start": start, "actions": actions[:FEEL_STEPS], "bump": [int(look[15]) for look in looks], "stuck": _r([look[16] for look in looks])}


def rule_cases():
    """Random starts through all 5 moves, random little brains, and random trips that feel bumps and being stuck, for Godot to match."""
    rng = np.random.default_rng(RULES_SEED)
    moves = []
    for _ in range(RULE_STARTS):
        start, after = _rule_start(rng), []
        for k in range(5):
            env = _env(start["pos"], start["heading"], start["vel"], start["room"], start["boxes"], start["room"])
            env.steps = 0
            env.step(k)
            after.append({"pos": _r(env.pos), "heading": float(_r(env.heading)), "vel": _r(env.vel)})
        moves.append({"start": start, "after": after})
    return {"moves": moves, "brains": [_rule_brain(rng) for _ in range(RULE_BRAINS)], "feels": [_feel_trip(rng) for _ in range(FEEL_TRIPS)]}


def build():
    layout = room_layout()
    return {"bump_min_speed_change": E.BUMP_MIN_SPEED_CHANGE, "bump_rule": BUMP_RULE, "bump_contacts": BUMP_CONTACTS, "stuck_window": E.STUCK_WINDOW, "stuck_move": E.STUCK_MOVE, "stuck_looks": E.STUCK_LOOKS, "stuck_rule": STUCK_RULE, "stuck_table": [min(n / E.STUCK_LOOKS, 1.0) for n in range(E.STUCK_LOOKS + 2)], "stuck_trip": _stuck_trip(), "stack": _stack(), "layout": layout, "cases": _cases(), "rollouts": _rollouts(layout), "random": _random_obs(), "moves": _moves(layout), "rooms": _rooms(), "los": _los_cases()}


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(build(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT)
    LIDAR_OUT.write_text(json.dumps(lidar_cases(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", LIDAR_OUT)
    RULES_OUT.write_text(json.dumps(rule_cases(), separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("wrote", RULES_OUT)
