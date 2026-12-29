import math
import os
import pathlib
import sys
from typing import NamedTuple

os.environ["OPENBLAS_NUM_THREADS"] = "1"
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "python"), str(HERE.parents[1] / "sim_to_real")]

import flight
import homes
import numpy as np
import sensor

SCORE_HOMES, PRACTICE_HOMES = range(45_000, 45_400), range(46_500, 47_100)
LEVELS, LAST_LEVEL_ROOMS = (7, 8, 9), (0, 1, 2, 1, 3)
SKIPPED_DRAWS, MISSED_MOVES = 11, 0.0008
LIGHT = flight.BODY + sensor.Chip._fields.index("light")
CHIP = [name for name in sensor.Chip._fields if name != "turned"]


class Lesson(NamedTuple):
    near_m: float
    facing_rad: float
    seconds: float


LESSONS = (Lesson(2.0, 0.5, 120), Lesson(2.5, 1.0, 180), Lesson(3.5, 2.0, 300), Lesson(5.0, np.pi, 450), Lesson(np.inf, np.pi, 600))
WHOLE_HOUSE = LESSONS[-1]


class Body(NamedTuple):
    drag: float
    turn: float
    spin_up_s: float
    top_speed: float
    air: float
    curve: float
    late_s: float
    fold: float
    light: float


W3 = Body(drag=(0.064, 0.113), turn=(0.14, 0.71), spin_up_s=(6.9, 16.0), top_speed=(0.03, 0.057), air=(0.0, 0.0),
          curve=(1.0, 2.0), late_s=(0.022, 0.122), fold=(0.5, 1.0), light=(1.0, 50.0))
EVEN_IN_LOG = ("turn", "light")


def draw_body(rng, ranges):
    return Body(**{name: float(np.exp(rng.uniform(*np.log(ends)))) if name in EVEN_IN_LOG else float(rng.uniform(*ends)) for name, ends in ranges._asdict().items()})


def push_settings(body):
    still, tip = flight.POWER ** body.curve, flight.FLAP_ARM_M * body.turn
    twist = (flight.flipper_push(still, tip, body.fold) - flight.flipper_push(-still, -tip, body.fold)) / 2
    return body.drag * body.top_speed / flight.flipper_push(still, body.top_speed, body.fold), body.turn / math.sqrt(twist)


class Town(NamedTuple):
    size: np.ndarray
    boxes: np.ndarray
    n_boxes: np.ndarray
    n_walls: np.ndarray
    rects: np.ndarray
    rect_room: np.ndarray
    doors: np.ndarray
    n_rooms: np.ndarray
    grid: np.ndarray
    way: np.ndarray
    first: np.ndarray


def with_narrow_doors(home, width):
    doors, walls = [], []
    for x0, y0, x1, y1 in home["doors"]:
        flat = x1 - x0 > y1 - y0
        cut = (max(x1 - x0, y1 - y0) - width) / 2
        a, b = cut * flat, cut * (not flat)
        doors.append([x0 + a, y0 + b, x1 - a, y1 - b])
        if cut > 1e-9:
            walls += [[x0, y0, x0 + a if flat else x1, y1 if flat else y0 + b], [x1 - a if flat else x0, y0 if flat else y1 - b, x1, y1]]
    return {**home, "doors": doors, "walls": home["walls"] + walls}


def padded(rows, fill=0.0):
    out = np.full((len(rows), max(map(len, rows)), *np.shape(rows[0])[1:]), fill, np.asarray(rows[0]).dtype)
    for k, row in enumerate(rows):
        out[k, :len(row)] = row
    return out


def build_town(seeds, door_widths):
    if not all(seed in SCORE_HOMES or seed in PRACTICE_HOMES for seed in seeds):
        raise SystemExit("pick homes from SCORE_HOMES or PRACTICE_HOMES")
    built = [with_narrow_doors(homes.make_home(seed, level), door_widths[(i + k) % len(door_widths)]) for i, seed in enumerate(seeds) for k, level in enumerate(LEVELS, i * len(LEVELS))]
    boxes = [homes.boxes(home) for home in built]
    rects = [np.array(home["rooms"], float) for home in built]
    names = [np.array(LAST_LEVEL_ROOMS if home["level"] == homes.THIRD else range(len(home["rooms"]))) for home in built]
    size, doors = np.array([home["size"] for home in built], float), [np.array(home["doors"], float) for home in built]
    grid, n_rooms = np.floor(size / flight.CELL + 1e-6).astype(np.int64), np.array([name.max() + 1 for name in names])
    first, ways, at = np.zeros((len(built), n_rooms.max()), np.int64), [], 0
    for h in range(len(built)):
        space = flight.free_space(*grid[h], size[h], boxes[h])
        for k in range(n_rooms[h]):
            way = flight.way_to(space, flight.spots_in_room(space, k, rects[h], names[h], doors[h], size[h], boxes[h]))
            ways.append(np.minimum(way * 1000, 65535).astype(np.uint16).ravel())
            first[h, k] = at
            at += way.size
    return Town(size, padded(boxes), np.array([len(b) for b in boxes]), np.array([len(home["walls"]) for home in built]), padded(rects), padded(names, -1), padded(doors), n_rooms, grid, np.concatenate(ways), first)


class Crew:
    def __init__(self, town, n, seed, ranges=W3, light_seed=2):
        self.town, self.ranges, self.rng = town, ranges, np.random.default_rng(seed)
        self.body_dice, self.light_dice = np.random.default_rng([seed, 9]), np.random.default_rng([seed, light_seed])
        self.home, self.been, self.ticks, self.whole, self.news, self.hits = (np.zeros(n, np.int64) for _ in range(6))
        self.now, self.drawn, self.draft = np.zeros((n, flight.STATE)), np.zeros((n, flight.BODY + len(CHIP))), np.zeros((n, 7))
        self.looks, self.shine = np.zeros((n, flight.LOOKS), np.float32), np.zeros((n, 4 + town.boxes.shape[1]))
        self.pay, self.over = np.zeros(n), np.zeros(n, bool)

    def begin(self, who, home, lesson):
        for e, h in zip(who, home):
            self.rng.random(SKIPPED_DRAWS)
            sway = (*self.rng.uniform(-np.pi, np.pi, 1), *self.rng.uniform(30, 120, 2), *self.rng.uniform(-np.pi, np.pi, 2))
            around = self.rng.choice((-1, 1)) * 2 * np.pi / np.exp(self.rng.uniform(*np.log((60, 300))))
            body = draw_body(self.body_dice, self.ranges)
            thrust, spin_top = push_settings(body)
            chip, n_walls = sensor.draw(self.light_dice), self.town.n_walls[h]
            shine = sensor.shines(self.light_dice, n_walls, self.town.n_boxes[h] - n_walls)
            self.drawn[e] = (thrust, body.drag, spin_top, body.spin_up_s, body.curve, body.late_s, MISSED_MOVES, body.fold, *(getattr(chip, name) for name in CHIP))
            self.draft[e] = (body.air, *sway, around)
            self.shine[e] = 0
            self.shine[e, :len(shine)] = shine
            self.home[e], self.ticks[e], self.whole[e] = h, 0, round(lesson.seconds / flight.TICK)
            self.been[e] = flight.enter(self.rng, self.town, h, lesson.near_m, lesson.facing_rad, self.now[e], self.drawn[e], self.draft[e], self.looks[e], self.shine[e])
            self.drawn[e, LIGHT] = body.light

    def step(self, moves):
        flight.fly(self.rng, self.town, self.home, np.asarray(moves, np.int64), self.now, self.drawn, self.draft, self.looks, self.been, self.ticks, self.whole, self.shine, self.pay, self.over, self.news, self.hits)

    def told(self):
        out = np.zeros((len(self.home), flight.TOLD), np.float32)
        flight.tell_all(self.town, self.home, self.been, self.now, self.drawn, self.draft, self.looks, self.ticks, self.whole, out)
        return out

    def door_note(self):
        out = np.zeros((len(self.home), flight.NOTE))
        flight.perfect_door_note(self.town, self.home, self.now, out)
        return out.astype(np.float32)
