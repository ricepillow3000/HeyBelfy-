"""Belfy's visit brain: tabular Q-learning over (what she sees, how many looks since her last visit) -> choice.

numpy only, so a Raspberry Pi can load the saved JSON and keep learning from real reactions with pick and learn.
The update is Q[s,a] += rate * (r + discount * max Q[s'] - Q[s,a]), with no future added when the step truly ends.
A time limit is not an end: gymnasium reports it as truncated, and the future still counts there.
A step is one look at the person. Each bucket is an exact count of looks up to "ready", never a time, so the next bucket depends only on this one and her choice.
"""
import json
import os
from pathlib import Path

import numpy as np

MOODS = ("sad_alone", "called_her", "happy", "busy", "own_time")
LABELS = (*MOODS, "not_sure")
CHOICES = ("wait_and_watch", "give_space", "stay_near", "come_over")
BUCKETS = ("visited_last_look", "visited_2_looks_ago", "visited_3_looks_ago", "ready")
AXES = {"labels": LABELS, "buckets": BUCKETS, "choices": CHOICES}
SHAPE = tuple(len(names) for names in AXES.values())
NEVER_CURIOUS = {"busy": "come_over", "own_time": "come_over"}

DISCOUNT = 0.5
FADE = 0.995
EPSILON_START, EPSILON_FLOOR = 1.0, 0.1
RATE_START, RATE_FLOOR = 0.1, 0.005
EPISODES, TRAIN_SEED = 1000, 0


def new_table():
    return np.zeros(SHAPE)


def faded(start, floor, episode):
    return max(floor, start * FADE**episode)


def safe_to_try(obs):
    banned = NEVER_CURIOUS.get(LABELS[obs[0]])
    return [action for action, name in enumerate(CHOICES) if name != banned]


def pick(table, obs, rng, epsilon, safe=safe_to_try):
    if rng.random() < epsilon:
        return int(rng.choice(safe(obs)))
    row = table[obs]
    return int(rng.choice(np.flatnonzero(row == row.max())))


def choice(table, label, bucket, rng):
    return CHOICES[pick(table, (LABELS.index(label), BUCKETS.index(bucket)), rng, epsilon=0.0)]


def learn(table, obs, action, reward, next_obs, ended, rate=RATE_FLOOR, discount=DISCOUNT):
    cell = (*obs, action)
    target = reward if ended else reward + discount * table[next_obs].max()
    table[cell] += rate * (target - table[cell])


def train(table, env, episodes=EPISODES, seed=TRAIN_SEED, discount=DISCOUNT, safe=safe_to_try):
    rng = np.random.default_rng(seed)
    env.reset(seed=seed)
    curve = []
    for episode in range(episodes):
        obs, _ = env.reset()
        epsilon, rate = faded(EPSILON_START, EPSILON_FLOOR, episode), faded(RATE_START, RATE_FLOOR, episode)
        total, done = 0.0, False
        while not done:
            action = pick(table, obs, rng, epsilon, safe)
            next_obs, reward, ended, cut_short, _ = env.step(action)
            learn(table, obs, action, reward, next_obs, ended, rate, discount)
            obs, total, done = next_obs, total + reward, ended or cut_short
        curve.append(total)
    return curve


def save(table, path):
    if table.shape != SHAPE:
        raise ValueError(f"a visit table is {SHAPE}, not {table.shape}")
    path = Path(path)
    part = path.with_name(path.name + ".part")
    text = json.dumps({**{key: list(names) for key, names in AXES.items()}, "q": table.tolist()}, allow_nan=False)
    with open(part, "w", encoding="utf-8") as file:
        file.write(text)
        file.flush()
        os.fsync(file.fileno())
    os.replace(part, path)


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or any(data.get(key) != list(names) for key, names in AXES.items()):
            raise ValueError("it was made for a different visit brain")
        cells = np.array(data["q"], dtype=object)
        if cells.shape != SHAPE or any(type(cell) not in (int, float) for cell in cells.flat):
            raise ValueError(f"q must be {SHAPE} plain numbers")
        table = cells.astype(float)
        if not np.isfinite(table).all():
            raise ValueError("q has a number that is not finite")
    except (KeyError, TypeError, ValueError, OverflowError, RecursionError) as error:
        raise ValueError(f"{path} is not a visit table: {error}") from error
    return table
