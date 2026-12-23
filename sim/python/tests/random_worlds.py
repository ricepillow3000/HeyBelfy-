import numpy as np

import belfy_env as E

FIRST = 10_000


def rngs(count):
    return ((seed, np.random.default_rng(seed)) for seed in range(FIRST, FIRST + count))


def random_room(rng):
    return np.array([rng.integers(60, 121), rng.integers(60, 101)]) / 20


def random_boxes(rng, room, most=8):
    boxes = []
    for _ in range(rng.integers(1, most + 1)):
        size = rng.uniform(0.05, 1.2, 2)
        low = rng.uniform(0, room - size)
        if boxes and rng.random() < 0.5:
            x0, y0, x1, y1 = boxes[rng.integers(len(boxes))]
            gap = rng.uniform(0, 2.5 * E.RADIUS)
            low = [np.array([x1 + gap, low[1]]), np.array([low[0], y1 + gap])][rng.integers(2)]
        low = np.clip(low, 0, room - size)
        boxes.append([*low, *(low + size)])
    return np.array(boxes)


def gap_to(boxes, p):
    x0, y0, x1, y1 = np.reshape(boxes, (-1, 4)).T
    return np.hypot(np.maximum(np.maximum(x0 - p[0], p[0] - x1), 0), np.maximum(np.maximum(y0 - p[1], p[1] - y1), 0))


def random_spot(rng, room, boxes, radius=None):
    radius = radius or E.RADIUS
    for _ in range(2000):
        p = rng.uniform(radius, room - radius)
        if (gap_to(boxes, p) >= radius).all():
            return p


def random_world(rng, most=8, **kwargs):
    env = E.BlankRoomEnv(**kwargs)
    env.reset(seed=FIRST)
    while True:
        env.room = random_room(rng)
        env.boxes = random_boxes(rng, env.room, most)
        env.pos, env.goal = random_spot(rng, env.room, env.boxes), random_spot(rng, env.room, env.boxes)
        if env.pos is not None and env.goal is not None:
            break
    env.soft = np.zeros(len(env.boxes), bool)
    env.heading, turn = rng.uniform(-np.pi, np.pi, 2)
    env.vel = rng.uniform(0, E.MAX_SPEED) * np.array([np.cos(turn), np.sin(turn)])
    env.max_steps, env._trail, env._last = 10 ** 9, [env.pos.copy()], None
    env.nest_seen_at, env.nest_since = None, 0.0
    env._remember_nest()
    return env


def tell(env):
    return f"room {env.room.tolist()} boxes {env.boxes.tolist()} pos {env.pos.tolist()} vel {env.vel.tolist()} heading {env.heading} nest {env.goal.tolist()}"
