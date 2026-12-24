"""Picks where the beam film's camera stands so she and the end of her beam are both easy to see. Plain numpy, no Blender. Nothing in the flight is ever moved.

plan() gives each shot the free spot in the home that sees her and the end of her beam the whole time, a little from the side so the beam looks long, with her face toward us.
Inside a shot the camera stands still, so everything that moves on screen is her. Two spots that are just as good give the first one, so Blender and the checker always pick the same. FREE is the part of the picture the words leave alone, as [left, top, right, bottom] from 0 to 1.
"""
import collections
import math

import numpy as np
from beam_story import HIGH, hit, spot_of, step_of, way_of
from plan_house import span

SENSOR = 36.0
FREE = {True: (0.04, 0.11, 0.96, 0.78), False: (0.05, 0.27, 0.95, 0.60)}
LENSES, HER_SIZE, MUST_SHOW = {True: (19, 48), False: (27, 85)}, {True: 0.20, False: 0.42}, {True: 1.3, False: 0.8}
SHOT, LOOKS, GRID, HEIGHTS, ELBOW = {True: 110, False: 75}, 7, 0.2, (1.0, 1.3, 1.65), 0.27
FAR_END, OPEN_AIR, SLIM, FRAMES_NEAR = 2.4, 1.5, 0.12, 0.9

View = collections.namedtuple("View", "shot eye aim lens")


def solids(home):
    """Every wall, window, person and piece of furniture as [x0, y0, low, x1, y1, high]."""
    boxes = [[x0, y0, *(low or [0]), x1, y1, high] for x0, y0, x1, y1, high, *low in home["shell"] + home.get("glass", [])]
    boxes += [[*p["rect"][:2], low, *p["rect"][2:], high] for p in home["furniture"] for low, high in [span(p)]]
    boxes += [[*p["rect"][:2], 0, *p["rect"][2:], 1.8] for p in home.get("people", [])]
    return np.array(boxes, float).reshape(-1, 6)


def clear(eyes, targets, boxes):
    """True where nothing stands between an eye and its target."""
    eyes, targets = np.broadcast_arrays(eyes, targets)
    way = targets - eyes
    way = np.where(np.abs(way) < 1e-9, 1e-9, way)[..., None, :]
    one, two = (boxes[:, :3] - eyes[..., None, :]) / way, (boxes[:, 3:] - eyes[..., None, :]) / way
    into, out = np.minimum(one, two).max(axis=-1), np.maximum(one, two).min(axis=-1)
    return ~((into < out) & (out > 0) & (into < 1)).any(axis=-1)


def her_and_end(flight, at):
    """Her middle, and where her nose beam ends at that moment. An empty beam only has to show its first OPEN_AIR meters."""
    x, y, turn = spot_of(flight, at)
    read = hit(flight.sensors[0], step_of(at))
    long = flight.radius + min(OPEN_AIR if read is None else read, FAR_END)
    return np.array([x, y, HIGH]), np.array([x + long * math.cos(turn), y + long * math.sin(turn), HIGH])


def basis(aim):
    """The way the camera looks, its right and its up, for each aim."""
    ahead = aim / np.linalg.norm(aim, axis=-1, keepdims=True)
    right = np.cross(ahead, (0, 0, 1))
    right /= np.linalg.norm(right, axis=-1, keepdims=True)
    return ahead, right, np.cross(right, ahead)


def shift(aspect):
    """How far the picture slides so the middle of its free part is where the camera looks. In picture widths, the way Blender counts it."""
    _, top, _, bottom = FREE[aspect > 1]
    return ((top + bottom) / 2 - 0.5) / aspect


def project(view, points, aspect):
    """Where points land in the picture, across and down from 0 to 1, and how many picture widths a meter is there."""
    ahead, right, up = basis(np.array(view.aim))
    off = points - np.array(view.eye)
    big = view.lens / SENSOR / (off @ ahead)
    return 0.5 + off @ right * big, 0.5 + (shift(aspect) - off @ up * big) * aspect, big


def free_spots(home, boxes):
    flat = [(x, y) for x0, y0, x1, y1 in home["rooms"] + home["doors"] for x in np.arange(x0 + ELBOW, x1 - ELBOW, GRID) for y in np.arange(y0 + ELBOW, y1 - ELBOW, GRID)]
    spots = np.array([(x, y, high) for x, y in flat for high in HEIGHTS])
    apart = np.maximum(np.maximum(boxes[:, :3] - spots[:, None], spots[:, None] - boxes[:, 3:]), 0)
    return spots[np.linalg.norm(apart, axis=2).min(axis=1, initial=9) >= ELBOW]


def in_beam(eyes, flight, at):
    """True for an eye that stands in one of her beams, where the light would fill the picture."""
    inside = np.zeros(len(eyes), bool)
    x, y, turn = spot_of(flight, at)
    for sensor in (s for s in flight.sensors if s.on):
        way, off = np.array(way_of(sensor, turn)), eyes - (x, y, HIGH)
        along = np.clip(off @ way, 0, flight.radius + (hit(sensor, step_of(at)) or sensor.reach_m))
        inside |= np.linalg.norm(off - along[:, None] * way, axis=1) < SLIM
    return inside


def film_one(home, flight, at, aspect, boxes, spots, last_way):
    looks = np.linspace(0, len(at) - 1, LOOKS).round().astype(int)
    her, end = (np.array(v) for v in zip(*(her_and_end(flight, at[k]) for k in looks)))
    beam = (end - her) / np.linalg.norm(end - her, axis=1, keepdims=True)
    middle = np.mean(her + 0.42 * (end - her), axis=0)
    aims = np.repeat((middle - spots)[:, None], LOOKS, axis=1)
    ahead, right, up = basis(aims)
    left, top, far_right, bottom = FREE[aspect > 1]
    half = (far_right - left) / 2, (bottom - top) / 2 / aspect

    def place(point):
        off = point - spots[:, None]
        far = np.einsum("ijk,ijk->ij", off, ahead)
        return far, np.einsum("ijk,ijk->ij", off, right) / np.maximum(far, 1e-3), np.einsum("ijk,ijk->ij", off, up) / np.maximum(far, 1e-3)
    far, x, y = place(her)
    end_far, end_x, end_y = place(end)
    beam_far, beam_x, beam_y = place(her + beam * np.minimum(np.linalg.norm(end - her, axis=1), flight.radius + MUST_SHOW[aspect > 1])[:, None])
    size = 1.1 * flight.radius / np.maximum(far, 0.1)
    need = np.maximum(np.maximum((np.abs(x) + size) / half[0], (np.abs(y) + size) / half[1]), np.maximum(np.abs(beam_x) / half[0], np.abs(beam_y) / half[1])).max(axis=1)
    shortest, longest = LENSES[aspect > 1]
    lens = np.minimum(SENSOR / need, longest)
    fits = (lens >= shortest) & (far.min(axis=1) > flight.radius + 0.5) & (beam_far.min(axis=1) > 0.4)
    lens = np.maximum(lens, shortest)
    end_shows = ((end_far > 0.3) & (np.maximum(np.abs(end_x), np.abs(end_y) * aspect) * lens[:, None] / SENSOR < 0.48)).mean(axis=1)
    toward = (spots[:, None] - her) / np.linalg.norm(spots[:, None] - her, axis=2, keepdims=True)
    face = np.degrees(np.arccos(np.clip(np.einsum("ijk,jk->ij", toward, beam), -1, 1)))
    pretty = np.clip(1 - np.maximum(np.maximum(25 - face, face - 75), 0) / 45, 0, 1).mean(axis=1)
    big = 2 * flight.radius / far.mean(axis=1) * lens / SENSOR / HER_SIZE[aspect > 1]
    points_now = 6 * pretty - 8 * (face > 105).mean(axis=1) + 3 * end_shows - 1.5 * (shortest * 1.25 > lens) + 6 * np.minimum(big, 1) - 1.5 * np.maximum(big - 1.4, 0) - 20 * ~fits
    way = middle - spots
    if last_way is not None:
        same = np.abs((np.arctan2(way[:, 1], way[:, 0]) - last_way + math.pi) % math.tau - math.pi) < math.radians(35)
        points_now = points_now - 1.5 * same
    tried = np.argsort(-points_now.round(6), kind="stable")[:2500]
    eyes, side = spots[tried][:, None], right[tried]
    nose = 0.9 * flight.radius * beam
    seen = np.mean([clear(eyes, her + off, boxes) for off in (nose, nose, 0 * side, 0.8 * flight.radius * side, -0.8 * flight.radius * side)], axis=0).mean(axis=1)
    ends = clear(eyes, end - 0.06 * beam, boxes).mean(axis=1)
    fan = [(a * right[tried, 3] + b * up[tried, 3] + ahead[tried, 3]) * FRAMES_NEAR for a in np.linspace(-0.5, 0.5, 5) for b in (-0.25, 0, 0.25)]
    others = boxes[len(boxes) - len(home.get("people", [])):]
    behind_her = 1 - clear(her, her + 1.5 * (her - eyes), others).mean(axis=1) if len(others) else 0.0
    across = 1 - np.mean([clear(eyes, her + share * (end - her), others) for share in (0.3, 0.6, 0.9)], axis=0).mean(axis=1) if len(others) else 0.0
    in_a_beam = np.mean([in_beam(eyes[:, 0], flight, at[k]) for k in looks], axis=0)
    crowded = 1 - np.mean([clear(eyes[:, 0], eyes[:, 0] + ray, boxes) for ray in fan], axis=0)
    best = tried[int(np.argmax((points_now[tried] + 9 * seen - 20 * (seen < 0.8) + 6 * ends - 3 * crowded - 2 * behind_her - 70 * across - 10 * in_a_beam).round(6)))]
    return spots[best], middle - spots[best], float(lens[best]), math.atan2(way[best, 1], way[best, 0])


def plan(home, flight, moments, aspect):
    """The camera for every film picture. Each moment is the list of flight steps its pictures show."""
    boxes = solids(home)
    spots, views, last_way, shot = free_spots(home, boxes), [], None, 0
    for at in moments:
        for part in np.array_split(np.array(at), max(1, round(len(at) / SHOT[aspect > 1]))):
            eye, aim, lens, last_way = film_one(home, flight, part, aspect, boxes, spots, last_way)
            views += [View(shot, tuple(map(float, eye)), tuple(map(float, aim)), lens)] * len(part)
            shot += 1
    return views
