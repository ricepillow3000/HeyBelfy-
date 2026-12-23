"""When should Belfy go to a person, and when should she give them space?

Each step the person has a true mood. Belfy only sees what her face reader says, which is sometimes wrong or "not sure".
Any visit restarts the wait, which is counted in looks, and coming over again before she is "ready" gets her turned away.
Run `python visit_env.py [table.json]` to train her visit brain, print how she does, and save the table.
"""
import json
import sys

import gymnasium as gym
import numpy as np
from gymnasium import spaces

import visit_q
from visit_q import BUCKETS, CHOICES, LABELS, MOODS

MOOD_ODDS = (0.1, 0.1, 0.25, 0.3, 0.25)
REWARDS = {
    "sad_alone": {"come_over": 2, "stay_near": 0, "give_space": -1, "wait_and_watch": 0},
    "called_her": {"come_over": 1, "stay_near": 0, "give_space": -1, "wait_and_watch": 0},
    "happy": {"come_over": 1, "stay_near": 0, "give_space": 0, "wait_and_watch": 0},
    "busy": {"come_over": -2, "stay_near": 0, "give_space": 1, "wait_and_watch": 0},
    "own_time": {"come_over": -2, "stay_near": 0, "give_space": 1, "wait_and_watch": 0},
}
TURNED_AWAY = -1
VISIT_COST = 0.1
GAP = BUCKETS.index("ready")
STEPS = 100
EVAL_SEED, EVAL_EPISODES = 1, 50


def level(mood, choice, too_soon):
    score = REWARDS[mood][choice]
    return min(score, TURNED_AWAY) if too_soon and choice == "come_over" else score


class VisitEnv(gym.Env):
    action_space = spaces.Discrete(len(CHOICES))
    observation_space = spaces.Tuple((spaces.Discrete(len(LABELS)), spaces.Discrete(len(BUCKETS))))

    def __init__(self, noise=0.1, unsure=0.1):
        self.noise, self.unsure = noise, unsure

    def _look(self):
        self.mood = int(self.np_random.choice(len(MOODS), p=MOOD_ODDS))
        roll = self.np_random.random()
        if roll < self.unsure:
            label = LABELS.index("not_sure")
        elif roll < self.unsure + self.noise:
            label = (self.mood + int(self.np_random.integers(1, len(MOODS)))) % len(MOODS)
        else:
            label = self.mood
        return (label, min(self.since, GAP)), {"mood": MOODS[self.mood]}

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.since, self.steps = GAP, 0
        return self._look()

    def step(self, action):
        choice = CHOICES[action]
        reward = level(MOODS[self.mood], choice, self.since < GAP)
        if choice == "come_over":
            reward -= VISIT_COST
            self.since = 0
        else:
            self.since += 1
        self.steps += 1
        obs, info = self._look()
        return obs, reward, False, self.steps >= STEPS, info


def evaluate(table, episodes=EVAL_EPISODES, seed=EVAL_SEED):
    env, rng = VisitEnv(), np.random.default_rng(seed)
    visits = steps = 0
    right, seen = dict.fromkeys(MOODS, 0), dict.fromkeys(MOODS, 0)
    env.reset(seed=seed)
    for _ in range(episodes):
        obs, info = env.reset()
        done = False
        while not done:
            action = visit_q.pick(table, obs, rng, epsilon=0.0)
            mood, too_soon = info["mood"], BUCKETS[obs[1]] != "ready"
            right[mood] += level(mood, CHOICES[action], too_soon) == max(level(mood, c, too_soon) for c in CHOICES)
            seen[mood] += 1
            visits += CHOICES[action] == "come_over"
            steps += 1
            obs, _, _, done, info = env.step(action)
    return {"visits": visits / steps, "right": {mood: right[mood] / seen[mood] for mood in MOODS}}


if __name__ == "__main__":
    brain = visit_q.new_table()
    curve = visit_q.train(brain, VisitEnv())
    tenths = np.array(curve).reshape(10, -1).mean(axis=1).round(2).tolist()
    print(json.dumps({"reward per episode, each tenth of training": tenths, **evaluate(brain)}, indent=1))
    if len(sys.argv) > 1:
        visit_q.save(brain, sys.argv[1])
