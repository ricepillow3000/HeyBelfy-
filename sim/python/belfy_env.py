"""Belfy floats around a 4m x 4m room and learns to reach her nest.
Level 1 is a blank room. Level 2 adds solid boxes, and 8 feelers let her sense them.

SAFETY: the hard rules (speed cap, staying inside the walls) live in this file,
in plain code. The learned brain only picks an action. It can never turn them off.
"""
import os

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from belfy_reward import Events, Knobs, judge
from lidar import lidar

ROOM = 4.0  # meters, the room is a square from (0, 0) to (4, 4)
RADIUS = 0.30
STUCK_WINDOW = 20
STUCK_MOVE = 0.08
STUCK_LOOKS = 50
"""UNCONFIRMED until the balloon log (Pod 13 HB-201). Each look her stuck count goes up by 1 when her net move from STUCK_WINDOW looks ago (the trip start before that) is under STUCK_MOVE m, else back to 0; slot 16 reads min(count / STUCK_LOOKS, 1)."""
BUMP_MIN_SPEED_CHANGE = 0.05
"""m/s, UNCONFIRMED until the balloon log. Contacts are worked out from where she tried to go; her speed into a newly touched wall or box (along its normal) must reach this, the slowest hit her IMU can feel."""
MAX_SPEED = 0.3
BAR_SPEED = 0.5
DT = 0.1  # seconds per step
THRUST = 0.6  # m/s^2 pushed by her fins
DRAG = 1.0  # 1/s, air resistance: she glides and slowly stops
TURN_RATE = 2.0  # rad/s
GOAL_RADIUS = 0.25  # how close counts as "at the nest"
GENTLE_SPEED = 0.12
MAX_STEPS = 400
LEVEL2_BOXES = 3  # how many boxes the Level 2 room has
BOX_CLEARANCE = 0.4  # every box stays this far from her start and the nest
TOUCH = 1e-9  # float slack: sitting exactly on a box face is not an overlap
FEELER_RANGE = 2.0  # m, feelers can't see farther than this
SIGHT_RANGE = float(os.environ.get("SIGHT_RANGE", FEELER_RANGE))
V2_SLOTS = ["heading_sin", "heading_cos", "speed_ahead", "speed_left", "nest_ahead", "nest_left", "nest_distance",
            *[f"feeler_{k}" for k in range(8)], "bump", "stuck",
            "happy", "sad", "neutral", "no_face", "facing", "looking_away", "waving", "gone",
            "memory_sin", "memory_cos", "since_seen", "person_sin", "person_cos", "person_closeness"]
LOOK = {"v1": 21, "v2": len(V2_SLOTS)}
RESERVED = set(range(17, 25)) | {28, 29, 30}
MEMORY_SECONDS = 60.0
EXAM_SEEDS = range(1000, 1100)
VALIDATION_SEEDS = range(2000, 2200)
FEELER_ANGLES = np.arange(8) * np.pi / 4  # body angles, 0 = straight ahead
ZONE_GAP = 0.3
APART = 1.5
FLOOR_CELL = 0.25
REPEAT_RADIUS = 0.5

IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)
STILL = np.zeros(2)


def _axes(room):
    """The grid along each wall of a room, 0.05 m apart."""
    return [np.linspace(0, size, round(size / _STEP) + 1) for size in room]


def legal_points(gx, gy, boxes, room=(ROOM, ROOM)):
    """Which of these points can her center be at without touching a wall or box."""
    free = (gx >= RADIUS) & (gx <= room[0] - RADIUS) & (gy >= RADIUS) & (gy <= room[1] - RADIUS)
    for x0, y0, x1, y1 in boxes:
        near = np.nonzero((gx > x0 - RADIUS) & (gx < x1 + RADIUS) & (gy > y0 - RADIUS) & (gy < y1 + RADIUS))
        px, py = gx[near], gy[near]
        gap = np.hypot(np.maximum(np.maximum(x0 - px, px - x1), 0), np.maximum(np.maximum(y0 - py, py - y1), 0))
        free[near] &= gap >= RADIUS - TOUCH
    return free


def _gaps(boxes, p):
    """How far the point p is from each box (0 inside), all at once."""
    x0, y0, x1, y1 = boxes.T
    return np.hypot(np.maximum(np.maximum(x0 - p[0], p[0] - x1), 0), np.maximum(np.maximum(y0 - p[1], p[1] - y1), 0))


def free_grid(boxes, room=(ROOM, ROOM)):
    """Grid points where her center can be without touching a wall or box."""
    axes = _axes(room)
    gx, gy = np.meshgrid(*axes, indexing="ij")
    free = legal_points(gx, gy, [], room)
    for box in boxes:
        near = tuple(slice(*np.searchsorted(axis, (box[k] - RADIUS, box[k + 2] + RADIUS))) for k, axis in enumerate(axes))
        free[near] &= legal_points(gx[near], gy[near], [box], room)
    return free


def nest_reachable(start, goal, boxes, room=(ROOM, ROOM)):
    """Can a circle of her size slide from start to the nest without touching a wall or box?"""
    axes = _axes(room)
    gx, gy = np.meshgrid(*axes, indexing="ij")
    free = free_grid(boxes, room)
    reached = np.zeros_like(free)
    i, j = (int(np.argmin(np.abs(axis - c))) for axis, c in zip(axes, start))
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


_STEP = ROOM / 80
TILE = 40
_MOVES = [(di, dj) for di in range(-2, 3) for dj in range(-2, 3)
          if (di, dj) != (0, 0) and np.gcd(abs(di), abs(dj)) == 1]


def _clear(p, q, boxes, room=(ROOM, ROOM)):
    """Can her center slide from p to q without touching a wall or box, hugging at most one rounded box corner."""
    d, r = q - p, RADIUS - TOUCH
    boxes = np.asarray(boxes, dtype=float).reshape(-1, 4)
    corners = boxes[:, [[0, 1], [0, 3], [2, 1], [2, 3]]]
    t = np.clip(((corners - p[..., None, None, :]) * d[..., None, None, :]).sum(-1) / np.maximum((d * d).sum(-1), 1e-18)[..., None, None], 0, 1)
    near = np.linalg.norm(p[..., None, None, :] + t[..., None] * d[..., None, None, :] - corners, axis=-1)
    clip = near < r
    s = np.where(clip, RADIUS - near, 0).max((-2, -1), initial=0)
    ok = clip.sum((-2, -1)) <= 1
    ok &= (clip | (near >= r + s[..., None, None])).all((-2, -1))
    wall = (r + s)[..., None]
    room = np.asarray(room)
    ok &= ((p >= wall) & (p <= room - wall) & (q >= wall) & (q <= room - wall)).all(-1)
    for k, (x0, y0, x1, y1) in enumerate(boxes):
        e = (r + np.where(clip[..., k, :].any(-1), 0, s))[..., None]
        for lo, hi in ((np.array([x0, y0]) - e * [1, 0], np.array([x1, y1]) + e * [1, 0]), (np.array([x0, y0]) - e * [0, 1], np.array([x1, y1]) + e * [0, 1])):
            with np.errstate(divide="ignore", invalid="ignore"):
                t0, t1 = (lo - p) / d, (hi - p) / d
            inside = (p >= lo) & (p <= hi)
            tin = np.where(d == 0, np.where(inside, -np.inf, np.inf), np.minimum(t0, t1)).max(-1)
            tout = np.where(d == 0, np.where(inside, np.inf, -np.inf), np.maximum(t0, t1)).min(-1)
            ok &= np.maximum(tin, 0) > np.minimum(tout, 1)
    return ok


def _clear_many(p, q, boxes, valid, room=(ROOM, ROOM)):
    """_clear for many segments, only where valid: ones away from every box only need the wall test, the rest go tile by tile with just the boxes near that tile."""
    w, r, reach = RADIUS - TOUCH, RADIUS - TOUCH + 1e-6, 2 * RADIUS + 1e-6
    lo, hi = np.minimum(p, q), np.maximum(p, q)
    away = np.ones(valid.shape, bool)
    for x0, y0, x1, y1 in boxes:
        away &= (hi[..., 0] < x0 - r) | (lo[..., 0] > x1 + r) | (hi[..., 1] < y0 - r) | (lo[..., 1] > y1 + r)
    room = np.asarray(room)
    ok = away & valid & ((p >= w) & (p <= room - w) & (q >= w) & (q <= room - w)).all(-1)
    todo = np.argwhere(valid & ~away)
    tiles = np.unique(todo // TILE, axis=0, return_inverse=True)[1].ravel()
    for k in range(tiles.max(initial=-1) + 1):
        at = tuple(todo[tiles == k].T)
        near = (boxes[:, :2] <= hi[at].max(0) + reach).all(1) & (boxes[:, 2:] >= lo[at].min(0) - reach).all(1)
        ok[at] = _clear(p[at], q[at], boxes[near], room)
    return ok


def _cell_reps(boxes, room=(ROOM, ROOM)):
    """For every grid cell, the candidate crossing point in its square nearest its middle that she can stand on."""
    h = _STEP / 2
    (ax, ay), (nx, ny) = _axes(room), (round(size / _STEP) + 1 for size in room)
    xs = np.concatenate([ax - h, ax + h, [RADIUS, room[0] - RADIUS], boxes[:, 0] - RADIUS, boxes[:, 2] + RADIUS])
    ys = np.concatenate([ay - h, ay + h, [RADIUS, room[1] - RADIUS], boxes[:, 1] - RADIUS, boxes[:, 3] + RADIUS])
    cs = boxes[:, [[0, 1], [0, 3], [2, 1], [2, 3]]].reshape(-1, 2)
    gx, gy = np.meshgrid(ax, ay, indexing="ij")
    pts = [np.stack([a.ravel(), b.ravel()], -1) for a, b in (np.meshgrid(xs, ys), (gx, gy))]
    for k, lines in enumerate((xs, ys)):
        off2 = RADIUS ** 2 - (lines[:, None] - cs[:, k]) ** 2
        hit = off2 > -1e-12
        for sign in (-1, 1):
            p = np.empty((hit.sum(), 2))
            p[:, k] = np.broadcast_to(lines[:, None], off2.shape)[hit]
            p[:, 1 - k] = (cs[:, 1 - k] + sign * np.sqrt(np.maximum(off2, 0)))[hit]
            pts.append(p)
    a, b = np.triu_indices(len(cs), 1)
    mid, gap = (cs[a] + cs[b]) / 2, cs[b] - cs[a]
    dist = np.hypot(gap[:, 0], gap[:, 1])
    ok = (dist > 0) & (dist <= 2 * RADIUS)
    arm = np.sqrt(np.maximum(RADIUS ** 2 - (dist / 2) ** 2, 0)) / np.where(ok, dist, 1)
    for sign in (-1, 1):
        pts.append((mid + sign * arm[:, None] * gap[:, ::-1] * [-1, 1])[ok])
    pts = np.concatenate(pts)
    pts = pts[legal_points(pts[:, 0], pts[:, 1], boxes, room)]
    i0, j0 = np.rint(pts[:, 0] / _STEP).astype(int), np.rint(pts[:, 1] / _STEP).astype(int)
    cell, src = [], []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = i0 + di, j0 + dj
            inside = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
            i, j = np.clip(i, 0, nx - 1), np.clip(j, 0, ny - 1)
            inside &= (np.abs(pts[:, 0] - ax[i]) <= h + 1e-9) & (np.abs(pts[:, 1] - ay[j]) <= h + 1e-9)
            cell.append((i * ny + j)[inside])
            src.append(np.flatnonzero(inside))
    cell, src = np.concatenate(cell), np.concatenate(src)
    away = np.hypot(pts[src, 0] - gx.ravel()[cell], pts[src, 1] - gy.ravel()[cell])
    best = np.full(nx * ny, np.inf)
    np.minimum.at(best, cell, away)
    rep = np.stack([gx.ravel(), gy.ravel()], -1)
    win = away == best[cell]
    rep[cell[win]] = pts[src[win]]
    return rep.reshape(nx, ny, 2), (best < np.inf).reshape(nx, ny)


def path_distance_map(goal, boxes, room=(ROOM, ROOM)):
    """Walking distance from every grid cell to the nest around boxes, for the reward only. Returns (distances, spots). It can read a few mm short at rounded corners."""
    boxes = np.asarray(boxes, dtype=float).reshape(-1, 4)
    rep, free = _cell_reps(boxes, room)
    nx, ny = free.shape
    to_goal = np.hypot(*(rep - goal).transpose(2, 0, 1))
    near = free & (to_goal < 2 * _STEP)
    d = np.full((nx, ny), np.inf)
    d[near] = np.where(_clear(rep[near], np.asarray(goal, dtype=float), boxes, room), to_goal[near], np.inf)
    links = []
    for di, dj in _MOVES:
        src = (slice(max(-di, 0), nx - max(di, 0)), slice(max(-dj, 0), ny - max(dj, 0)))
        dst = (slice(max(di, 0), nx - max(-di, 0)), slice(max(dj, 0), ny - max(-dj, 0)))
        step = np.hypot(*(rep[dst] - rep[src]).transpose(2, 0, 1))
        links.append((src, dst, np.where(_clear_many(rep[src], rep[dst], boxes, free[src] & free[dst], room), step, np.inf)))
    while True:
        before = d.copy()
        for src, dst, cost in links:
            np.minimum(d[dst], d[src] + cost, out=d[dst])
        if np.array_equal(before, d):
            return d, rep


def room_scale(room):
    """How far across a room is next to the 4 x 4 m one: its diagonal over that square's diagonal."""
    return np.hypot(*room) / np.hypot(ROOM, ROOM)


def _blocked(pos, goal, boxes):
    """True when a box crosses the straight line from her centre to the nest centre. goal may be many points at once."""
    d = goal - pos
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)[..., None, :]
    t1, t2 = (boxes[:, :2] - pos) / d, (boxes[:, 2:] - pos) / d
    near = np.minimum(t1, t2).max(axis=-1)
    far = np.maximum(t1, t2).min(axis=-1)
    return ((near <= far) & (far >= 0) & (near <= 1)).any(axis=-1)


def _sees(pos, point, boxes, reach):
    return bool(np.linalg.norm(point - pos) <= reach) and not _blocked(pos, point, boxes)


def next_stuck(count, moved):
    return count + 1 if moved < STUCK_MOVE else 0


def _person_slots(sin, cos, meters):
    """Person bearing and closeness; all zeros means gone, and gone is closeness 0, not 1."""
    if not (sin or cos):
        return [0.0, 0.0, 0.0]
    return [sin, cos, 1.0 - min(meters / FEELER_RANGE, 1.0)]


class BlankRoomEnv(gym.Env):
    action_space = spaces.Discrete(5)
    observation_space = spaces.Box(-1.0, 1.0, shape=(LOOK["v1"],), dtype=np.float32)
    sight = SIGHT_RANGE

    def __init__(self, n_boxes=0, path_progress=False, zone_k=0.0, step_cost=0.01, hit_penalty=1.0, room_sizes=False, senses="v1", held_out=False, homes=None, feel_soft=False,
                 see_floor=False, repeat_hits=False):
        """The four after n_boxes only shape the training reward (never what she senses): path_progress counts the walk
        around boxes as progress, zone_k charges for closing in fast on a wall or box, step_cost and hit_penalty.
        The reward itself is the table in belfy_reward.py. Two rows there are off unless turned on here: see_floor pays
        a little for each square meter of floor she sees for the first time in a trip, and repeat_hits makes a hard hit
        within REPEAT_RADIUS of an earlier hard hit in the same trip cost one more hit_penalty for each earlier one.
        room_sizes picks a new room size each reset: 3 to 6 m wide, 3 to 5 m deep, with more boxes in bigger rooms.
        senses "v2" gives her what a real robot could sense: no x, y and no wall numbers, 31 numbers a look (see V2_SLOTS).
        held_out=True lets reset use the exam and validation rooms (EXAM_SEEDS, VALIDATION_SEEDS), which training must never see.
        homes is a list of layouts {"seed", "size", "boxes", "nest"}: each reset picks one and starts her on a random
        cell at least APART meters of walking from the nest. A layout keeps its path map under "map", built once, and may
        say which boxes are soft under "soft", or under "wider" how many meters more than RADIUS she needs on each side to start there. feel_soft=True adds one last number a look: her last touch was soft (1), hard (-1) or none yet (0)."""
        super().__init__()
        self.held_out = held_out
        self.homes = homes
        self.senses, self.feel_soft = senses, feel_soft
        self.observation_space = spaces.Box(-1.0, 1.0, shape=(LOOK[senses] + feel_soft,), dtype=np.float32)
        self.n_boxes = n_boxes
        self.room_sizes = room_sizes
        self.room = np.array([ROOM, ROOM])
        self.max_steps = MAX_STEPS
        self.path_progress, self.knobs = path_progress, Knobs(step_cost, hit_penalty, zone_k)
        self.see_floor, self.repeat_hits, self._hard_hits = see_floor, repeat_hits, []
        self.boxes, self.soft = np.zeros((0, 4)), np.zeros(0, bool)
        self._last = None
        self.nest_seen_at, self.nest_since = None, 0.0
        self.bump, self.in_contact, self.touch = 0.0, set(), 0.0
        self.box_vel, self.hit_speed = np.zeros((0, 2)), 0.0
        self.stuck, self._trail = 0, []
        self.person = (0.0, 0.0, 0.0)

    def reset(self, seed=None, options=None):
        self._refuse_held_out(seed)
        super().reset(seed=seed)
        rng = self.np_random
        if self.homes:
            self._enter_home(rng)
        else:
            if self.room_sizes:
                self.room = np.array([rng.integers(60, 121), rng.integers(60, 101)]) / 20
            self.pos = rng.uniform(0.5, self.room - 0.5, size=2)
            self.goal = rng.uniform(0.5, self.room - 0.5, size=2)
            self.boxes = self._place_boxes(rng)
            self.soft = np.zeros(len(self.boxes), bool)
        self.heading = rng.uniform(-np.pi, np.pi)
        self.vel = np.zeros(2)
        self.steps = 0
        self.bump, self.in_contact, self.touch = 0.0, set(), 0.0
        self.box_vel, self.hit_speed = np.zeros((0, 2)), 0.0
        self.stuck, self._trail = 0, [self.pos.copy()]
        self._last = None
        self.nest_seen_at, self.nest_since = None, 0.0
        self.max_steps = round(MAX_STEPS * BAR_SPEED / MAX_SPEED * room_scale(self.room))
        if self.path_progress and not self.homes:
            self._dmap = path_distance_map(self.goal, self.boxes, self.room)
        self._remember_nest()
        self._hard_hits = []
        if self.see_floor:
            gx, gy = np.meshgrid(*(np.arange(FLOOR_CELL / 2, size, FLOOR_CELL) for size in self.room), indexing="ij")
            free = legal_points(gx, gy, self.boxes, self.room)
            self._floor, self._unseen = np.stack([gx[free], gy[free]], -1), np.ones(free.sum(), bool)
            self._new_floor()
        return self._obs(), {}

    def _refuse_held_out(self, seed):
        """Training never sees an exam or validation room, by seed or by home."""
        if not self.held_out and (seed in EXAM_SEEDS or seed in VALIDATION_SEEDS):
            raise ValueError(f"seed {seed} is a held out room (exam {EXAM_SEEDS.start}-{EXAM_SEEDS.stop - 1}, validation {VALIDATION_SEEDS.start}-{VALIDATION_SEEDS.stop - 1}): training must never see it")

    def _enter_home(self, rng):
        """Pick a home and start her on a random reachable cell, APART or more of walking from its nest."""
        home = self.homes[rng.integers(len(self.homes))]
        self._refuse_held_out(home["seed"])
        room, goal = np.array(home["size"], dtype=float), np.array(home["nest"], dtype=float)
        boxes = np.asarray(home["boxes"], dtype=float).reshape(-1, 4)
        if "map" not in home:
            home["map"] = path_distance_map(goal, boxes + home.get("wider", 0.0) * np.array([-1, -1, 1, 1]), room)
        d, rep = home["map"]
        cells = np.argwhere(np.isfinite(d) & (d >= APART))
        if not len(cells):
            raise ValueError(f"home {home['seed']} has no spot {APART} m of walking from its nest")
        self.room, self.goal, self.boxes, self._dmap = room, goal, boxes, home["map"]
        self.soft = np.asarray(home.get("soft", np.zeros(len(boxes))), bool)
        self.pos = rep[tuple(cells[rng.integers(len(cells))])].copy()

    def _goal_distance(self):
        """How far she is from the nest for the progress reward: the walk around boxes, or the straight line."""
        straight = np.linalg.norm(self.goal - self.pos)
        if not self.path_progress:
            return straight
        nx, ny = self._dmap[0].shape
        i0 = int(np.clip(np.floor(self.pos[0] / _STEP), 0, nx - 2))
        j0 = int(np.clip(np.floor(self.pos[1] / _STEP), 0, ny - 2))
        d, rep = (a[max(i0 - 1, 0):i0 + 3, max(j0 - 1, 0):j0 + 3].reshape(-1, *a.shape[2:]) for a in self._dmap)
        near = np.isfinite(d)
        reps = rep[near]
        gap = np.hypot(*(reps - self.pos).T)
        x0, y0, x1, y1 = self.boxes.T
        away = np.hypot(np.maximum(np.maximum(x0 - self.pos[0], self.pos[0] - x1), 0), np.maximum(np.maximum(y0 - self.pos[1], self.pos[1] - y1), 0))
        reach = gap.max(initial=0) + 2 * RADIUS + 1e-6
        ok = _clear(self.pos, reps, self.boxes[away <= reach], self.room)
        near[near] = ok
        best = (d[near] + gap[ok]).min(initial=np.inf)
        return max(best, straight) if np.isfinite(best) else straight

    def _clearance(self):
        """Space between her skin and the nearest wall or box."""
        x, y = self.pos
        return min([x, self.room[0] - x, y, self.room[1] - y] + (_gaps(self.boxes, self.pos).tolist() if len(self.boxes) else [])) - RADIUS

    def _distance_key(self):
        return self.pos.tobytes(), self.goal.tobytes(), self.boxes.tobytes(), self.room.tobytes(), self.path_progress, id(getattr(self, "_dmap", None))

    def _new_floor(self):
        """Square meters of floor she sees for the first time this trip, from where she is now."""
        seen = self._unseen & (np.hypot(*(self._floor - self.pos).T) <= self.sight)
        seen[seen] = ~_blocked(self.pos, self._floor[seen], self.boxes)
        self._unseen &= ~seen
        return seen.sum() * FLOOR_CELL ** 2

    def _repeats(self, hard):
        """Remembers this hard hit and gives how many earlier hard hits this trip were within REPEAT_RADIUS of it."""
        if not (hard and self.repeat_hits):
            return 0
        near = sum(np.linalg.norm(self.pos - spot) < REPEAT_RADIUS for spot in self._hard_hits)
        self._hard_hits.append(self.pos.copy())
        return int(near)

    def step(self, action):
        here = self._distance_key()
        before = self._last[1] if self._last and self._last[0] == here else self._goal_distance()
        gap_before = self._clearance() if self.knobs.zone_k else 0.0
        was = self.vel.copy()
        prev = self.pos.copy()  # she was legal here

        if action == LEFT:
            self.heading += TURN_RATE * DT
        elif action == RIGHT:
            self.heading -= TURN_RATE * DT
        push = {FORWARD: THRUST, BACK: -THRUST}.get(int(action), 0.0)
        forward = np.array([np.cos(self.heading), np.sin(self.heading)])
        self.vel = self.vel + forward * push * DT - DRAG * self.vel * DT
        self.vel = self._cap(self.vel)
        moving = self.vel.copy()
        self.pos = self.pos + self.vel * DT
        contacts = self._contacts(self.pos)

        wall_hit = self._push_out_of_boxes()
        for axis in (0, 1):
            if self.pos[axis] < RADIUS or self.pos[axis] > self.room[axis] - RADIUS:
                self.pos[axis] = np.clip(self.pos[axis], RADIUS, self.room[axis] - RADIUS)
                self.vel[axis] = 0.0  # she stops against the wall
                wall_hit = True

        if self._overlaps_a_box():  # squeezed between a box and something else: stay put
            self.pos, self.vel, wall_hit = prev, np.zeros(2), True
        self._trail = (self._trail or [prev])[-STUCK_WINDOW:] + [self.pos.copy()]
        self.stuck = next_stuck(self.stuck, np.linalg.norm(self.pos - self._trail[0]))

        after = np.linalg.norm(self.goal - self.pos)
        reached = after < GOAL_RADIUS and np.linalg.norm(self.vel) < GENTLE_SPEED
        new = contacts.keys() - self.in_contact
        closing = {k: -((moving - self._drift(k)) @ contacts[k]) for k in new}
        impact = max([0.0, *closing.values()])
        self.bump = float(bool(new) and impact >= BUMP_MIN_SPEED_CHANGE)
        if new:
            k = max(new, key=closing.get)
            self.touch = 1.0 if 4 <= k < 4 + len(self.soft) and self.soft[k - 4] else -1.0
        self.hit_speed = float(np.linalg.norm(was - self._drift(k))) if new else 0.0
        self.in_contact = set(contacts)
        self.steps += 1
        self._remember_nest()

        there = self._distance_key()
        distance = before if there == here else self._goal_distance()
        self._last = there, distance
        closed_in = nearness = 0.0
        if self.knobs.zone_k:
            gap = max(self._clearance(), 0.0)
            if gap < ZONE_GAP:
                closed_in, nearness = max(gap_before - gap, 0.0), 1 - gap / ZONE_GAP
        hard = wall_hit and bool(self.bump) and self.hit_speed > GENTLE_SPEED
        events = Events(DT, progress=before - distance, new_floor=self._new_floor() if self.see_floor else 0.0, closed_in=closed_in,
                        nearness=nearness, hit=wall_hit, hard=hard, repeats=self._repeats(hard), landed=bool(reached))
        reward, level, reason = judge(events, self.knobs)
        info = {"wall_hit": wall_hit, "reached_goal": bool(reached), "level": level, "reason": reason}
        return self._obs(), reward, bool(reached), self.steps >= self.max_steps, info

    def _place_boxes(self, rng):
        count = round(self.n_boxes * self.room.prod() / 16) if self.room_sizes else self.n_boxes
        for _ in range(100):
            boxes = []
            for _ in range(count):
                for _ in range(100):
                    w, h = rng.uniform(0.4, 0.8, size=2)
                    x, y = rng.uniform(0, self.room[0] - w), rng.uniform(0, self.room[1] - h)
                    box = np.array([x, y, x + w, y + h])
                    if all(self._gap(box, p) >= BOX_CLEARANCE for p in (self.pos, self.goal)):
                        boxes.append(box)
                        break
                else:
                    raise RuntimeError("no room left for a box")
            boxes = np.array(boxes).reshape(-1, 4)
            if nest_reachable(self.pos, self.goal, boxes, self.room):
                return boxes
        raise RuntimeError("could not find a box layout that leaves the nest reachable")

    @staticmethod
    def _gap(box, p):
        return np.hypot(max(box[0] - p[0], 0, p[0] - box[2]), max(box[1] - p[1], 0, p[1] - box[3]))

    def _contacts(self, pos):
        """The surfaces her skin touches or overlaps at pos, each with the direction from it to her: walls 0 to 3 (left, right, bottom, top), then boxes from 4."""
        x, y = pos
        walls = [(x, (1, 0)), (self.room[0] - x, (-1, 0)), (y, (0, 1)), (self.room[1] - y, (0, -1))]
        found = {i: np.array(n, dtype=float) for i, (gap, n) in enumerate(walls) if gap - RADIUS <= TOUCH}
        for i, (x0, y0, x1, y1) in enumerate(self.boxes):
            if self._gap((x0, y0, x1, y1), pos) - RADIUS > TOUCH:
                continue
            lo, hi = np.array([x0, y0]), np.array([x1, y1])
            away = pos - np.clip(pos, lo, hi)
            if away.any():
                found[4 + i] = away / np.linalg.norm(away)
            else:
                found[4 + i] = np.array([(-1, 0), (0, -1), (1, 0), (0, 1)][int(np.argmin(np.concatenate([pos - lo, hi - pos])))], dtype=float)
        return found

    def _drift(self, k):
        return self.box_vel[k - 4] if 4 <= k < 4 + len(self.box_vel) else STILL

    def _overlaps_a_box(self):
        return len(self.boxes) > 0 and bool((_gaps(self.boxes, self.pos) < RADIUS - TOUCH).any())

    def _push_out_of_boxes(self):
        if not len(self.boxes) or not (_gaps(self.boxes, self.pos) < RADIUS - TOUCH + 1e-9).any():
            return False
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
        return lidar(self.pos, self.heading, self.room, self.boxes, len(FEELER_ANGLES), FEELER_RANGE)

    def _remember_nest(self):
        """V2 only: note where the nest was when she last saw it, and how long ago."""
        if self.senses != "v2":
            return
        if _sees(self.pos, self.goal, self.boxes, self.sight):
            self.nest_seen_at, self.nest_since = self.goal.copy(), 0.0
        elif self.nest_seen_at is not None:
            self.nest_since += DT

    @staticmethod
    def _cap(vel):
        speed = np.linalg.norm(vel)
        return vel * (MAX_SPEED / speed) if speed > MAX_SPEED else vel

    def _obs(self):
        c, s = np.cos(self.heading), np.sin(self.heading)

        def to_body(v):  # world vector -> (ahead, to her left)
            return np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c])

        x, y = self.pos
        walls = np.array([x, self.room[0] - x, y, self.room[1] - y]) / self.room[[0, 0, 1, 1]]
        to_goal = to_body(self.goal - self.pos)
        dist = np.linalg.norm(to_goal)  # unit direction stays clear up close
        unit = to_goal / dist if dist > 1e-9 else np.zeros(2)
        if self.senses == "v2":
            seen = _sees(self.pos, self.goal, self.boxes, self.sight)
            nest = [*unit, min(dist / FEELER_RANGE, 1.0)] if seen else [0.0, 0.0, 1.0]
            remembered, since = (self.goal, 0.0) if seen else (self.nest_seen_at, self.nest_since)
            bearing, ago = [0.0, 0.0], 1.0
            if remembered is not None:
                ahead, left = to_body(remembered - self.pos)
                length = np.hypot(ahead, left)
                bearing = [left / length, ahead / length] if length > 1e-9 else bearing
                ago = min(since / MEMORY_SECONDS, 1.0)
            obs = np.concatenate([[s, c], to_body(self.vel) / MAX_SPEED, nest, self._feelers(), [self.bump, min(self.stuck / STUCK_LOOKS, 1.0)], np.zeros(8), bearing, [ago], _person_slots(*self.person)])
        else:
            obs = np.concatenate([
                self.pos / self.room * 2 - 1,
                [s, c],
                to_body(self.vel) / MAX_SPEED,
                unit,
                walls,
                [min(dist / self.room.max(), 1.0)],
                self._feelers(),
            ])
        if self.feel_soft:
            obs = np.append(obs, self.touch)
        return np.clip(obs, -1, 1).astype(np.float32)
