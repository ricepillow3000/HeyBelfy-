"""Level 1 gym: Belfy floats around a blank 4m x 4m room and learns to reach her nest.

SAFETY: the hard rules (speed cap, staying inside the walls) live in this file,
in plain code. The learned brain only picks an action. It can never turn them off.
"""
import gymnasium as gym
import numpy as np
from gymnasium import spaces

ROOM = 4.0  # meters, the room is a square from (0, 0) to (4, 4)
RADIUS = 0.15  # Belfy is a circle this big
MAX_SPEED = 0.5  # m/s, SAFETY: hard cap
DT = 0.1  # seconds per step
THRUST = 0.6  # m/s^2 pushed by her fins
DRAG = 1.0  # 1/s, air resistance: she glides and slowly stops
TURN_RATE = 2.0  # rad/s
GOAL_RADIUS = 0.25  # how close counts as "at the nest"
GENTLE_SPEED = 0.2  # and she must be slower than this (a soft landing)
MAX_STEPS = 400

IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)


class BlankRoomEnv(gym.Env):
    action_space = spaces.Discrete(5)
    observation_space = spaces.Box(-1.0, 1.0, shape=(13,), dtype=np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        rng = self.np_random
        self.pos = rng.uniform(0.5, ROOM - 0.5, size=2)
        self.goal = rng.uniform(0.5, ROOM - 0.5, size=2)
        self.heading = rng.uniform(-np.pi, np.pi)
        self.vel = np.zeros(2)
        self.steps = 0
        return self._obs(), {}

    def step(self, action):
        before = np.linalg.norm(self.goal - self.pos)

        if action == LEFT:
            self.heading += TURN_RATE * DT
        elif action == RIGHT:
            self.heading -= TURN_RATE * DT
        push = {FORWARD: THRUST, BACK: -THRUST}.get(int(action), 0.0)
        forward = np.array([np.cos(self.heading), np.sin(self.heading)])
        self.vel = self.vel + forward * push * DT - DRAG * self.vel * DT
        self.vel = self._cap(self.vel)
        self.pos = self.pos + self.vel * DT

        wall_hit = False
        for axis in (0, 1):
            if self.pos[axis] < RADIUS or self.pos[axis] > ROOM - RADIUS:
                self.pos[axis] = np.clip(self.pos[axis], RADIUS, ROOM - RADIUS)
                self.vel[axis] = 0.0  # she stops against the wall
                wall_hit = True

        after = np.linalg.norm(self.goal - self.pos)
        reached = after < GOAL_RADIUS and np.linalg.norm(self.vel) < GENTLE_SPEED
        self.steps += 1

        reward = 2.0 * (before - after) - 0.01
        if wall_hit:
            reward -= 1.0
        if reached:
            reward += 10.0
        info = {"wall_hit": wall_hit, "reached_goal": bool(reached)}
        return self._obs(), float(reward), bool(reached), self.steps >= MAX_STEPS, info

    @staticmethod
    def _cap(vel):
        speed = np.linalg.norm(vel)
        return vel * (MAX_SPEED / speed) if speed > MAX_SPEED else vel

    def _obs(self):
        c, s = np.cos(self.heading), np.sin(self.heading)

        def to_body(v):  # world vector -> (ahead, to her left)
            return np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c])

        x, y = self.pos
        walls = np.array([x, ROOM - x, y, ROOM - y]) / ROOM  # left, right, bottom, top
        to_goal = to_body(self.goal - self.pos)
        dist = np.linalg.norm(to_goal)  # unit direction stays clear up close
        obs = np.concatenate([
            self.pos / ROOM * 2 - 1,
            [s, c],
            to_body(self.vel) / MAX_SPEED,
            to_goal / dist if dist > 1e-9 else np.zeros(2),
            walls,
            [min(dist / ROOM, 1.0)],
        ])
        return np.clip(obs, -1, 1).astype(np.float32)
