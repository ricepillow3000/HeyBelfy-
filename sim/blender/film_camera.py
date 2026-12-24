"""Picks where the film's camera stands, its lens and when it cuts, from the saved day alone. Plain numpy, no Blender. Nobody in the day is ever moved.

plan() gives every free spot in the home points for each 0.3 seconds: her face toward us with nothing in front of it, the face of the person the story is about, and her dock when she is next to it.
Moments the day saved as an event count three times as much. Then it cuts where the points add up highest, never close to a touch, a look, a chirp or a landing.
The saved boxes stand in for the furniture, so something with holes in it, like a drying rack, counts as solid.
"""
import collections
import math

import numpy as np
from plan_house import span

HIGH, TICK, EVERY = 1.25, 9, 3
GRID, ELBOW, NEAREST, FARTHEST, TOUCHING = 0.2, 0.25, 0.65, 5.5, 0.7
CROPPED, WIDEST, LONGEST, SENSOR, TALL = 13.5, 16.0, 50.0, 36.0, 20.25
LOW, TOP, SIDES, BIGGEST, FULL = 0.14, 0.97, 0.94, 0.46, 0.3
FEWEST, MOST, WAYS = 7, 40, 12
AROUND = {"look": (10, 35), "nudge": (15, 35), "fish": (5, 35), "chirp": (5, 35), "dock": (25, 45)}
BEATS, NO_CUT = ("look", "nudge", "chirp", "dock"), (6, 12)
STORY, HIDDEN, CUT, CUT_ON_BEAT, SAME_VIEW, NO_ROOM, CROWDED, HUGE, HERO, DOCKED, OUT_OF_FRAME = 3.0, 15.0, 3.0, 60.0, 12.0, 60.0, 1.5, 5.0, 1.5, 4.0, 1e5
SAME_WAY, SAME_SIZE, IN_FRONT, SIDE = math.radians(25), 1.5, math.radians(40), 98
HER_WIDE, HER_TALL, NOSE, DOCK_WIDE, DOCK_NEAR = 0.33, 0.25, 0.31, 0.32, 1.0
FACE_DOWN, HEAD_WIDE, HEAD_TALL, STANDS, SITS = 0.13, 0.16, 0.4, 1.72, 1.35

Shot = collections.namedtuple("Shot", "first last eye yaw tilt lens")


def pieces(home):
    """Every piece of furniture and thing on top of one: what it is, and its box as [x0, y0, low, x1, y1, high]."""
    boxes = [(p["type"], [*p["rect"][:2], low, *p["rect"][2:], high]) for p in home["furniture"] for low, high in [span(p)]]
    for d in home["decor"]:
        if "on" in d:
            (x0, y0, x1, y1), top = home["furniture"][d["on"]]["rect"], span(home["furniture"][d["on"]])[1]
            boxes.append((d["type"], [(x0 + x1) / 2 - 0.15, (y0 + y1) / 2 - 0.15, top, (x0 + x1) / 2 + 0.15, (y0 + y1) / 2 + 0.15, top + d.get("height", 0.25)]))
        elif "rect" in d and d.get("height"):
            boxes.append((d["type"], [*d["rect"][:2], 0, *d["rect"][2:], d["height"]]))
    return boxes


def solids(home):
    """Every wall, window and piece as a box."""
    walls = [[x0, y0, *(low or [0]), x1, y1, high] for x0, y0, x1, y1, high, *low in home["shell"] + home.get("glass", [])]
    return np.array(walls + [box for _, box in pieces(home)], float).reshape(-1, 6)


def clear(eyes, targets, boxes):
    """True where nothing stands between an eye and its target."""
    eyes, targets = np.broadcast_arrays(eyes, targets)
    way = targets - eyes
    way = np.where(np.abs(way) < 1e-9, 1e-9, way)[..., None, :]
    one, two = (boxes[:, :3] - eyes[..., None, :]) / way, (boxes[:, 3:] - eyes[..., None, :]) / way
    into, out = np.minimum(one, two).max(axis=-1), np.maximum(one, two).min(axis=-1)
    return ~((into < out) & (out > 0) & (into < 1)).any(axis=-1)


def moving(rows, at):
    """The saved x, y and turn between steps, for each time in at."""
    rows = np.array(rows, float)[:, :3]
    rows[:, 2] = np.unwrap(rows[:, 2])
    return np.stack([np.interp(at, np.arange(len(rows)), column) for column in rows.T], axis=-1)


def crowd(home, at):
    """Every person at every time, as people by times by [x, y, the way they face, the top of their head]."""
    out = np.zeros((len(home.get("people", [])), len(at), 4))
    for i, p in enumerate(home.get("people", [])):
        walk = moving([now[i] for now in home["walks"]], at) if "walks" in home else np.tile([*p["at"], p["turn"]], (len(at), 1))
        out[i] = np.column_stack([walk[:, :2], walk[:, 2] - math.pi / 2, np.full(len(at), p["lift"] + (SITS if p["pose"] == "sit" else STANDS))])
    return out


def bodies(home, people):
    """The people at one time as boxes."""
    boxes = []
    for (x, y, ahead, top), p in zip(people, home.get("people", []), strict=True):
        deep, c, s = 0.3 if p["pose"] == "sit" else 0.14, abs(math.cos(ahead)), abs(math.sin(ahead))
        across, along = 0.28 * s + deep * c, 0.28 * c + deep * s
        boxes.append([x - across, y - along, 0, x + across, y + along, top])
    return np.array(boxes, float).reshape(-1, 6)


def turned(a, b):
    return (a - b + math.pi) % math.tau - math.pi


def away(eyes, spot):
    return np.hypot(*np.moveaxis(eyes[..., :2] - np.asarray(spot)[..., :2], -1, 0))


def off_front(eyes, spot, ahead):
    """How many degrees the camera is from straight in front of a face."""
    return np.degrees(np.abs(turned(np.arctan2(eyes[:, 1] - spot[1], eyes[:, 0] - spot[0]), ahead)))


def her_side(way):
    """1 when her face looks at the camera, about two thirds from the side, 0 from behind."""
    return np.where(way < SIDE, 1 - np.clip((way - 60) / 100, 0, 1), 0)


def their_face(way):
    """1 up to halfway to the side, then less and less, because hair hides a face from the side."""
    return 1 - np.clip((way - 45) / 40, 0, 1)


def story(home, at):
    """Whose face each time is about (-1 for nobody), how much it counts, and the steps no cut may come close to."""
    who, counts, told = np.full(len(at), -1), np.ones(len(at)), sorted(home.get("events", []), key=lambda e: e["step"])
    for e in told:
        if e["what"] in AROUND:
            now = (at >= e["step"] - AROUND[e["what"]][0]) & (at <= e["step"] + AROUND[e["what"]][1])
            counts[now] = STORY
            if e["what"] in ("look", "nudge"):
                who[now & ((at >= e["step"]) | (who < 0))] = e["data"]["person"]
    return who, counts, np.array([e["step"] for e in told if e["what"] in BEATS], float)


def free_spots(home, boxes):
    spots = np.array([(x, y, HIGH) for x0, y0, x1, y1 in home["rooms"] + home["doors"] for x in np.arange(x0 + ELBOW, x1 - ELBOW, GRID) for y in np.arange(y0 + ELBOW, y1 - ELBOW, GRID)])
    tall = boxes[(boxes[:, 2] < HIGH + 0.1) & (boxes[:, 5] > HIGH - 0.1)]
    apart = np.maximum(np.maximum(tall[:, :2] - spots[:, None, :2], spots[:, None, :2] - tall[:, 3:5]), 0)
    return spots[np.hypot(apart[..., 0], apart[..., 1]).min(axis=1, initial=9) >= ELBOW]


def rate(home, spots, boxes, her, people, who, counts):
    """Points for every time and spot that don't depend on the lens: hers alone, and what the dock and the person add to them."""
    alone, docked, met = -HIDDEN * np.repeat(counts[:, None], len(spots), axis=1), np.zeros((len(her), len(spots))), np.zeros((len(her), len(spots)))
    nest = np.array([*home["nest"], 0.05])
    rim = nest + 0.28 * np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0]])
    for t, (x, y, ahead) in enumerate(her):
        near = np.flatnonzero(away(spots, (x, y)) < FARTHEST)
        eyes, middle, crowded = spots[near], np.array([x, y, HIGH]), np.vstack([boxes, bodies(home, people[:, t])])
        side = np.column_stack([y - eyes[:, 1], eyes[:, 0] - x, np.zeros(len(eyes))]) / np.maximum(away(eyes, middle), 1e-6)[:, None] * 0.22
        parts = middle + np.stack([0 * side, side, -side, 0 * side + (0, 0, 0.15), 0 * side - (0, 0, 0.15)], axis=1)
        seen = clear(eyes[:, None], parts, crowded).mean(axis=1)
        face = clear(eyes, middle + (NOSE * math.cos(ahead), NOSE * math.sin(ahead), 0), crowded) * her_side(off_front(eyes, middle, ahead))
        alone[t, near] = counts[t] * (0.4 * seen + HERO * face - HIDDEN * (seen < 0.55)) - NO_ROOM * (away(eyes, middle) < NEAREST)
        for px, py, facing, _ in people[:, t]:
            gap, off = away(eyes, (px, py)), np.abs(turned(np.arctan2(py - eyes[:, 1], px - eyes[:, 0]), np.arctan2(y - eyes[:, 1], x - eyes[:, 0])))
            alone[t, near] -= CROWDED * ((gap < away(eyes, middle)) & (off < IN_FRONT) & (off_front(eyes, (px, py), facing) > SIDE)) + NO_ROOM * (gap < TOUCHING)
        if who[t] >= 0:
            px, py, facing, top = people[who[t], t]
            her_box = [*middle - (0.2, 0.2, 0.18), *middle + (0.2, 0.2, 0.18)]
            theirs = clear(eyes, np.array([px + 0.2 * math.cos(facing), py + 0.2 * math.sin(facing), top - FACE_DOWN]), np.vstack([crowded, her_box])) * their_face(off_front(eyes, (px, py), facing))
            met[t, near] = counts[t] * (theirs + 2 * np.minimum(theirs, face))
        if away(middle, nest) < DOCK_NEAR:
            docked[t, near] = DOCKED * counts[t] * clear(eyes[:, None], rim, crowded).mean(axis=1)
    return alone, docked, met


def edges(home, spots, her, people, who):
    """What has to be in the picture at every time from every spot: how far left and right it reaches as an angle, and its bottom and top as a slope. First hers, then the dock's and each person's, with the times they count."""
    def reach(at, wide, low, high):
        far = np.maximum(away(spots[None], at[:, None]), 0.4)
        yaw, half = np.arctan2(at[:, None, 1] - spots[None, :, 1], at[:, None, 0] - spots[None, :, 0]), np.arctan(wide / far)
        return yaw, half, (low - HIGH) / np.sqrt(np.maximum(far ** 2 - wide ** 2, 0.04)), (high - HIGH) / far
    hers = reach(her, HER_WIDE, HIGH - HER_TALL, HIGH + HER_TALL)
    needed = [(away(her, home["nest"]) < DOCK_NEAR, reach(np.tile(home["nest"], (len(her), 1)), DOCK_WIDE, 0, 0.05))]
    for i in range(len(people)):
        needed.append((who == i, reach(people[i], HEAD_WIDE, people[i, 0, 3] - HEAD_TALL, people[i, 0, 3])))
    return hers, needed


def frame_up(hers, needed, a, b):
    """The angles and slopes a picture needs for every length of shot that starts at time a, for her alone, for her and the dock, and for them and the person."""
    straight = hers[0][a]
    left, right = turned(hers[0][a:b], straight) - hers[1][a:b], turned(hers[0][a:b], straight) + hers[1][a:b]
    wide = [left, right, hers[2][a:b].copy(), hers[3][a:b].copy()]
    boxes = [[v.copy() for v in wide]]
    for n, (when, (yaw, half, low, high)) in enumerate(needed):
        on = when[a:b]
        for k, (keep, value) in enumerate(((np.minimum, turned(yaw[a:b], straight) - half[a:b]), (np.maximum, turned(yaw[a:b], straight) + half[a:b]), (np.minimum, low[a:b]), (np.maximum, high[a:b]))):
            wide[k][on] = keep(wide[k][on], value[on])
        if not n:
            boxes.append([v.copy() for v in wide])
    return straight, [[f.accumulate(v, axis=0) for f, v in zip((np.minimum, np.maximum, np.minimum, np.maximum), box, strict=True)] for box in (*boxes, wide)]


def cut_up(home, spots, boxes, first, last, frames):
    """The shots for one asked range: every start, length and spot gets its points, and the best chain of them wins."""
    ticks = np.arange(first, last + 1, TICK)
    at = np.interp(ticks, frames, np.arange(len(frames)))
    her, people, (who, counts, beats) = moving(home["path"], at), crowd(home, at), story(home, at)
    alone, docked, met = rate(home, spots, boxes, her, people, who, counts)
    hers, needed = edges(home, spots, her, people, who)
    sums = [np.vstack([np.zeros(len(spots)), np.cumsum(v, axis=0)]) for v in (alone, alone + docked, alone + docked + met, np.tan(hers[1]))]
    n, at_the_cut = len(ticks), np.minimum(alone, 0)
    sector = ((hers[0] + math.pi) / math.tau * WAYS).astype(int) % WAYS
    ends = collections.defaultdict(list)
    ends[0].append((0.0, None, None))
    for a in range(n):
        if a not in ends:
            continue
        most = min(MOST, n - a)
        long = np.array([k for k in range(min(FEWEST, n), most + 1) if a + k == n or n - a - k >= FEWEST])
        if not len(long):
            continue
        straight, wants = frame_up(hers, needed, a, a + most)
        found = []
        for points, (left, right, low, high) in zip(sums[:3], wants, strict=True):
            left, right, low, high = (v[long - 1] for v in (left, right, low, high))
            half, big = np.minimum((right - left) / 2, 1.4), np.maximum.accumulate(np.tan(hers[1][a:a + most]), axis=0)[long - 1]
            lens = np.minimum(np.minimum(SIDES * SENSOR / 2 / np.tan(half), (TOP - LOW) * TALL * np.cos(half) / (high - low)), BIGGEST * SENSOR / 2 / big)
            price, lens = NO_ROOM * (lens < WIDEST) + OUT_OF_FRAME * (lens < CROPPED), np.clip(lens, WIDEST, LONGEST)
            yaw, size = straight + (left + right) / 2, (sums[3][a + long] - sums[3][a]) / long[:, None] * lens / (SENSOR / 2)
            tilt = (low + high) / 2 - ((LOW + TOP) / 2 - 0.5) * TALL / lens
            good = points[a + long] - points[a] + at_the_cut[np.minimum(a + long, n - 1)] - price - HUGE * long[:, None] * np.maximum(size - FULL, 0)
            found.append((good, yaw, tilt, lens))
        pick = np.argmax([points for points, *_ in found[::-1]], axis=0)[None]
        good, yaw, tilt, lens = (np.take_along_axis(np.array(kind[::-1]), pick, axis=0)[0] for kind in zip(*found, strict=True))
        before = ends[a]
        so_far = np.array([total for total, _, _ in before])
        old = np.array([[hers[0][a, shot[0]], shot[3] / away(spots[shot[0]], her[a])] for _, shot, _ in before if shot] or np.zeros((0, 2)))
        price = CUT + CUT_ON_BEAT * ((beats - NO_CUT[0] < at[a]) & (at[a] < beats + NO_CUT[1])).any() if a else 0.0
        for way in np.unique(sector[a]):
            here = np.flatnonzero(sector[a] == way)
            for k, i in enumerate(here[good[:, here].argmax(axis=1)]):
                chain = so_far - price
                if len(old):
                    size = lens[k, i] / away(spots[i], her[a])
                    chain = chain - SAME_VIEW * ((np.abs(turned(old[:, 0], hers[0][a, i])) < SAME_WAY) & (np.maximum(old[:, 1], size) < SAME_SIZE * np.minimum(old[:, 1], size)))
                best = int(chain.argmax())
                ends[a + long[k]].append((chain[best] + good[k, i], (i, yaw[k, i], tilt[k, i], lens[k, i], a), before[best]))
    link, shots, until = max(ends[n], key=lambda end: end[0]), [], last
    while link[1]:
        i, yaw, tilt, lens, a = link[1]
        shots.append(Shot(int(ticks[a]), int(until), tuple(map(float, spots[i])), float(yaw), float(math.atan(tilt)), float(lens)))
        link, until = link[2], ticks[a] - 1
    return shots[::-1]


def plan(home, frames, asked):
    """Every shot of the film. frames is each saved step's film frame, asked the ranges of frames to cover. The home is in plan_house.as_home's words."""
    boxes = solids(home)
    spots = free_spots(home, boxes)
    return [shot for first, last in sorted(asked) for shot in cut_up(home, spots, boxes, first, last, frames)]


def ahead_of(shot):
    """The way the camera looks, its right and its up."""
    c, s, level, up = math.cos(shot.yaw), math.sin(shot.yaw), math.cos(shot.tilt), math.sin(shot.tilt)
    return np.array([[c * level, s * level, up], [s, -c, 0], [-c * up, -s * up, level]])


def project(shot, points):
    """Where points land in the picture, from 0 to 1 across and up, or far outside it when they are behind the camera."""
    far, across, up = ahead_of(shot) @ (np.asarray(points, float) - shot.eye).T
    ahead = np.maximum(far, 1e-6)
    return np.where(far > 0.01, [0.5 + across / ahead * shot.lens / SENSOR, 0.5 + up / ahead * shot.lens / TALL], -9.0).T


def on_screen(home, frames, shots):
    """Who is where in the picture, three times for every ten frames, as [left, top, right, bottom] from 0 to 1. The words are put where nobody is, and the big words stay off her dock and the lamps too, which are in keep."""
    boxes, out, (x, y) = solids(home), {}, home["nest"]
    pad = np.array([x - DOCK_WIDE, y - DOCK_WIDE, 0, x + DOCK_WIDE, y + DOCK_WIDE, 0.05])
    still = [pad, *(np.array(piece, float) for kind, piece in pieces(home) if kind.endswith("lamp"))]

    def box(shot, low, high):
        corners = project(shot, [[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])])
        (x0, y0), (x1, y1) = np.clip(corners.min(axis=0), 0, 1), np.clip(corners.max(axis=0), 0, 1)
        return [round(float(v), 4) for v in (x0, 1 - y1, x1, 1 - y0)] if x1 > x0 and y1 > y0 else None

    def in_view(shot, thing):
        up = np.linspace(thing[:3], thing[3:], 3)
        up[:, :2] = up[1, :2]
        return clear(np.array(shot.eye), up, boxes[(boxes != thing).any(axis=1)]).any()
    for shot in shots:
        keep = [spot for thing in still if in_view(shot, thing) and (spot := box(shot, thing[:3], thing[3:]))]
        for frame in range(shot.first, shot.last + 1, EVERY):
            at = np.interp([frame], frames, np.arange(len(frames)))
            x, y, _ = moving(home["path"], at)[0]
            people, now = crowd(home, at)[:, 0], {"faces": [], "bodies": []}
            for body, (px, py, ahead, top) in zip(bodies(home, people), people, strict=True):
                head = np.array([px, py, top - FACE_DOWN])
                if clear(np.array(shot.eye), head + 0.2 * np.array([math.cos(ahead), math.sin(ahead), 0]), boxes):
                    now["faces"].append(box(shot, head - (0.11, 0.11, 0.16), head + (0.11, 0.11, 0.13)))
                    now["bodies"].append(box(shot, body[:3], body[3:]))
            now = {name: [b for b in found if b] for name, found in now.items()}
            if math.dist((x, y), home["nest"]) < DOCK_NEAR and (dock := box(shot, pad[:3], pad[3:])):
                now["dock"] = dock
            out[str(frame)] = {"her": box(shot, (x - 0.3, y - 0.3, HIGH - 0.22), (x + 0.3, y + 0.3, HIGH + 0.22)), **now, "keep": keep}
    return out
