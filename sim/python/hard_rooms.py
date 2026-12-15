"""Finds the exam-style rooms that are hard because a box sits near the straight start-to-nest line."""
import itertools
import json
import math

import numpy as np

import belfy_env as E
from belfy_env import BlankRoomEnv
from lessons import LESSONS

LINE_NEAR = 0.3
DESIGN_SEEDS = range(10_000, 100_000)
TRAINING_SEEDS = range(100_000, 2**31)


def exam_env():
    """The room maker gate.py exam() uses for the gentle_flying lesson."""
    lesson = next(les for les in LESSONS if les.name == "gentle_flying")
    return BlankRoomEnv(n_boxes=lesson.n_boxes, room_sizes=lesson.env_kwargs.get("room_sizes", False))


def _box_gap(a, b):
    """True shortest distance between two rectangles."""
    dx = max(0, a[0] - b[2], b[0] - a[2])
    dy = max(0, a[1] - b[3], b[1] - a[3])
    return math.hypot(dx, dy)


def _crosses(p, q, box):
    """Whether the segment p to q touches the rectangle."""
    d = q - p
    t0, t1 = 0.0, 1.0
    for a in (0, 1):
        lo, hi = box[a], box[a + 2]
        if d[a] == 0:
            if not lo <= p[a] <= hi:
                return False
        else:
            ta, tb = sorted(((lo - p[a]) / d[a], (hi - p[a]) / d[a]))
            t0, t1 = max(t0, ta), min(t1, tb)
    return t0 <= t1


def _point_to_box(p, box):
    """Distance from a point to a rectangle."""
    return math.hypot(max(box[0] - p[0], 0, p[0] - box[2]), max(box[1] - p[1], 0, p[1] - box[3]))


def _point_to_segment(c, p, q):
    """Distance from a point to the segment p to q."""
    d = q - p
    t = np.clip(np.dot(c - p, d) / (np.dot(d, d) or 1.0), 0, 1)
    return float(np.linalg.norm(c - (p + t * d)))


def _segment_to_box(p, q, box):
    """Exact distance from the segment p to q to a rectangle."""
    if _crosses(p, q, box):
        return 0.0
    corners = [(box[i], box[j]) for i in (0, 2) for j in (1, 3)]
    return min(_point_to_box(p, box), _point_to_box(q, box), *(_point_to_segment(np.array(c), p, q) for c in corners))


def room_squeeze(start, nest, boxes, room):
    """Sorted box-to-box and box-to-wall gaps in meters, and the smallest box distance to the start-to-nest segment (inf with no boxes)."""
    walls = [g for b in boxes for g in (b[0], room[0] - b[2], b[1], room[1] - b[3])]
    pairs = [_box_gap(a, b) for a, b in itertools.combinations(boxes, 2)]
    line = min((_segment_to_box(start, nest, b) for b in boxes), default=math.inf)
    return sorted(walls + pairs), line


def is_hard(start, nest, boxes, room):
    """A box within 0.3 m (<=) of the straight start-to-nest line."""
    return room_squeeze(start, nest, boxes, room)[1] <= LINE_NEAR


def seeds(pool, count=None):
    """The hard seeds of a pool in order (the first count if given); the pool must sit inside DESIGN_SEEDS or TRAINING_SEEDS."""
    if not any(pool.start in r and pool.stop - 1 in r for r in (DESIGN_SEEDS, TRAINING_SEEDS)):
        raise ValueError("pool must lie wholly inside DESIGN_SEEDS or TRAINING_SEEDS")
    env, picks = exam_env(), []
    for s in pool:
        if count is not None and len(picks) >= count:
            break
        env.reset(seed=s)
        if is_hard(env.pos, env.goal, env.boxes, env.room):
            picks.append(s)
    return picks


if __name__ == "__main__":
    hard = seeds(range(20000, 21000))
    print(json.dumps(hard))
    print(f"{len(hard)} hard seeds out of 1000, RADIUS {E.RADIUS}")
