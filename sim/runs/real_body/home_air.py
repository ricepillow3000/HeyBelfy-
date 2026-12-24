"""The air in a real home: it turns slowly, never goes through a wall or tall furniture, and moves through open doors.
Think of a height map that is 0 at every wall and tall box. The wind across any line is the difference between the heights at its two ends.
So a room gets as much air as it loses, and a door as narrow as she is hardly pushes her.
The speeds match 9,640 readings in 6 homes only when each home's average is drawn from 0 to 14.4 cm/s. At a fixed 5 cm/s this air is calmer than theirs.
WAVE_M and TURN_S are guesses. HOMES.md has the papers and how to plug this in."""
import math

import numpy as np

try:
    from numba import njit
except ImportError:
    def njit(**_):
        return lambda plain: plain

WAVES = 4
WAVE_M = 3, 8
TURN_S = 120, 600
STRENGTH = 0.85


def draw(rng):
    """One trip's air: 4 waves, each with its own way, width and pace."""
    way, wide = rng.uniform(-np.pi, np.pi, WAVES), 2 * np.pi / rng.uniform(*WAVE_M, WAVES)
    pace = 2 * np.pi / rng.uniform(*TURN_S, WAVES)
    return np.column_stack([wide * np.cos(way), wide * np.sin(way), pace, rng.uniform(-np.pi, np.pi, WAVES)])


@njit(cache=True)
def height(x, y, clock, waves, room, boxes):
    crowd = 0.0
    for wall in (x, room[0] - x, y, room[1] - y):
        crowd += max(wall, 1e-4) ** -4
    for x0, y0, x1, y1 in boxes:
        crowd += max(max(x0 - x, x - x1, 0.0) ** 2 + max(y0 - y, y - y1, 0.0) ** 2, 1e-8) ** -2
    hills = 0.0
    for kx, ky, pace, start in waves:
        hills += math.cos(kx * x + ky * y + pace * clock + start)
    return hills * crowd ** -0.25


@njit(cache=True)
def wind(x, y, r, clock, speed, waves, room, boxes):
    """The air something this wide feels, in m/s: r is half its width. speed is the home's average."""
    size, now = STRENGTH * speed / (2 * r), (clock, waves, room, boxes)
    return size * (height(x, y + r, *now) - height(x, y - r, *now)), size * (height(x - r, y, *now) - height(x + r, y, *now))
