"""Reads a film's scene back out of Blender and lists everything that isn't where the saved trip says.

Run: python sim/blender/tests/film_check.py TRIP.json [any film.py option, such as --results FILE or --body parts]
"""
import json
import math
import pathlib
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from plan_house import as_home, span

ROOT = pathlib.Path(__file__).resolve().parents[3]
BLENDER = pathlib.Path("C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe")
SCRIPT = ROOT / "sim" / "blender" / "film.py"
CM, FPS, STEP, HIGH, POSTER, STRIDE = 0.01, 30, 0.1, 1.25, 1.2, 0.2
SAMPLES, UNDER = 20, 1.65


def run(trip, *options):
    assert BLENDER.exists(), f"put portable Blender at {BLENDER}"
    return subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(SCRIPT), "--", "--trip", str(trip), *map(str, options)],
                          check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)


def frames_of(trip, speed=1):
    last = int((len(trip["path"]) - 1) * STEP * FPS / speed)
    return sorted({round(last * k / (SAMPLES - 1)) for k in range(SAMPLES)})


def scene(trip_file, *options, speed=1, frames=None):
    trip = json.loads(pathlib.Path(trip_file).read_text(encoding="utf-8"))
    done = run(trip_file, *options, "--speed", speed, "--check", ",".join(map(str, frames or frames_of(trip, speed))))
    lines = [x for x in done.stdout.splitlines() if x.startswith("SCENE ")]
    assert done.returncode == 0 and lines, done.stdout[-3000:] + done.stderr[-3000:]
    return json.loads(lines[0][len("SCENE "):])


def saved(rows, frame, speed):
    """What the saved steps say at this frame, blended between the two nearest steps."""
    rows = np.array(rows, float)
    return [float(np.interp(frame * speed / FPS / STEP, range(len(rows)), column)) for column in rows.T]


def off(got, want):
    return max(abs(g - w) for g, w in zip(got, want, strict=True))


def turned(got, want):
    return abs(math.remainder(got - want, math.tau))


def middle(rect):
    return [(rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2]


def names(trip):
    listed = {"Belfy", "Nest", "Camera"} | {f"Floor{i}" for i in range(len(trip["rooms"]) + len(trip["doors"]))} | {f"Wall{i}" for i in range(len(trip["shell"]))}
    listed |= {f"Glass{i}" for i in range(len(trip.get("glass", [])))}
    listed |= {f"Piece{i}_{p['type']}" for i, p in enumerate(trip["furniture"])} | {f"Decor{i}_{d['type']}" for i, d in enumerate(trip["decor"])}
    return listed | {f"Person{i}" for i in range(len(trip.get("people", [])))}


def boxes(trip):
    """Each thing with a size in the trip, as name -> [x0, y0, x1, y1, bottom, top], None where the trip gives no number."""
    want = {f"Floor{i}": [*r, None, 0] for i, r in enumerate(trip["rooms"] + trip["doors"])}
    for name, slabs in (("Wall", trip["shell"]), ("Glass", trip.get("glass", []))):
        want |= {f"{name}{i}": [*w[:4], w[5] if len(w) > 5 else 0, w[4]] for i, w in enumerate(slabs)}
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


def hangs(box, walls):
    (x, y), near = middle([*box[:2], *box[3:5]]), min(box[3] - box[0], box[4] - box[1]) / 2 + CM
    return any(b[5] > box[2] and b[0] - near <= x <= b[3] + near and b[1] - near <= y <= b[4] + near for b in walls)


def house_mistakes(objects, trip):
    if "real" in trip and "shell" not in trip:
        return sim_mistakes(objects, trip) + house_mistakes(objects, as_home(trip))
    wrong = [f"{n} is in the scene but not in the trip" for n in sorted(set(objects) - names(trip)) if not objects[n]["light"]]
    wrong += [f"{n} is in the trip but not in the scene" for n in sorted(names(trip) - set(objects))]
    for name, want in boxes(trip).items():
        x0, y0, z0, x1, y1, z1 = objects[name]["box"] if name in objects else [math.nan] * 6
        far = max(abs(g - w) for g, w in zip([x0, y0, x1, y1, z0, z1], want) if w is not None)
        if not far <= CM:
            wrong.append(f"{name} is {100 * far:.1f} cm off its box in the trip")
    for i, d in enumerate(trip["decor"]):
        got = objects.get(f"Decor{i}_{d['type']}")
        if got and "on" in d:
            top = span(trip["furniture"][d["on"]])[1]
            if "real" in trip and off([got["box"][2], got["box"][5]], [top, top + d["height"]]) > CM:
                wrong.append(f"Decor{i}_{d['type']} goes from {got['box'][2]:.2f} to {got['box'][5]:.2f} m, in the trip it goes from {top:.2f} to {top + d['height']:.2f} m")
            x0, y0, x1, y1 = host = trip["furniture"][d["on"]]["rect"]
            gx0, gy0, _, gx1, gy1, _ = got["box"]
            if off(got["at"][:2], middle(host)) > CM or min(gx0 - x0, gy0 - y0, x1 - gx1, y1 - gy1) < -CM:
                wrong.append(f"Decor{i}_{d['type']} is not on Piece{d['on']}")
        elif got and "at" in d and off(got["at"], [*d["at"], POSTER]) > CM:
            wrong.append(f"Decor{i}_{d['type']} is not where the trip hangs it")
    walls = [o["box"] for n, o in objects.items() if n.startswith("Wall")]
    wrong += [f"{n} is {'shown with no wall behind it' if o['shown'] else 'hidden on a wall you can see'}" for n, o in objects.items()
              if n.endswith(("_art", "_poster")) and o["shown"] != hangs(o["box"], walls)]
    if "Nest" in objects and off(objects["Nest"]["at"][:2], trip["nest"]) > CM:
        wrong.append("Nest is not where the trip has it")
    solid = [(n, o["box"]) for n, o in objects.items() if n.startswith(("Wall", "Piece")) and o["box"][2] < UNDER]
    for i, (x0, y0, x1, y1) in enumerate(trip["doors"]):
        wrong += [f"{n} blocks door {i}" for n, b in solid if min(b[3], x1) - max(b[0], x0) > CM and min(b[4], y1) - max(b[1], y0) > CM]
    return wrong


def moving_mistakes(frame, now, trip, speed, radius):
    wrong, objects = [], now["objects"]
    x, y, turn = saved(np.column_stack([np.array(trip["path"])[:, :2], np.unwrap(np.array(trip["path"])[:, 2])]), frame, speed)
    her = objects["Belfy"]
    if off(her["at"], [x, y, HIGH]) > CM or turned(her["turn"], turn) > 0.02:
        wrong.append(f"frame {frame}: Belfy is not where she flew")
    if abs(her["size"][0] - 2 * radius) > CM:
        wrong.append(f"frame {frame}: Belfy is {her['size'][0]:.2f} m long, the body that flew is {2 * radius:.2f} m")
    for i, p in enumerate(trip.get("people", [])):
        got = objects[f"Person{i}"]
        if "walks" in trip:
            walk = np.array([w[i] for w in trip["walks"]])
            *spot, turn = saved(np.column_stack([walk[:, :2], np.unwrap(walk[:, 2])]), frame, speed)
        else:
            spot, turn = p["at"], p["turn"]
        if off(got["at"], [*spot, p["lift"]]) > CM or turned(got["turn"], turn) > 0.02:
            wrong.append(f"frame {frame}: Person{i} is not where the trip has them")
        elif off(middle([*got["box"][:2], *got["box"][3:5]]), spot if "walks" in trip else middle(p["rect"])) > STRIDE:
            wrong.append(f"frame {frame}: Person{i}'s body is not at their own spot")
    eye = now["camera"]
    wrong += [f"frame {frame}: the camera is inside {n}" for n, o in objects.items()
              if n.startswith(("Wall", "Piece")) and all(lo - CM <= e <= hi + CM for lo, e, hi in zip(o["box"][:3], eye, o["box"][3:]))]
    return wrong


def caption_mistakes(frame, now, trip, speed):
    said, seconds = " ".join(now["caption"]), int(min(frame * speed / FPS, (len(trip["path"]) - 1) * STEP))
    must = ["Simulator, real saved flight", f"House {trip['seed']}", f"level {trip['level']}", f"{seconds // 60}:{seconds % 60:02d} of", "Brain: ", "Senses: ",
            "real speed" if speed == 1 else f"{speed:g}x real speed"]
    lies = re.findall(r"[\d.]+x real speed", said) if speed == 1 else []
    return [f"frame {frame}: the caption doesn't say '{m}'" for m in must if m not in said] + [f"frame {frame}: the caption says {x}" for x in lies]


def mistakes(got, trip, speed=1, radius=0.30):
    first = got["frames"][min(got["frames"], key=int)]
    wrong = house_mistakes(first["objects"], trip)
    trip = as_home(trip)
    for frame, now in got["frames"].items():
        wrong += moving_mistakes(int(frame), now, trip, speed, radius) + caption_mistakes(int(frame), now, trip, speed)
    blocked = [f for f, now in got["frames"].items() if not now["sees_her"] or (math.dist(now["objects"]["Belfy"]["at"][:2], trip["nest"]) < 1 and not now["sees_nest"])]
    if len(blocked) > 0.1 * len(got["frames"]):
        wrong.append(f"something hides her or her nest from the camera at frames {', '.join(blocked)}")
    if got["draws_on"] != ["OPTIX"]:
        wrong.append(f"it renders on {got['draws_on']}, not only the graphics card")
    return wrong


def main():
    trip, options = sys.argv[1], sys.argv[2:]
    speed = float(options[options.index("--speed") + 1]) if "--speed" in options else 1
    found = mistakes(scene(trip, *options, speed=speed), json.loads(pathlib.Path(trip).read_text(encoding="utf-8")), speed, 0.3487 if "parts" in options else 0.30)
    print("\n".join(found) or f"no mistakes: {trip} at {SAMPLES} frames")
    sys.exit(bool(found))


if __name__ == "__main__":
    main()
