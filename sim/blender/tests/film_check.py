"""Reads a film's scene back out of Blender and lists everything that isn't where the saved trip says.

Run: python sim/blender/tests/film_check.py TRIP.json [any film.py option, such as --results FILE or --body parts]
"""
import itertools
import json
import math
import pathlib
import re
import struct
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from plan_house import as_home, span

ROOT = pathlib.Path(__file__).resolve().parents[3]
BLENDER = pathlib.Path("C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe")
SCRIPT = ROOT / "sim" / "blender" / "film.py"
CM, FPS, STEP, HIGH, POSTER, STRIDE, AIM = 0.01, 30, 0.1, 1.25, 1.2, 0.2, 0.02
FACING = {"N": 0.0, "E": -math.pi / 2, "S": math.pi, "W": math.pi / 2}
SHELVED = ("books", "figures")
TALL = {"stand": (1.6, 1.8), "sit": (1.25, 1.45)}
FACES = {"plain": "neutral", "tired": "calm"}
SAMPLES, UNDER = 20, 1.65
CORD, STIFF = 0.0035, 0.02
ENDINGS = "She made it to her nest", "She did not reach her nest"
READABLE = 0.02
HELP = "The simulator also tells her exactly where she is, how fast she goes", "which way she faces"


def run(trip, *options, spoil=None):
    """spoil is a script that breaks the scene on purpose, to see if the check notices."""
    assert BLENDER.exists(), f"put portable Blender at {BLENDER}"
    scripts = ["-P", str(spoil)] * bool(spoil) + ["-P", str(SCRIPT)]
    return subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", *scripts, "--", "--trip", str(trip), *map(str, options)],
                          check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)


def frames_of(trip, speed=1):
    last = int((len(trip["path"]) - 1) * STEP * FPS / speed)
    return sorted({round(last * k / (SAMPLES - 1)) for k in range(SAMPLES)})


def scene(trip_file, *options, speed=1, frames=None, spoil=None):
    trip = json.loads(pathlib.Path(trip_file).read_text(encoding="utf-8"))
    done = run(trip_file, *options, "--speed", speed, "--check", ",".join(map(str, frames or frames_of(trip, speed))), spoil=spoil)
    lines = [x for x in done.stdout.splitlines() if x.startswith("SCENE ")]
    assert done.returncode == 0 and lines, done.stdout[-3000:] + done.stderr[-3000:]
    return json.loads(lines[0][len("SCENE "):])


def saved(rows, frame, speed):
    """What the saved steps say at this frame, blended between the two nearest steps."""
    rows = np.array(rows, float)
    return [float(np.interp(frame * speed / FPS / STEP, range(len(rows)), column)) for column in rows.T]


def either_way(turns, turn, frame, speed):
    """An exact half turn between two saved steps could go round either way. The trip can't say which."""
    k = min(int(frame * speed / FPS / STEP), len(turns) - 2)
    half = turned(turns[k + 1], turns[k]) > math.pi - 1e-6
    return [turn, 2 * turns[k] - turn] if half else [turn]


def off(got, want):
    return max(abs(g - w) for g, w in zip(got, want, strict=True))


def turned(got, want):
    return abs(math.remainder(got - want, math.tau))


def middle(rect):
    return [(rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2]


def in_git(file):
    """True when the last commit holds this file just as it is on the disk."""
    file = pathlib.Path(file).resolve()
    done = subprocess.run(["git", "--no-optional-locks", "-C", str(file.parent), "status", "--porcelain", "--ignored", "--", file.name], check=False, capture_output=True, text=True)
    return done.returncode == 0 and not done.stdout


def owed(trip_file, results=None):
    """The words the picture owes whoever watches: is the flight in git, and what the simulator did for her."""
    kind = "day" if "events" in json.loads(pathlib.Path(trip_file).read_text(encoding="utf-8")) else "flight"
    words = [f"Simulator, one saved {kind}" if all(map(in_git, filter(None, (trip_file, results)))) else f"Simulator, not a committed {kind}"]
    if results:
        told = dict(re.findall(r"(\w+)=(\S*)", pathlib.Path(results).read_text(encoding="utf-8").splitlines()[0]))
        words += [f"Brain: {pathlib.Path(told['brain']).stem}", "Hand-written code picks her next stop"]
        words += [f"where the nest is once it is in view within {float(told['LIDAR_RANGE']):g} m"] if told["PLANNER"] == "map" else ["the whole floor plan with the nest"]
        words += ["which rays hit a person"] * (int(told.get("WALKERS", 0)) > 0)
    return words


def glb(path):
    raw = path.read_bytes()
    return json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])


def dock_size():
    """The low and high corner of the nest's own model, so nothing else can hang on it."""
    spots = [a for a in glb(ROOT / "sim" / "godot" / "models" / "furniture" / "charging_dock.glb")["accessors"] if a["type"] == "VEC3" and "min" in a and a["min"][1] >= 0 and a["max"][1] < 1]
    return [min(a["min"][i] for a in spots) for i in (0, 2, 1)], [max(a["max"][i] for a in spots) for i in (0, 2, 1)]


def sweater(look):
    return next(m["pbrMetallicRoughness"]["baseColorFactor"][:3] for m in glb(ROOT / "sim" / "godot" / "models" / "film" / f"person_{look}.glb")["materials"] if m["name"] == "Sweater")


def cords(trip):
    return {f"Cord{i}": [*(c + side for side in (-CORD, CORD) for c in middle(p["rect"])), span(p)[1], trip["ceilings"][0][4]] for i, p in enumerate(trip["furniture"]) if p["type"] == "hanging_lamp" and trip.get("ceilings")}


def waits(trip):
    """The step at which each wait the day file leaves out is over."""
    said = [e for e in trip.get("events", []) if e["what"] == "charging"]
    return [b["step"] for a, b in itertools.pairwise(said) if "minutes" in a["data"]]


def pretend(trip):
    return any("NOT REAL" in e["data"]["eyes"]["from"] for e in trip.get("events", []) if e["what"] == "look")


def names(trip):
    listed = {"Belfy", "Nest", "Camera"} | {f"Floor{i}" for i in range(len(trip["rooms"]) + len(trip["doors"]))} | {f"Wall{i}" for i in range(len(trip["shell"]))}
    listed |= {f"{name}{i}" for name, key in (("Glass", "glass"), ("Ceiling", "ceilings")) for i in range(len(trip.get(key, [])))}
    listed |= {f"Piece{i}_{p['type']}" for i, p in enumerate(trip["furniture"])} | {f"Decor{i}_{d['type']}" for i, d in enumerate(trip["decor"])}
    return listed | set(cords(trip)) | {f"Person{i}" for i in range(len(trip.get("people", [])))}


def boxes(trip):
    """Each thing with a size in the trip, as name -> [x0, y0, x1, y1, bottom, top], None where the trip gives no number."""
    want = {f"Floor{i}": [*r, None, 0] for i, r in enumerate(trip["rooms"] + trip["doors"])} | cords(trip)
    for name, slabs in (("Wall", trip["shell"]), ("Glass", trip.get("glass", []))):
        want |= {f"{name}{i}": [*w[:4], w[5] if len(w) > 5 else 0, w[4]] for i, w in enumerate(slabs)}
    want |= {f"Ceiling{i}": [*r, high, None] for i, (*r, high) in enumerate(trip.get("ceilings", []))}
    want |= {f"Piece{i}_{p['type']}": [*p["rect"], *span(p)] for i, p in enumerate(trip["furniture"])}
    return want | {f"Decor{i}_{d['type']}": [*d["rect"], 0, d.get("height")] for i, d in enumerate(trip["decor"]) if "rect" in d}


def cells(rects, size):
    out = np.zeros([round(v / CM) for v in size], bool)
    for r in rects:
        x0, y0, x1, y1 = (max(round(v / CM), 0) for v in r)
        out[x0:x1, y0:y1] = True
    return out


def sim_mistakes(objects, trip):
    """The drawn house against the very boxes she flew around: what the plan calls floor, wall, window or furniture must be the same in both, to 1 cm."""
    real, wrong = trip["real"], []
    floor = cells([r for part in real["rooms"] + real["doors"] for r in part["rects"]], trip["room"])
    boxes = trip["boxes"][:len(trip["boxes"]) - len(real["people"])]
    solid = [b for b in boxes if (cells([b], trip["room"]) & floor).any()]
    drawn = {n: [*o["box"][:2], *o["box"][3:5]] for n, o in objects.items()}
    for b in solid:
        if not any(off(b, d) <= CM for n, d in drawn.items() if n.startswith(("Piece", "Decor"))):
            wrong.append(f"she bumped a box at {[round(v, 2) for v in b]} that is not in the picture")
    for n, o in objects.items():
        if n.startswith(("Piece", "Decor")) and o["box"][2] <= HIGH <= o["box"][5]:
            host = f"Piece{real['decor'][int(re.findall(r'[0-9]+', n)[0])]['on']}_" if n.startswith("Decor") and "on" in real["decor"][int(re.findall(r"[0-9]+", n)[0])] else n
            if not any(off(b, d) <= CM for b in solid for m, d in drawn.items() if m.startswith(host)):
                wrong.append(f"{n} is drawn where she flies, but she could not feel it")
    walls = cells([d for n, d in drawn.items() if n.startswith("Wall") and objects[n]["box"][2] < UNDER], trip["room"])
    asked = cells([w[:4] for w in real["walls"]] + [r for w in real["windows"] for r in w["rects"]], trip["room"])
    felt = cells([b for b in boxes if b not in solid], trip["room"])
    for what, bad in (("walls drawn on her floor or missing from the picture", walls != asked), ("walls drawn where she could fly", walls & ~felt)):
        if bad.any():
            wrong.append(f"{bad.sum()} square cm of {what}")
    for w in real["windows"]:
        for x0, y0, x1, y1 in w["rects"]:
            over = [o["box"] for n, o in objects.items() if n.startswith("Wall") and min(drawn[n][2], x1) - max(drawn[n][0], x0) > CM and min(drawn[n][3], y1) - max(drawn[n][1], y0) > CM]
            if any(min(b[5], w["top"]) - max(b[2], w["sill"]) > CM for b in over):
                wrong.append(f"the window at {[x0, y0, x1, y1]} is walled up")
    return wrong


def turns(trip):
    """The way each thing with a model must face, from the wall it has its back to."""
    want = {f"Piece{i}_{p['type']}": FACING[p["wall"]] + p.get("yaw", 0) for i, p in enumerate(trip["furniture"])}
    return want | {f"Decor{i}_{d['type']}": FACING[trip["furniture"][d["on"]]["wall"] if "on" in d else d["wall"]] for i, d in enumerate(trip["decor"]) if "rect" not in d}


def on_low_wall(trip, at):
    return not any(high > POSTER and x0 - CM <= at[0] <= x1 + CM and y0 - CM <= at[1] <= y1 + CM for x0, y0, x1, y1, high, *_ in trip["shell"])


def hung(trip):
    """Each picture in the trip, and the spot on the wall behind it."""
    edge = {"N": 3, "E": 2, "S": 1, "W": 0}
    backs = {f"Piece{i}_art": (p["wall"], p["rect"]) for i, p in enumerate(trip["furniture"]) if p["type"] == "art"}
    spots = {n: (middle(r)[0], r[edge[wall]]) if wall in "NS" else (r[edge[wall]], middle(r)[1]) for n, (wall, r) in backs.items()}
    return spots | {f"Decor{i}_poster": d["at"] for i, d in enumerate(trip["decor"]) if d["type"] == "poster"}


def house_mistakes(objects, trip, view):
    if "real" in trip and "shell" not in trip:
        return sim_mistakes(objects, trip) + house_mistakes(objects, as_home(trip, view), view)
    wrong = [f"{n} is in the scene but not in the trip" for n in sorted(set(objects) - names(trip)) if not objects[n]["light"] and n != "Ground"]
    wrong += [f"{n} is in the trip but not in the scene" for n in sorted(names(trip) - set(objects))]
    for name, want in boxes(trip).items():
        x0, y0, z0, x1, y1, z1 = objects[name]["box"] if name in objects else [math.nan] * 6
        far = max(abs(g - w) for g, w in zip([x0, y0, x1, y1, z0, z1], want) if w is not None)
        if not far <= CM:
            wrong.append(f"{name} is {100 * far:.1f} cm off its box in the trip")
    wrong += [f"{n} faces the wrong way" for n, turn in turns(trip).items() if n in objects and turned(objects[n]["turn"], turn) > AIM]
    taken_down = {n for n, at in hung(trip).items() if on_low_wall(trip, at)}
    wrong += [f"{n} is hidden from the camera" for n, o in objects.items() if o["hidden"] and n not in taken_down]
    wrong += [f"{n} is shown with no wall behind it" for n, o in objects.items() if n in taken_down and not o["hidden"]]
    for i, d in enumerate(trip["decor"]):
        got = objects.get(f"Decor{i}_{d['type']}")
        if got and "on" in d:
            x0, y0, x1, y1 = host = trip["furniture"][d["on"]]["rect"]
            gx0, gy0, bottom, gx1, gy1, top = got["box"]
            under = span(trip["furniture"][d["on"]])[1]
            if off(got["at"][:2], middle(host)) > CM or ("model" in d and abs(bottom - under) > CM) or min(gx0 - x0, gy0 - y0, x1 - gx1, y1 - gy1) < -CM:
                wrong.append(f"Decor{i}_{d['type']} is not on Piece{d['on']}")
            if (d["type"] not in SHELVED or "model" in d) and off([bottom, top], [under, under + d["height"]]) > CM:
                wrong.append(f"Decor{i}_{d['type']} is {100 * (top - bottom):.1f} cm tall and {100 * (bottom - under):.1f} cm off the top it stands on, the trip says {100 * d['height']:.1f} cm tall")
        elif got and "at" in d and off(got["at"], [*d["at"], POSTER]) > CM:
            wrong.append(f"Decor{i}_{d['type']} is not where the trip hangs it")
    if "Nest" in objects and off(objects["Nest"]["at"][:2], trip["nest"]) > CM:
        wrong.append("Nest is not where the trip has it")
    elif "Nest" in objects and off(objects["Nest"]["box"], [v + at for corner in dock_size() for v, at in zip(corner, (*trip["nest"], 0), strict=True)]) > CM:
        wrong.append("something hangs on the Nest that isn't her dock")
    solid = [(n, o["box"]) for n, o in objects.items() if n.startswith(("Wall", "Piece")) and o["box"][2] < UNDER]
    for i, (x0, y0, x1, y1) in enumerate(trip["doors"]):
        wrong += [f"{n} blocks door {i}" for n, b in solid if min(b[3], x1) - max(b[0], x0) > CM and min(b[4], y1) - max(b[1], y0) > CM]
    return wrong


def moving_mistakes(frame, now, trip, speed, radius):
    wrong, objects = [], now["objects"]
    x, y, turn = saved(np.column_stack([np.array(trip["path"])[:, :2], np.unwrap(np.array(trip["path"])[:, 2])]), frame, speed)
    her = objects["Belfy"]
    if off(her["at"], [x, y, HIGH]) > CM or turned(her["turn"], turn) > AIM:
        wrong.append(f"frame {frame}: Belfy is not where she flew")
    if turned(her["eyes"], turn) > AIM:
        wrong.append(f"frame {frame}: Belfy's eyes don't point the way she flew")
    if abs(her["size"][0] - 2 * radius) > CM:
        wrong.append(f"frame {frame}: Belfy is {her['size'][0]:.2f} m long, the body that flew is {2 * radius:.2f} m")
    for i, p in enumerate(trip.get("people", [])):
        got, (short, tall) = objects.get(f"Person{i}"), TALL[p["pose"]]
        if not got:
            continue
        if not short <= got["box"][5] - p["lift"] <= tall:
            wrong.append(f"frame {frame}: Person{i} is {got['box'][5] - p['lift']:.2f} m tall")
        if got["mood"] != FACES.get(p.get("mood"), p.get("mood", "neutral")):
            wrong.append(f"frame {frame}: Person{i} looks {got['mood']}, the trip says {p['mood']}")
        if off(got["sweater"], sweater(p.get("look", "ab"[i % 2]))) > CM:
            wrong.append(f"frame {frame}: Person{i} doesn't look like person {p.get('look', 'ab'[i % 2])}")
        if "walks" in trip:
            walk = np.array([w[i] for w in trip["walks"]])
            *spot, turn = saved(np.column_stack([walk[:, :2], np.unwrap(walk[:, 2])]), frame, speed)
            ways = either_way(walk[:, 2], turn, frame, speed)
        else:
            spot, ways = p["at"], [p["turn"]]
        if off(got["at"], [*spot, p["lift"]]) > CM or min(turned(got["turn"], way) for way in ways) > AIM:
            wrong.append(f"frame {frame}: Person{i} is not where the trip has them")
        elif off(middle([*got["box"][:2], *got["box"][3:5]]), spot if "walks" in trip else middle(p["rect"])) > STRIDE:
            wrong.append(f"frame {frame}: Person{i}'s body is not at their own spot")
    eye = now["camera"]
    wrong += [f"frame {frame}: the camera is inside {n}" for n, o in objects.items()
              if n.startswith(("Wall", "Piece")) and all(lo - CM <= e <= hi + CM for lo, e, hi in zip(o["box"][:3], eye, o["box"][3:]))]
    return wrong


def stiff_mistakes(frames, trip, speed):
    """Someone who walks must move their feet, not slide along in one pose."""
    wrong = []
    for i in range(len(trip.get("people", [])) if "walks" in trip else 0):
        spots, steps = [w[i][:2] for w in trip["walks"]], []
        for frame, now in frames.items():
            k, got = int(int(frame) * speed / FPS / STEP), now["objects"].get(f"Person{i}")
            if got and k + 1 < len(spots) and math.dist(spots[k], spots[k + 1]) > CM:
                c, s = math.cos(got["turn"]), math.sin(got["turn"])
                steps.append([w for x, y, _ in got["feet"] for w in ((x - got["at"][0]) * c + (y - got["at"][1]) * s, (y - got["at"][1]) * c - (x - got["at"][0]) * s)])
        if len(steps) > 2 and np.ptp(steps, axis=0).max() < STIFF:
            wrong.append(f"Person{i} slides along with stiff legs")
    return wrong


def caption_mistakes(frame, now, trip, speed, words):
    said, whole = "  ".join(now["caption"]), (len(trip["path"]) - 1) * STEP
    seconds = min(frame * speed / FPS, whole)
    must = [*words[:1], f"{int(seconds + 1e-6) // 60}:{int(seconds + 1e-6) % 60:02d} of", *["pretend eyes"] * pretend(trip)]
    must += [ENDINGS[not trip["landed"]]] if seconds >= whole - 1e-6 else ["simulator time" if speed == 1 else f"simulator time at {speed:g}x"]
    lies = [x for x in (*ENDINGS, "real speed", *["simulator time at"] * (speed == 1)) if x in said and x not in must]
    return [f"frame {frame}: the caption doesn't say '{m}'" for m in must if m not in said] + [f"frame {frame}: the caption says {x}" for x in lies] \
        + [f"frame {frame}: '{x}' runs off its plate" for x in now["spilled"]] + [f"frame {frame}: the letters are too small for a phone"] * (now["letters"] < READABLE)


def card_mistakes(card, trip, words, lamps):
    must = [*words, *HELP, f"her {HIGH} m height is made up for the film", "Brain: ", "Senses: ", *(trip[k].rstrip(".") for k in ("brain", "senses", "left_out") if k in trip)]
    must += [f"Home: {trip['real']['name']}", trip["real"]["credits"]] if "real" in trip else [f"Practice house {trip['seed']}", f"level {trip['level']}"]
    must += ["Her face reading is NOT REAL: pretend eyes"] * pretend(trip) + ["the soft light in the rooms"] * lamps
    must += [f"The wait for a full battery is left out at {int(k * STEP) // 60}:{int(k * STEP) % 60:02d} on the clock, and no charging dock is built yet" for k in waits(trip)]
    rules, said = (re.sub(r"\bperson \d+", "person", words) for words in (trip.get("rules", "").rstrip("."), card))
    return [f"the proof card doesn't say '{m}'" for m in must if m not in card] + ["the proof card doesn't say the rules of the day"] * (rules not in said) + ["the proof card calls the simulator's speed real"] * ("real speed" in card)


def mistakes(got, trip, speed=1, radius=0.30, words=()):
    house, lamps = trip if "real" in trip else as_home(trip, got["view"]), any(n.startswith("RoomGlow") for now in got["frames"].values() for n in now["objects"])
    wrong = list(dict.fromkeys(m for now in got["frames"].values() for m in house_mistakes(now["objects"], house, got["view"]))) + card_mistakes(got["card"], trip, words, lamps)
    trip = as_home(trip, got["view"])
    wrong += stiff_mistakes(got["frames"], trip, speed)
    for frame, now in got["frames"].items():
        wrong += moving_mistakes(int(frame), now, trip, speed, radius) + caption_mistakes(int(frame), now, trip, speed, words)
    blocked = [f for f, now in got["frames"].items() if not now["sees_her"] or (math.dist(now["objects"]["Belfy"]["at"][:2], trip["nest"]) < 1 and not now["sees_nest"])]
    if len(blocked) > 0.1 * len(got["frames"]):
        wrong.append(f"something hides her or her nest from the camera at frames {', '.join(blocked)}")
    if got["draws_on"] != ["OPTIX"]:
        wrong.append(f"it renders on {got['draws_on']}, not only the graphics card")
    return wrong


def main():
    trip, options = sys.argv[1], sys.argv[2:]
    given = dict(itertools.pairwise(options))
    speed = float(given.get("--speed", 1))
    found = mistakes(scene(trip, *options, speed=speed), json.loads(pathlib.Path(trip).read_text(encoding="utf-8")), speed, 0.3487 if "parts" in options else 0.30, owed(trip, given.get("--results")))
    print("\n".join(found) or f"no mistakes: {trip} at {SAMPLES} frames")
    sys.exit(bool(found))


if __name__ == "__main__":
    main()
