"""Belfy floats around a 4m x 4m room and learns to reach her nest.
Level 1 is a blank room. Level 2 adds solid boxes, and 8 feelers let her sense them.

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
LEVEL2_BOXES = 3  # how many boxes the Level 2 room has
BOX_CLEARANCE = 0.4  # every box stays this far from her start and the nest
TOUCH = 1e-9  # float slack: sitting exactly on a box face is not an overlap
FEELER_RANGE = 2.0  # m, feelers can't see farther than this
FEELER_ANGLES = np.arange(8) * np.pi / 4  # body angles, 0 = straight ahead
ZONE_GAP = 0.3

IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)

GRID = np.linspace(0, ROOM, 81)  # 0.05 m steps, used to check she can reach the nest


def legal_points(gx, gy, boxes):
    """Which of these points can her center be at without touching a wall or box."""
    free = (gx >= RADIUS) & (gx <= ROOM - RADIUS) & (gy >= RADIUS) & (gy <= ROOM - RADIUS)
    for x0, y0, x1, y1 in boxes:
        gap = np.hypot(np.maximum(np.maximum(x0 - gx, gx - x1), 0), np.maximum(np.maximum(y0 - gy, gy - y1), 0))
        free &= gap >= RADIUS - TOUCH
    return free


def free_grid(boxes):
    """Grid points where her center can be without touching a wall or box."""
    gx, gy = np.meshgrid(GRID, GRID, indexing="ij")
    return legal_points(gx, gy, boxes)


def nest_reachable(start, goal, boxes):
    """Can a circle of her size slide from start to the nest without touching a wall or box?"""
    gx, gy = np.meshgrid(GRID, GRID, indexing="ij")
    free = free_grid(boxes)
    reached = np.zeros_like(free)
    i, j = (int(np.argmin(np.abs(GRID - c))) for c in start)
    if not free[i, j]:
        return False
    reached[i, j] = True
    target = free & (np.hypot(gx - goal[0], gy - goal[1]) < GOAL_RADIUS)
    while not (reached & target).any():
        grown = reached.copy()
        grown[1:] |= reached[:-1]
        grown[:-1] |= reached[1:]
        grown[:, 1:] |= reached[:, :-1]
        grown[:, :-1] |= reached[:, 1:]
        grown &= free
        if (grown == reached).all():
            return False
        reached = grown
    return True


_STEP = GRID[1] - GRID[0]
_MOVES = [(di, dj) for di in range(-2, 3) for dj in range(-2, 3)
          if (di, dj) != (0, 0) and np.gcd(abs(di), abs(dj)) == 1]


def path_distance_map(goal, boxes):
    """Shortest walking distance from every grid point to the nest, going around boxes. Reward only.
    A cell counts as free if she can legally stand within half a cell of it, so a passage she fits through is never lost between cells."""
    gx, gy = np.meshgrid(GRID, GRID, indexing="ij")
    free = np.zeros_like(gx, dtype=bool)
    for ox in np.linspace(-_STEP / 2, _STEP / 2, 11):
        for oy in np.linspace(-_STEP / 2, _STEP / 2, 11):
            free |= legal_points(gx + ox, gy + oy, boxes)
    d = np.where(free & (np.hypot(gx - goal[0], gy - goal[1]) < 2 * _STEP),
                 np.hypot(gx - goal[0], gy - goal[1]), np.inf)
    n = len(GRID)
    while True:
        new = d.copy()
        for di, dj in _MOVES:
            src_i = slice(max(-di, 0), n - max(di, 0))
            dst_i = slice(max(di, 0), n - max(-di, 0))
            src_j = slice(max(-dj, 0), n - max(dj, 0))
            dst_j = slice(max(dj, 0), n - max(-dj, 0))
            cand = d[src_i, src_j] + _STEP * np.hypot(di, dj)
            if abs(di) == 2 or abs(dj) == 2:
                hi, hj = di // 2 if abs(di) == 2 else 0, dj // 2 if abs(dj) == 2 else 0
                ok = np.roll(free, (hi, hj), (0, 1)) & np.roll(free, (di - hi, dj - hj), (0, 1))
                cand = np.where(ok[dst_i, dst_j], cand, np.inf)
            new[dst_i, dst_j] = np.minimum(new[dst_i, dst_j], np.where(free[dst_i, dst_j], cand, np.inf))
        if np.array_equal(new, d):
            return d
        d = new


class BlankRoomEnv(gym.Env):
    action_space = spaces.Discrete(5)
    observation_space = spaces.Box(-1.0, 1.0, shape=(21,), dtype=np.float32)

    def __init__(self, n_boxes=0, path_progress=False, zone_k=0.0, step_cost=0.01, hit_penalty=1.0):
        """The last four only shape the training reward (never what she senses): path_progress counts the walk
        around boxes as progress, zone_k charges for closing in fast on a wall or box, step_cost and hit_penalty."""
        super().__init__()
        self.n_boxes = n_boxes
        self.path_progress, self.zone_k, self.step_cost, self.hit_penalty = path_progress, zone_k, step_cost, hit_penalty
        self.boxes = np.zeros((0, 4))

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        rng = self.np_random
        self.pos = rng.uniform(0.5, ROOM - 0.5, size=2)
        self.goal = rng.uniform(0.5, ROOM - 0.5, size=2)
        self.boxes = self._place_boxes(rng)
        self.heading = rng.uniform(-np.pi, np.pi)
        self.vel = np.zeros(2)
        self.steps = 0
        if self.path_progress:
            self._dmap = path_distance_map(self.goal, self.boxes)
        return self._obs(), {}

    def _goal_distance(self):
        """How far she is from the nest for the progress reward: the walk around boxes, or the straight line."""
        straight = np.linalg.norm(self.goal - self.pos)
        if not self.path_progress:
            return straight
        i0 = int(np.clip(np.floor(self.pos[0] / _STEP), 0, len(GRID) - 2))
        j0 = int(np.clip(np.floor(self.pos[1] / _STEP), 0, len(GRID) - 2))
        best = np.inf
        for i in range(max(i0 - 1, 0), min(i0 + 3, len(GRID))):
            for j in range(max(j0 - 1, 0), min(j0 + 3, len(GRID))):
                if np.isfinite(self._dmap[i, j]):
                    best = min(best, self._dmap[i, j] + np.hypot(self.pos[0] - GRID[i], self.pos[1] - GRID[j]))
        return max(best, straight) if np.isfinite(best) else straight

    def _clearance(self):
        """Space between her skin and the nearest wall or box."""
        x, y = self.pos
        return min([x, ROOM - x, y, ROOM - y] + [self._gap(b, self.pos) for b in self.boxes]) - RADIUS

    def step(self, action):
        before = self._goal_distance()
        gap_before = self._clearance() if self.zone_k else 0.0
        prev = self.pos.copy()  # she was legal here

        if action == LEFT:
            self.heading += TURN_RATE * DT
        elif action == RIGHT:
            self.heading -= TURN_RATE * DT
        push = {FORWARD: THRUST, BACK: -THRUST}.get(int(action), 0.0)
        forward = np.array([np.cos(self.heading), np.sin(self.heading)])
        self.vel = self.vel + forward * push * DT - DRAG * self.vel * DT
        self.vel = self._cap(self.vel)
        self.pos = self.pos + self.vel * DT

        wall_hit = self._push_out_of_boxes()
        for axis in (0, 1):
            if self.pos[axis] < RADIUS or self.pos[axis] > ROOM - RADIUS:
                self.pos[axis] = np.clip(self.pos[axis], RADIUS, ROOM - RADIUS)
                self.vel[axis] = 0.0  # she stops against the wall
                wall_hit = True

        if self._overlaps_a_box():  # squeezed between a box and something else: stay put
            self.pos, self.vel, wall_hit = prev, np.zeros(2), True

        after = np.linalg.norm(self.goal - self.pos)
        reached = after < GOAL_RADIUS and np.linalg.norm(self.vel) < GENTLE_SPEED
        self.steps += 1

        reward = 2.0 * (before - self._goal_distance()) - self.step_cost
        if wall_hit:
            reward -= self.hit_penalty
        if self.zone_k:
            gap = max(self._clearance(), 0.0)
            if gap < ZONE_GAP:
                reward -= self.zone_k * max(gap_before - gap, 0.0) / DT * (1 - gap / ZONE_GAP)
        if reached:
            reward += 10.0
        info = {"wall_hit": wall_hit, "reached_goal": bool(reached)}
        return self._obs(), float(reward), bool(reached), self.steps >= MAX_STEPS, info

    def _place_boxes(self, rng):
        for _ in range(100):
            boxes = []
            for _ in range(self.n_boxes):
                for _ in range(100):
                    w, h = rng.uniform(0.4, 0.8, size=2)
                    x, y = rng.uniform(0, ROOM - w), rng.uniform(0, ROOM - h)
                    box = np.array([x, y, x + w, y + h])
                    if all(self._gap(box, p) >= BOX_CLEARANCE for p in (self.pos, self.goal)):
                        boxes.append(box)
                        break
                else:
                    raise RuntimeError("no room left for a box")
            boxes = np.array(boxes).reshape(-1, 4)
            if nest_reachable(self.pos, self.goal, boxes):
                return boxes
        raise RuntimeError("could not find a box layout that leaves the nest reachable")

    @staticmethod
    def _gap(box, p):
        return np.hypot(max(box[0] - p[0], 0, p[0] - box[2]), max(box[1] - p[1], 0, p[1] - box[3]))

    def _overlaps_a_box(self):
        return any(self._gap(b, self.pos) < RADIUS - TOUCH for b in self.boxes)

    def _push_out_of_boxes(self):
        hit = False
        for x0, y0, x1, y1 in self.boxes:
            lo, hi = np.array([x0, y0]), np.array([x1, y1])
            away = self.pos - np.clip(self.pos, lo, hi)
            dist = np.linalg.norm(away)
            if dist >= RADIUS - TOUCH:
                continue
            if dist > 0:  # center is outside the box: push straight away from the closest point
                normal = away / dist
                self.pos = self.pos + normal * (RADIUS - dist)
                self.vel = self.vel - min(self.vel @ normal, 0.0) * normal
            else:  # center is inside the box: leave by the shallowest side
                ways = np.concatenate([self.pos - lo, hi - self.pos]) + RADIUS  # left, bottom, right, top
                i = int(np.argmin(ways))
                axis = i % 2
                self.pos[axis] = lo[axis] - RADIUS if i < 2 else hi[axis] + RADIUS
                self.vel[axis] = 0.0
            hit = True
        return hit

    def _feelers(self):
        angles = self.heading + FEELER_ANGLES
        d = np.stack([np.cos(angles), np.sin(angles)], axis=1)
        d[np.abs(d) < 1e-12] = 1e-12  # keep the slab division finite
        dist = np.full(len(d), FEELER_RANGE)
        for lo, hi, inside in [((0, 0), (ROOM, ROOM), True)] + [(b[:2], b[2:], False) for b in self.boxes]:
            t1, t2 = (np.array(lo) - self.pos) / d, (np.array(hi) - self.pos) / d
            near = np.minimum(t1, t2).max(axis=1)
            far = np.maximum(t1, t2).min(axis=1)
            if inside:
                dist = np.minimum(dist, far)  # she is inside the room, so the wall is where the ray leaves
            else:
                dist = np.where((near <= far) & (far >= 0) & (near >= 0), np.minimum(dist, near), dist)
        return dist / FEELER_RANGE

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
            self._feelers(),
        ])
        return np.clip(obs, -1, 1).astype(np.float32)
