"""Reads a film's scene back out of Blender and lists everything that isn't where the saved trip says.

Run: python sim/blender/tests/film_check.py TRIP.json [any film.py option, such as --results FILE or --body parts]
"""
import itertools
import json
import math
import pathlib
import re
import subprocess
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
BLENDER = pathlib.Path("C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe")
SCRIPT = ROOT / "sim" / "blender" / "film.py"
MODELS = ROOT / "sim" / "godot" / "models" / "furniture"
CM, FPS, STEP, HIGH, POSTER, STRIDE, AIM = 0.01, 30, 0.1, 1.25, 1.2, 0.2, 0.02
FACING = {"N": 0.0, "E": -math.pi / 2, "S": math.pi, "W": math.pi / 2}
SHELVED = ("books", "figures")
TALL = {"stand": (1.6, 1.8), "sit": (1.25, 1.45)}
SAMPLES = 20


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
    words = ["Simulator, real saved flight" if all(map(in_git, filter(None, (trip_file, results)))) else "Simulator, not a committed flight"]
    if results:
        told = dict(re.findall(r"(\w+)=(\S*)", pathlib.Path(results).read_text(encoding="utf-8").splitlines()[0]))
        words += ["Hand-written code picks her next stop", "The simulator also tells her exactly where she is", "how fast she goes", "which way she faces"]
        words += [f"where the nest is once it is in view within {float(told['LIDAR_RANGE']):g} m"] if told["PLANNER"] == "map" else ["the whole floor plan with the nest"]
        words += ["which rays hit a person"] * (int(told.get("WALKERS", 0)) > 0)
    return words


def names(trip):
    listed = {"Belfy", "Nest", "Camera"} | {f"Floor{i}" for i in range(len(trip["rooms"]) + len(trip["doors"]))} | {f"Wall{i}" for i in range(len(trip["shell"]))}
    listed |= {f"Piece{i}_{p['type']}" for i, p in enumerate(trip["furniture"])} | {f"Decor{i}_{d['type']}" for i, d in enumerate(trip["decor"])}
    return listed | {f"Person{i}" for i in range(len(trip.get("people", [])))}


def boxes(trip):
    """Each thing with a size in the trip, as name -> [x0, y0, x1, y1, bottom, top], None where the trip gives no number."""
    want = {f"Floor{i}": [*r, None, 0] for i, r in enumerate(trip["rooms"] + trip["doors"])}
    want |= {f"Wall{i}": [*w[:4], 0, w[4]] for i, w in enumerate(trip["shell"])}
    want |= {f"Piece{i}_{p['type']}": [*p["rect"], 0, p["height"]] for i, p in enumerate(trip["furniture"])}
    return want | {f"Decor{i}_{d['type']}": [*d["rect"], 0, None] for i, d in enumerate(trip["decor"]) if "rect" in d}


def walls_of(trip):
    """The wall each thing with a model has its back to."""
    want = {f"Piece{i}_{p['type']}": p["wall"] for i, p in enumerate(trip["furniture"]) if (MODELS / f"{p['type']}.glb").exists()}
    return want | {f"Decor{i}_{d['type']}": trip["furniture"][d["on"]]["wall"] if "on" in d else d["wall"] for i, d in enumerate(trip["decor"]) if "rect" not in d}


def on_low_wall(trip, at):
    return not any(high > POSTER and x0 - CM <= at[0] <= x1 + CM and y0 - CM <= at[1] <= y1 + CM for x0, y0, x1, y1, high in trip["shell"])


def house_mistakes(objects, trip):
    wrong = [f"{n} is in the scene but not in the trip" for n in sorted(set(objects) - names(trip)) if not objects[n]["light"]]
    wrong += [f"{n} is in the trip but not in the scene" for n in sorted(names(trip) - set(objects))]
    for name, want in boxes(trip).items():
        x0, y0, z0, x1, y1, z1 = objects[name]["box"] if name in objects else [math.nan] * 6
        far = max(abs(g - w) for g, w in zip([x0, y0, x1, y1, z0, z1], want) if w is not None)
        if not far <= CM:
            wrong.append(f"{name} is {100 * far:.1f} cm off its box in the trip")
    wrong += [f"{n} faces the wrong way" for n, wall in walls_of(trip).items() if n in objects and turned(objects[n]["turn"], FACING[wall]) > AIM]
    taken_down = {f"Decor{i}_poster" for i, d in enumerate(trip["decor"]) if d["type"] == "poster" and on_low_wall(trip, d["at"])}
    wrong += [f"{n} is hidden from the camera" for n, o in objects.items() if o["hidden"] and n not in taken_down]
    for i, d in enumerate(trip["decor"]):
        got = objects.get(f"Decor{i}_{d['type']}")
        if got and "on" in d:
            x0, y0, x1, y1 = host = trip["furniture"][d["on"]]["rect"]
            gx0, gy0, bottom, gx1, gy1, top = got["box"]
            under = trip["furniture"][d["on"]]["height"]
            if off(got["at"][:2], middle(host)) > CM or min(gx0 - x0, gy0 - y0, x1 - gx1, y1 - gy1) < -CM:
                wrong.append(f"Decor{i}_{d['type']} is not on Piece{d['on']}")
            if d["type"] not in SHELVED and off([bottom, top], [under, under + d["height"]]) > CM:
                wrong.append(f"Decor{i}_{d['type']} is {100 * (top - bottom):.1f} cm tall and {100 * (bottom - under):.1f} cm off the top it stands on, the trip says {100 * d['height']:.1f} cm tall")
        elif got and "at" in d and off(got["at"], [*d["at"], POSTER]) > CM:
            wrong.append(f"Decor{i}_{d['type']} is not where the trip hangs it")
    if "Nest" in objects and off(objects["Nest"]["at"][:2], trip["nest"]) > CM:
        wrong.append("Nest is not where the trip has it")
    solid = [(n, o["box"]) for n, o in objects.items() if n.startswith(("Wall", "Piece"))]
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


def caption_mistakes(frame, now, trip, speed, words):
    said, seconds = " ".join(now["caption"]), int(min(frame * speed / FPS, (len(trip["path"]) - 1) * STEP))
    must = [*words, "her 1.25 m height is made up for the film", f"House {trip['seed']}", f"level {trip['level']}", f"{seconds // 60}:{seconds % 60:02d} of", "Brain: ", "Senses: ",
            "real speed" if speed == 1 else f"{speed:g}x real speed"]
    lies = re.findall(r"[\d.]+x real speed", said) if speed == 1 else []
    return [f"frame {frame}: the caption doesn't say '{m}'" for m in must if m not in said] + [f"frame {frame}: the caption says {x}" for x in lies] \
        + [f"frame {frame}: '{x}' runs off its plate" for x in now["spilled"]]


def mistakes(got, trip, speed=1, radius=0.30, words=()):
    wrong = list(dict.fromkeys(m for now in got["frames"].values() for m in house_mistakes(now["objects"], trip)))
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
