"""Turn one short text file about a house into a home Belfy can fly and Godot can show. docs/my-house.md says how to write the file.

Run: python my_house.py ../my_house/home.txt --copies 200   (writes home.json for Godot, home_homes.json, the homes she flies, and home.svg, a floor plan to check, into sim/my_house, which git ignores)
"""
import argparse
import contextlib
import difflib
import html
import itertools
import json
import math
import pathlib
import re
import subprocess

import belfy_env as E
import homes
import numpy as np
import real_home as R

PRIVATE = R.ROOT / "my_house"
EXAMPLE = R.ROOT / "data" / "my_house_example.txt"
UNITS = {"cm": 0.01, "inches": 0.0254}
SIDES = {"left": "W", "right": "E", "top": "N", "bottom": "S"}
OPPOSITE = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}
ON_WALL = {"window": (0.0, 0.9, 2.1), "glass": (0.0, 0.0, 2.1), "mirror": (0.02, 1.0, 1.9), "heater": (0.1, 0.0, 0.6), "vent": (0.02, 0.0, 0.1)}
ROOM_TYPES = {"living": "LIVING_ROOM", "kitchen": "KITCHEN", "bath": "BATHROOM", "toilet": "BATHROOM", "bed": "BEDROOM", "balcon": "BALCONY", "hall": "CORRIDOR", "corridor": "CORRIDOR"}
SETTINGS = {"walls": (0.11, 0.05, 0.6), "ceiling": (R.CEILING, 1.8, 6.0)}
DOOR = {"wide": (None, 0.4, 6.0), "high": (2.0, 1.5, 6.0), "thick": (None, 0.0, 1.0)}
NUMBER = re.compile(r"(.*?)\s*(\d+(?:\.\d+)?)(?:\s*x\s*(\d+(?:\.\d+)?))?", re.IGNORECASE)
LIKE = "Write it like 'wide 90' or '82 x 181'."
COLORS = {"window": "#6db6e8", "glass": "#6db6e8", "mirror": "#b39ddb", "heater": "#e57373", "vent": "#9e9e9e", "block": "#333"}
WIDE, STILL, FLAPPING = 0.7, 0.81, 0.9
LONGEST, BIGGEST = 12.0, 20.0
SLACK = 0.03
LOOSE = 0.1
MARGIN = R.SHELL * 2 + R.STEP
WALL_SHIFT = (0.03, 0.05)
CHAIR_SHIFT = 0.3
HALF_OPEN = (45, 90)
LEAF = 0.1


class Mistakes(ValueError):
    """Everything wrong with a house file, one plain sentence a line."""


class Reader:
    def __init__(self, text):
        self.lines = [(n, line) for n, raw in enumerate(text.splitlines(), 1) if (line := raw.split("#")[0].strip())]
        self.wrong, self.unit = set(), "cm"

    def no(self, n, why):
        self.wrong.add((n, why))

    def stop(self):
        if self.wrong:
            raise Mistakes("\n".join(f"Line {n}: {why}" if n else why for n, why in sorted(self.wrong)))

    def say(self, meters):
        return f"{round(meters / UNITS[self.unit], 1 if meters > 0.1 else 2):g} {self.unit}"

    def guess(self, word, known):
        close = difflib.get_close_matches(word, known, 1)
        return f" Did you mean {close[0]}?" if close else f" I know {', '.join(known)}."

    def numbers(self, n, rest, known, rooms=False):
        """The words and numbers after the colon, as {word: meters}. A size has no word: {"size": (across, down)}. With rooms, a side keeps its room: {"kitchen left": meters}."""
        out = {}
        if comma := re.search(r"\d+,\d+", rest):
            self.no(n, f"There is a comma inside the number '{comma[0]}'. Use a dot, like '{comma[0].replace(',', '.')}'.")
            return out
        for part in map(str.strip, rest.split(",")):
            m, letter, feet = NUMBER.fullmatch(part), re.search(r"\d[oO]|[oO]\d", part), re.search(r"\d['\"]", part)
            if not re.search(r"\d", part):
                self.no(n, f"Put a number after '{part or ':'}'.")
                continue
            if letter or feet or not m:
                self.no(n, f"I can't read '{part}'. {'Is that a letter O where a zero should be?' if letter else f'Write one number in {self.unit}.' if feet else LIKE}")
                continue
            words = [w for w in m[1].lower().split() if w != "wall"] or ["size"]
            last = words[-1]
            key = " ".join(words) if rooms and last in SIDES else last
            if last == "x":
                self.no(n, f"A size is two numbers, like '82 x 181'. Write the height on its own, like 'high {m[3] or m[2]}'.")
            elif not m[1] and not m[3] and known != ["size"]:
                self.no(n, f"What is {m[2]}? Put a word in front of it, like '{known[0]} {m[2]}'.")
            elif last == "size" and last not in known:
                self.no(n, f"This line takes no size like '{part}'. Write it like '{'left wall 40, wide 90' if known[0] == 'wide' else 'left 60, bottom 80'}'.")
            elif last.isdigit() or (last == "size") != bool(m[3]) and last in known:
                self.no(n, f"I can't read '{part}'. {LIKE}")
            elif last not in known:
                self.no(n, f"I don't know the word '{last}'.{self.guess(last, known)}")
            elif key in out:
                self.no(n, f"It says '{key}' twice.")
            else:
                a, b = (float(v or 0) * UNITS[self.unit] for v in m.group(2, 3))
                out[key] = (a, b) if m[3] else a
        return out

    def sane(self, n, what, meters, low, high):
        if not low - 1e-9 <= meters <= high + 1e-9:
            typed = f"Did you type meters? Then write {self.say(meters * 100)}." if self.unit == "cm" and low <= meters * 100 <= high else "Is a digit missing or extra?"
            self.no(n, f"{what}, and I expected {self.say(low)} to {self.say(high)}. {typed}")
            return False
        return True


def read(text, longest=LONGEST):
    """The house as plain data in meters, seen as on the sketch, so y grows downward. Raises Mistakes with every line that can't be right, like a room side over longest."""
    f = Reader(text)
    house = {"rooms": {}, "doors": [], "things": [], "chargers": [], "file": f, **{k: v[0] for k, v in SETTINGS.items()}}
    split = [(n, head.strip().lower(), colon, rest.strip()) for n, line in f.lines for head, colon, rest in [line.partition(":")]]
    units, sizes = 0, []
    for n, head, _, rest in split:
        if head == "units":
            units = n
            if rest.lower() not in UNITS:
                f.no(n, f"I don't know the unit '{rest}'. Write 'units: cm' or 'units: inches'.")
            f.unit = rest.lower() if rest.lower() in UNITS else "cm"
    for n, head, colon, rest in split:
        kind, inside, room = head.rpartition(" in ")
        if not colon:
            f.no(n, f"There is no colon in '{head}'. Put a ':' between the name and the numbers, like 'room kitchen: 416 x 308'.")
        elif head in SETTINGS:
            value = f.numbers(n, f"{head} {rest}", [head]).get(head)
            if value is not None and f.sane(n, f"'{head}' says {f.say(value)}", value, *SETTINGS[head][1:]):
                house[head] = value
        elif head.startswith("room "):
            name, size = head[5:].strip(), f.numbers(n, rest, ["size"]).get("size")
            if name in house["rooms"]:
                f.no(n, f"There are two rooms called {name}. Give one of them another name.")
            sizes += size or ()
            if size and all([f.sane(n, f"The {name} is {f.say(v)} {way}", v, 0.5, BIGGEST) for v, way in zip(size, ("from left to right", "from top to bottom"))]):
                house["rooms"][name] = {"n": n, "size": size}
                if max(size) > longest:
                    f.no(n, f"One side of the {name} is {f.say(max(size))}. That's very long. Is a digit missing or extra? If it's right, run it again with --big-rooms.")
        elif head == "door":
            got = f.numbers(n, rest, [*DOOR, *SIDES], rooms=True)
            house["doors"].append({"n": n, "ends": [(*k.rsplit(" ", 1), v) if " " in k else ("", k, v) for k, v in got.items() if k not in DOOR], **{k: got.get(k, v[0]) for k, v in DOOR.items()}})
        elif inside:
            got = f.numbers(n, rest, list(SIDES) if kind == "charger" else ["wide" if kind in ON_WALL else "high", *SIDES, "up", "high" if kind in ON_WALL else "size"])
            house["chargers" if kind == "charger" else "things"].append({"n": n, "kind": kind, "room": room, **got})
        elif head != "units":
            f.no(n, f"I don't know what '{head}' is. A line starts with room, door, units, walls or ceiling, or it says what is where, like 'sofa in living room'.")
    if not units:
        f.no(0, "Say what your numbers are. Write 'units: cm' or 'units: inches' on the first line.")
    elif len(sizes) > 2 and not 1.5 <= np.median(sizes) <= 8:
        f.wrong = {(units, f"Your rooms come out about {np.median(sizes):.2g} meters wide. Is 'units: {f.unit}' right for your numbers?")}
    if not sizes and not f.wrong:
        f.no(0, "There are no rooms. Write one like 'room kitchen: 416 x 308'.")
    f.stop()
    _check(house)
    f.stop()
    return house


def _check(house):
    """Everything about one room at a time: names, missing numbers, and what sticks out or stands in the same spot. Gives each thing its rect in its room."""
    f, rooms = house["file"], house["rooms"]
    walls = {}

    def known(n, room):
        if room not in rooms:
            f.no(n, f"There is no room called '{room}'.{f.guess(room, list(rooms))}")
        return room in rooms

    def on_wall(n, what, room, side, along, wide, up, high):
        long, other = rooms[room]["size"][::1 if side in ("top", "bottom") else -1]
        if along + wide > long + SLACK:
            swapped = f" Did you swap the two sizes of the {room} on line {rooms[room]['n']}?" if along + wide <= other + SLACK else ""
            f.no(n, f"The {what} ends {f.say(along + wide - long)} outside the {side} wall of the {room}, which is {f.say(long)} long.{swapped}")
        for m, other, a, b, low, top in walls.setdefault((room, side), []):
            if min(along + wide, b) - max(along, a) > SLACK and min(high, top) - max(up, low) > SLACK:
                f.no(n, f"The {what} is in the same spot of the {room}'s {side} wall as the {other} on line {m}.")
        walls[room, side].append((n, what, along, along + wide, up, high))

    for d in house["doors"]:
        n, ends = d["n"], d["ends"]
        d["thick"] = house["walls"] if d["thick"] is None else d["thick"]
        if d["wide"] is None:
            f.no(n, "This door has no width. Measure the opening and add it, like 'wide 80'.")
        elif len(ends) not in (1, 2) or not all(room for room, *_ in ends):
            f.no(n, "Say which walls this door is in, with the room's name first, like 'kitchen right wall 40, hall left wall 20, wide 80'.")
        elif all([known(n, room) for room, *_ in ends]) and all([f.sane(n, f"This door is {f.say(d[k])} {k}", d[k], *DOOR[k][1:]) for k in DOOR]):
            if len(ends) == 2 and (ends[0][0] == ends[1][0] or ends[0][1] != OPPOSITE[ends[1][1]]):
                f.no(n, f"This door is in the {ends[0][1]} wall of the {ends[0][0]}, so on the other side it must be in the {OPPOSITE[ends[0][1]]} wall of another room.")
            for room, side, along in ends:
                on_wall(n, "door", room, side, along, d["wide"], 0.0, d["high"])
    for t in house["things"]:
        n, kind, room = t["n"], t["kind"], t["room"]
        sides = [s for s in SIDES if s in t]
        if not known(n, room):
            continue
        if kind in ON_WALL:
            t["deep"], up, high = ON_WALL[kind]
            t["up"], t["high"] = t.get("up", up), t.get("high", high)
            if len(sides) != 1 or "wide" not in t:
                f.no(n, f"Say which wall the {kind} is on and how wide it is, like 'left wall 40, wide 90'.")
                continue
            t["side"], t["along"] = sides[0], t[sides[0]]
            if f.sane(n, f"The {kind} is {f.say(t['wide'])} wide", t["wide"], 0.1, 20.0):
                on_wall(n, kind, room, t["side"], t["along"], t["wide"], t["up"], t["high"])
        else:
            t["up"], t["high"] = t.get("up", 0.0), house["ceiling"] if kind == "block" else t.get("high")
            if "size" not in t or t["high"] is None:
                f.no(n, f"How big is the {kind}? Give both sides and the height, like '82 x 181, high 71'.")
                continue
            if _spot(f, t, sides) and all([f.sane(n, f"One side of the {kind} is {f.say(v)}", v, 0.02, 20.0 if kind == "block" else 5.0) for v in t["size"]]):
                w, h = rooms[room]["size"]
                if kind == "block" and t["size"][0] * t["size"][1] > 0.8 * w * h:
                    f.no(n, f"This block fills the whole {room}. A block is only the piece that sticks in.")
                    continue
                x0, y0, x1, y1 = t["rect"] = _place(t, sides, t["size"], (w, h))
                out, side = max((-x0, "left"), (x1 - w, "right"), (-y0, "top"), (y1 - h, "bottom"))
                if out > SLACK:
                    f.no(n, f"The {kind} goes {f.say(out)} through the {side} wall of the {room}.")
        if t["high"] <= t["up"]:
            f.no(n, f"The {kind} starts {f.say(t['up'])} above the floor and ends at {f.say(t['high'])}. Did you swap 'up' and 'high'?")
        elif t["high"] > house["ceiling"] + SLACK:
            f.no(n, f"The {kind} ends {f.say(t['high'])} above the floor, but the ceiling is at {f.say(house['ceiling'])}.")
    solid = [t for t in house["things"] if "rect" in t]
    for a, b in itertools.combinations(solid, 2):
        tucked = any(word in t["kind"] for t in (a, b) for word in ("chair", "stool")) and a["kind"] != b["kind"] and "block" not in (a["kind"], b["kind"])
        if a["room"] == b["room"] and _gap(a["rect"], b["rect"]) < -SLACK and min(a["high"], b["high"]) - max(a["up"], b["up"]) > SLACK and not tucked:
            f.no(b["n"], f"The {b['kind']} is in the same spot as the {a['kind']} on line {a['n']}.{' Did you write it twice?' if a['rect'] == b['rect'] else ''}")
    for d in house["doors"]:
        for room, side, along in d["ends"]:
            for t in solid:
                if t["room"] == room and d["wide"]:
                    k = 0 if side in ("top", "bottom") else 1
                    mouth = _strip([0, 0, *rooms[room]["size"]], side, along, d["wide"], 0.0, 0.1)
                    shut = min(t["rect"][k + 2], mouth[k + 2]) - max(t["rect"][k], mouth[k])
                    near = min(t["rect"][3 - k], mouth[3 - k]) - max(t["rect"][1 - k], mouth[1 - k]) > 0
                    if near and t["up"] < 1.5 and shut > SLACK and (t["kind"] == "block" or (t["high"] > homes.SOLID_TOP and d["wide"] - shut < WIDE <= d["wide"])):
                        f.no(t["n"], f"The {t['kind']} covers {f.say(shut)} of the door on line {d['n']}, which is {f.say(d['wide'])} wide.")
    if len(house["chargers"]) != 1:
        f.no(house["chargers"][1]["n"] if house["chargers"] else 0, "Write one charger line, like 'charger in living room: left 60, bottom 80'.")
    for c in house["chargers"][:1]:
        sides = [s for s in SIDES if s in c]
        if known(c["n"], c["room"]) and _spot(f, c, sides):
            size = rooms[c["room"]]["size"]
            x, y = c["at"] = _place(c, sides, (0.0, 0.0), size)[:2]
            room = min((x, "left wall"), (size[0] - x, "right wall"), (y, "top wall"), (size[1] - y, "bottom wall"))
            if room[0] < WIDE / 2 - 1e-9:
                f.no(c["n"], f"The charger is {f.say(room[0])} from the {room[1]} of the {c['room']}. She needs {f.say(WIDE / 2)}." if room[0] >= 0 else f"The charger is {f.say(-room[0])} outside the {room[1]} of the {c['room']}.")
            for t in solid:
                gap = _gap([x, y, x, y], t["rect"])
                if t["room"] == c["room"] and t["up"] < 1.5 and gap < (WIDE / 2 - 1e-9 if t["high"] > homes.SOLID_TOP else 0):
                    f.no(c["n"], f"The charger is {'inside' if gap <= 0 else f.say(gap) + ' from'} the {t['kind']} on line {t['n']}. Put it where she has {f.say(WIDE / 2)} free all around.")


def _spot(f, t, sides):
    ok = len(sides) == 2 and (sides[0] in ("left", "right")) != (sides[1] in ("left", "right"))
    if not ok:
        f.no(t["n"], f"Where is the {t['kind']}? Say how far it is from the left or right wall, and from the top or bottom wall, like 'left 0, top 62'.")
    return ok


def _place(t, sides, size, room):
    x, y = (t[s] if s in ("left", "top") else room[k] - t[s] - size[k] for k, s in enumerate(sides))
    return [x, y, x + size[0], y + size[1]]


def _strip(rect, side, along, wide, out, into):
    """The rect along a room's wall that reaches out meters past it and into meters inside it."""
    x0, y0, x1, y1 = rect
    return {"left": [x0 - out, y0 + along, x0 + into, y0 + along + wide], "right": [x1 - into, y0 + along, x1 + out, y0 + along + wide],
            "top": [x0 + along, y0 - out, x0 + along + wide, y0 + into], "bottom": [x0 + along, y1 - into, x0 + along + wide, y1 + out]}[side]


def _gap(a, b):
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])


def lay_out(house):
    """Every room's rect on the sketch, worked out from the doors: the first room is at 0, 0 and each door puts the next room where it must be."""
    f, rooms = house["file"], house["rooms"]
    joined = [(d["n"], a, b, d["thick"]) for d in house["doors"] if len(d["ends"]) == 2 for a, b in (d["ends"], d["ends"][::-1])]
    at = {next(iter(rooms)): [0.0, 0.0, *next(iter(rooms.values()))["size"]]}

    def behind(a, b, thick):
        x0, y0, x1, y1 = at[a[0]]
        (w, h), slide = rooms[b[0]]["size"], a[2] - b[2]
        x, y = {"left": (x0 - thick - w, y0 + slide), "right": (x1 + thick, y0 + slide), "top": (x0 + slide, y0 - thick - h), "bottom": (x0 + slide, y1 + thick)}[a[1]]
        return [x, y, x + w, y + h]

    while step := next(((a, b, thick) for _, a, b, thick in joined if a[0] in at and b[0] not in at), None):
        at[step[1][0]] = behind(*step)
    for name in rooms:
        if name not in at:
            f.no(rooms[name]["n"], f"There is no door from the {name} to the rest of the house. Add a door line for it.")
    for n, a, b, thick in joined[::2]:
        if a[0] in at and b[0] in at and (off := max(abs(p - q) for p, q in zip(behind(a, b, thick), at[b[0]]))) > LOOSE:
            f.no(n, f"The rooms don't fit together here. This door puts the {b[0]} {f.say(off)} away from where the other doors put it. Check the doors and rooms you pass on the way round.")
    f.stop()
    for a, b in itertools.combinations(at, 2):
        if (gap := _gap(at[a], at[b])) < R.STEP - 1e-9:
            lines = sorted({n for n, p, q, _ in joined if {p[0], q[0]} & {a, b}})
            f.no(rooms[b]["n"], f"The {a} and the {b} {f'overlap by {f.say(-gap)}' if gap < 0 else f'are only {f.say(gap)} apart, too thin for a wall'}. Check both sizes and the doors on "
                 f"{' and '.join(f'Line {n}' for n in lines)}. Count from the left end or the top end of a wall.")
    f.stop()
    return {name: at[name] for name in rooms}


def _shake(at, dice):
    """Every wall 3 to 5 cm off, in or out. A wall only moves out when that leaves a real wall between it and the next room."""
    for name, rect in at.items():
        for k in range(4):
            out = 1 if k > 1 else -1
            step = dice.uniform(*WALL_SHIFT) * out
            moved = [v + step * (i == k) for i, v in enumerate(rect)]
            free = all(_gap(moved, other) >= 2 * R.STEP for o, other in at.items() if o != name)
            rect[k] += step if free and dice.random() < 0.5 else -step


def _leaf(rect, side, along, wide, dice):
    """A door standing half open into the room, as little boxes from its hinge to its tip."""
    angle, far = math.radians(dice.uniform(*HALF_OPEN)), dice.random() < 0.5
    for r in np.arange(LEAF / 2, wide, LEAF):
        a, d = r * math.cos(angle), r * math.sin(angle)
        x0, y0, x1, y1 = _strip(rect, side, along + (wide - a if far else a), 0.0, 0.0, d)
        x, y = {"left": (x1, y0), "right": (x0, y0), "top": (x0, y1), "bottom": (x0, y0)}[side]
        yield [x - LEAF / 2, y - LEAF / 2, x + LEAF / 2, y + LEAF / 2]


def build(house, name, copy=None):
    """The Godot house, the Python home and its grid, like real_home.build gives. A copy number gives the same house a little wrong, the same way every time."""
    old = lay_out(house)
    at = {k: list(v) for k, v in old.items()}
    dice = None if copy is None else np.random.default_rng([homes.FIRST_TRAIN_SEED, copy])
    move = lambda room, r: [v + old[room][k % 2] for k, v in enumerate(r)]
    if dice:
        _shake(at, dice)
    left, low = min(r[0] for r in at.values()) - MARGIN, max(r[3] for r in at.values()) + MARGIN
    flip = lambda r: [float(v) for v in (r[0] - left, low - r[3], r[2] - left, low - r[1])]
    floor = {k: [flip(r)] for k, r in at.items()}
    pieces, ents = [], []

    def ent(kind, sub, rects, height=0.0, up=0.0):
        ents.append({"kind": kind, "sub": sub, "rings": [np.array([[r[0], r[1]], [r[2], r[1]], [r[2], r[3]], [r[0], r[3]]]) for r in rects], "height": height, "elevation": up})

    def piece(kind, room, rect, up, high):
        type_, (w, d) = kind.replace(" ", "_"), (rect[2] - rect[0], rect[3] - rect[1])
        x0, y0, x1, y1 = flip(at[room])
        size, best = R.model_size(type_) if type_ in R.CATALOG or type_ in R.NO_MODEL else None, None
        for _, side in sorted([(rect[0] - x0, "W"), (x1 - rect[2], "E"), (rect[1] - y0, "S"), (y1 - rect[3], "N")]):
            across, deep = (w, d) if side in "SN" else (d, w)
            scale = min(across / size[0], deep / size[1]) if size else 1.0
            best = best or (side, scale)
            if fits := R.FIXTURE_MIN_SCALE <= scale <= 1 / R.FIXTURE_MIN_SCALE:
                best = side, scale
                break
        side, scale = best
        pieces.append({"type": type_, "model": R.CATALOG.get(type_, "") if fits else "", "rect": [round(v, 4) for v in rect], "wall": side, "height": round(high - up, 3), "lift": round(up, 3),
                       "room": list(at).index(room), "scale": round(scale, 4) if fits else 1.0, "yaw": round(R.YAW.get(type_, 0.0), 4), "plan": not fits, **({"mounted": True} if up else {})})

    for t in house["things"]:
        room, kind = t["room"], t["kind"]
        if kind in ON_WALL:
            rect = flip(_strip(old[room], t["side"], t["along"], t["wide"], 0.0 if t["deep"] else R.SHELL, t["deep"]))
            if t["deep"]:
                piece(kind, room, rect, t["up"], t["high"])
            else:
                ent("opening", "WINDOW", [rect], t["high"] - t["up"], t["up"])
        elif kind == "block":
            floor[room] = [r for part in floor[room] for r in homes._minus(part, flip(move(room, t["rect"])))]
        else:
            rect = move(room, t["rect"])
            if dice and ("chair" in kind or "stool" in kind):
                rect = _nudge(rect, at[room], [move(room, o["rect"]) for o in house["things"] if o is not t and o["room"] == room and "rect" in o and o["up"] < t["high"]], dice)
            piece(kind, room, flip(rect), t["up"], t["high"])
    for d in house["doors"]:
        (room, side, along), *other = d["ends"]
        thick = _gap(at[room], at[other[0][0]]) + 2 * R.STEP if other else d["thick"]
        wide = d["wide"] if d["wide"] > WIDE - 1e-9 else math.floor(d["wide"] / R.STEP + 1e-9) * R.STEP
        ent("opening", "DOOR" if other else "ENTRANCE_DOOR", [flip(_strip(old[room], side, along, wide, thick, 2 * R.STEP))], d["high"])
        if dice and other and d["wide"] < 1.1 and dice.random() < 0.5:
            into = d["ends"][dice.integers(2)]
            for rect in _leaf(old[into[0]], *into[1:], d["wide"], dice):
                piece("door", into[0], flip(rect), 0.0, d["high"])
    for k, rects in floor.items():
        ent("area", next((v for word, v in ROOM_TYPES.items() if word in k), "ROOM"), rects)
    whole = [f(r[k] for r in map(flip, at.values())) for k, f in enumerate((min, min, max, max))]
    ent("separator", "WALL", [homes._keepout(whole, R.SHELL)])
    grid = R.raster({"ents": ents})
    home = R.python_home(grid, pieces, [], homes.FIRST_TRAIN_SEED + (0 if copy is None else copy + 1))
    charger = house["chargers"][0]
    x, y, *_ = flip(move(charger["room"], [*charger["at"], *charger["at"]]))
    home.update(boxes=homes.boxes(home).tolist(), wider=round(WIDE / 2 - E.RADIUS, 3), sketch=[left, low], floor=[[R._m(r) for r in R._rects(room["mask"])] for room in grid["rooms"]])
    home["nest"], spots = _reach(home, (x, y))
    far = np.hypot(*(spots - home["nest"]).T)
    if far.max() < E.APART:
        raise Mistakes("She can't fly away from the charger. Something tall stands too close to it.")
    home["start"] = [round(float(v), 3) for v in spots[np.argmax(far)]]
    shell = grid["shell"] & ~np.any([w["mask"] for w in grid["windows"]] or [np.zeros(grid["shape"], bool)], axis=0)
    rects = lambda mask: [R._m(r) for r in R._rects(mask)]
    view = {"name": name, "size": home["size"], "ceiling": house["ceiling"], "turn_deg": 0.0, "off_axis_deg": 0.0,
            "rooms": [{"type": r["type"], "plan_area": round(r["plan_area"], 3), "rects": floor} for r, floor in zip(grid["rooms"], home["floor"])],
            "doors": [{"height": d["height"], "rects": rects(d["mask"])} for d in grid["doors"]],
            "windows": [{"sill": w["sill"], "top": w["top"], "rects": rects(w["mask"])} for w in grid["windows"]],
            "walls": [[*r, house["ceiling"]] for r in rects(shell)], "furniture": pieces, "decor": [], "left_out": [], "people": [], "people_left_out": 0,
            "nest": home["nest"], "start": home["start"], "boxes": home["boxes"], "near": home["start"]}
    return view, home, grid


def _nudge(rect, room, others, dice):
    """The chair up to CHAIR_SHIFT away, still in the room and off the other furniture. It stays put when nothing fits."""
    for _ in range(20):
        dx, dy = dice.uniform(-CHAIR_SHIFT, CHAIR_SHIFT, 2)
        moved = [rect[0] + dx, rect[1] + dy, rect[2] + dx, rect[3] + dy]
        if room[0] <= moved[0] and room[1] <= moved[1] and moved[2] <= room[2] and moved[3] <= room[3] and all(_gap(moved, o) >= 0 for o in others):
            return moved
    return rect


def _reach(home, charger):
    """The free spot closest to the charger, and every spot her middle can fly to from there."""
    boxes = np.array(home["boxes"]) + home["wider"] * np.array([-1, -1, 1, 1])
    at, free = np.stack(np.meshgrid(*E._axes(home["size"]), indexing="ij"), -1), E.free_grid(boxes, home["size"])
    away = np.where(free, np.hypot(*(at - charger).transpose(2, 0, 1)), np.inf)
    nest = away == away.min()
    return [round(float(v), 3) for v in at[nest][0]], at[homes.spread(free, nest)]


def shut_in(home, house):
    """The rooms she can't fly into from her charger."""
    _, at = _reach(home, home["nest"])
    seen = {k for k, room in enumerate(house["rooms"]) for x0, y0, x1, y1 in room["rects"] if ((at >= (x0, y0)) & (at <= (x1, y1))).all(1).any()}
    return [k for k in range(len(house["rooms"])) if k not in seen]


def picture(house):
    """The floor plan as he sketched it, with every room's name and size, as a picture any browser opens."""
    f, at, out = house["file"], lay_out(house), []
    cm = lambda v: f"{v * 100:.5g}"
    box = lambda r, color: out.append(f'<rect x="{cm(r[0])}" y="{cm(r[1])}" width="{cm(r[2] - r[0])}" height="{cm(r[3] - r[1])}" fill="{color}" stroke="#333" stroke-width="2"/>')
    word = lambda r, text, size, down=0.0: out.append(f'<text x="{cm((r[0] + r[2]) / 2)}" y="{cm((r[1] + r[3]) / 2 + down)}" font-size="{size}">{html.escape(text)}</text>')
    for r in at.values():
        box(r, "#f6f0e4")
    for t in house["things"]:
        kind, room = t["kind"], at[t["room"]]
        r = _strip(room, t["side"], t["along"], t["wide"], 0.05, 0.05) if kind in ON_WALL else [v + room[k % 2] for k, v in enumerate(t["rect"])]
        box(r, COLORS.get(kind, "#dcc9a3"))
        if kind not in COLORS:
            word(r, kind, 11)
    for d in house["doors"]:
        room, side, along = d["ends"][0]
        box(_strip(at[room], side, along, d["wide"], d["thick"], 0.05), "#7bc47f")
    x, y = (a + b for a, b in zip(house["chargers"][0]["at"], at[house["chargers"][0]["room"]]))
    out.append(f'<circle cx="{cm(x)}" cy="{cm(y)}" r="12" fill="#f5b400" stroke="#333"/>')
    for name, r in at.items():
        word(r, name, 24)
        word(r, f"{f.say(r[2] - r[0]).split()[0]} x {f.say(r[3] - r[1])}", 20, 0.25)
    x0, y0, x1, y1 = (pick(r[k] for r in at.values()) for k, pick in enumerate((min, min, max, max)))
    side = max(0.4, (9.6 - x1 + x0) / 2)
    word([x0, y1, x1, y1], "Green is a door, blue a window, red a heater, purple a mirror, black solid wall, and the yellow dot is her charger.", 16, 0.6)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{cm(x0 - side)} {cm(y0 - 0.4)} {cm(x1 - x0 + 2 * side)} {cm(y1 - y0 + 1.6)}" font-family="sans-serif" text-anchor="middle">'
            f'<style>text{{paint-order:stroke;stroke:#fff;stroke-width:4}}</style>{"".join(out)}</svg>')


def lock():
    """Hides the private folder from git on every branch of this PC. Stops when git could still push something in it."""
    git = lambda *a: subprocess.run(["git", *a], cwd=PRIVATE, capture_output=True, text=True).stdout.splitlines()
    try:
        folder, exclude = git("rev-parse", "--show-prefix", "--git-path", "info/exclude")
    except (OSError, ValueError):
        raise SystemExit("I can't ask git to keep sim/my_house private, so I saved nothing.") from None
    exclude = PRIVATE / exclude
    exclude.parent.mkdir(exist_ok=True)
    with exclude.open("a+", encoding="utf-8") as f:
        f.seek(0)
        if folder not in f.read().splitlines():
            f.write(f"\n{folder}\n")
    if held := [name for name in git("ls-files") if name != ".gitignore"]:
        raise SystemExit(f"Git already holds {held[0]}, so I saved nothing. Take it out first: git rm --cached {folder}{held[0]}")
    if not git("check-ignore", "--no-index", "home.json"):
        raise SystemExit(f"Git can still see {folder}, so I saved nothing. A .gitignore file has a line with ! that lets it in.")


def typed(path):
    return path.read_text(encoding="utf-8-sig", errors="replace")


@contextlib.contextmanager
def plainly():
    """Says it in one plain sentence when the disk is full or another program holds a file."""
    try:
        yield
    except OSError as wrong:
        raise SystemExit(f"I can't open or save {wrong.filename or 'a file'}: {wrong.strerror}. Close any program that has it open, make sure the disk isn't full, and run this again.") from None


def save(name, files):
    """Writes everything beside the old files, takes all the old ones away and only then puts the new ones in, so a save that gets cut off never mixes two houses. Two saves at the very same moment still can."""
    for end, text in files.items():
        (PRIVATE / f"{name}{end}.new").write_text(text, encoding="utf-8", newline="\n")
    for end in (*files, "_flights.svg"):
        (PRIVATE / f"{name}{end}").unlink(missing_ok=True)
    for end in files:
        (PRIVATE / f"{name}{end}.new").rename(PRIVATE / f"{name}{end}")


@plainly()
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("house")
    ap.add_argument("--copies", type=int, default=0)
    ap.add_argument("--big-rooms", action="store_true")
    args = ap.parse_args(argv)
    path = pathlib.Path(args.house).resolve()
    if path.suffix != ".txt":
        raise SystemExit("Save your house as a .txt file, like home.txt. The files I make end in .json, so I can't write over yours.")
    if path != EXAMPLE and PRIVATE not in path.parents:
        raise SystemExit("Put that file in sim/my_house first. Git ignores that folder, so your house can't be pushed by accident.")
    if not path.is_file():
        raise SystemExit(f"There is no file {path}")
    lock()
    try:
        house = read(text := typed(path), BIGGEST if args.big_rooms else LONGEST)
        view, home, _ = build(house, path.stem)
    except Mistakes as wrong:
        raise SystemExit(f"{wrong}\nFix that in {path.name} and run it again.") from None
    copies = []
    for n in range(10 * args.copies):
        if len(copies) < args.copies:
            with contextlib.suppress(Mistakes):
                copies.append(build(house, path.stem, n)[1])
    save(path.stem, {".json": json.dumps(view), "_homes.json": json.dumps([home | {"typed": text}, *copies]), ".svg": picture(house)})
    say, doors = house["file"].say, [d for d in house["doors"] if len(d["ends"]) == 2 and d["wide"] < FLAPPING - 1e-9]
    for d in doors:
        if d["wide"] < WIDE - 1e-9:
            print(f"Heads up: the door on line {d['n']} is {say(d['wide'])} wide. Her balloon is {say(WIDE)} wide, so she can't fit through.")
    for k in shut_in(home, view):
        print(f"Heads up: she can't reach the {list(house['rooms'])[k]}. A door on the way is too narrow, or something stands in it. She never starts in there.")
    if tight := [f"line {d['n']}" for d in doors if d["wide"] >= WIDE - 1e-9]:
        print(f"Heads up, tight doors: {', '.join(tight)}. Her balloon is {say(WIDE)} wide, but with her flaps she's about {say(STILL)} held still and {say(FLAPPING)} flapping. That's worked out, not measured.")
    print(f"I made your house and {len(copies)} copies. It has {len(house['rooms'])} rooms and {sum(r['size'][0] * r['size'][1] for r in house['rooms'].values()):.0f} square meters.")
    print(f"Look at this picture, is it your home?  {(PRIVATE / path.stem).as_posix()}.svg")
    print(f'Watch her fly it:  python "{pathlib.Path(__file__).with_name("fly_my_house.py").as_posix()}" "{path.as_posix()}"')
    print(f'See it in 3D:  godot --path "{R.GODOT.as_posix()}" -s res://gallery.gd -- "--house={(PRIVATE / path.stem).as_posix()}.json" --view=overview')


if __name__ == "__main__":
    main()
