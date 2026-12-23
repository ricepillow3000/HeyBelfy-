"""Tests her real reader (sim/eyes) on the film people's faces and prints true face against answer.

python sim/blender/tests/face_table.py --shape --out DIR     look a at 3 camera spots, for shaping the faces
python sim/blender/tests/face_table.py --out DIR --keep DIR     look b, once, after the faces are frozen, then it saves the table and a sheet of right and wrong pictures
The room is a real apartment (sim/runs/film/real_homes). The kitchen has no model yet, so it is left out. Bright is the film's own light, dim is a tenth of it.
"""
import argparse
import itertools
import json
import math
import pathlib
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "sim" / "blender"))
import her_eyes

HOUSE = ROOT / "sim" / "runs" / "film" / "real_homes" / "site85_10aa8e7b.json"
RIGHT = {"happy": "happy", "sad": "sad", "plain": "neutral", "surprised": "surprised", "tired": None}
SPOT = [4.5, 14.1]
SHAPE = [(0.8, 0, 1.0), (1.3, 15, 1.0), (1.0, 30, 1.0)]
DISTANCES, ANGLES, LIGHTS = (0.6, 1.0, 1.5, 2.0), (0, 10, 25, 40), (1.0, 0.1)
WORDS = ("happy", "sad", "neutral", "surprised", "angry", "disgust", "fearful", "no face")


def shot(look, mood, away, angle, light, folder):
    return {"eye": [SPOT[0], SPOT[1] - away, math.pi / 2], "people": [{"look": look, "mood": mood, "pose": "stand", "at": [*SPOT, math.radians(angle)]}],
            "light": light, "out": str(folder / f"{look}_{mood}_{away}m_{angle}deg_{'bright' if light == 1 else 'dim'}.png"), "mood": mood, "away": away, "angle": angle, "room": "bright" if light == 1 else "dim"}


def room():
    house = json.loads(HOUSE.read_text(encoding="utf-8"))
    house["real"]["furniture"] = [f for f in house["real"]["furniture"] if f["type"] not in ("kitchen", "sink")]
    house["real"]["decor"] = []
    return house


def table(rows, key, names):
    lines = [f"| {key} | right | " + " | ".join(WORDS) + " |", "|---" * (len(WORDS) + 2) + "|"]
    for name in names:
        mine = [(s, a["raw"] or "no face") for s, a in rows if s[key] == name]
        got, judged = Counter(word for _, word in mine), [word == RIGHT[s["mood"]] for s, word in mine if RIGHT[s["mood"]]]
        lines.append(f"| {name} | {f'{sum(judged)}/{len(judged)}' if judged else 'no word for it'} | " + " | ".join(str(got[w]) for w in WORDS) + " |")
    return "\n".join(lines)


def grid(rows, mood):
    lines = [f"| {mood}, metres away | " + " | ".join(f"{a} degrees" for a in ANGLES) + " |", "|---" * (len(ANGLES) + 1) + "|"]
    for away in DISTANCES:
        cells = [", ".join(f"{s['room']} {a['raw'] or 'no face'}" for s, a in rows if (s["mood"], s["away"], s["angle"]) == (mood, away, angle)) for angle in ANGLES]
        lines.append(f"| {away} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def report(rows):
    judged = [r for r in rows if RIGHT[r[0]["mood"]]]
    right = sum(a["raw"] == RIGHT[s["mood"]] for s, a in judged)
    parts = [f"{len(rows)} pictures of look {rows[0][0]['people'][0]['look']}. Right: {right} of {len(judged)} that she has a word for.", table(rows, "mood", RIGHT)]
    parts += [table(rows, key, names) for key, names in (("away", DISTANCES), ("angle", ANGLES), ("room", ("bright", "dim")))]
    return "\n\n".join(parts + [grid(rows, mood) for mood in RIGHT]) + "\n"


def sheet(rows, out):
    """The first 5 right and first 5 wrong pictures of each face she has a word for, in the order they were made."""
    import cv2
    import numpy as np
    lines = []
    for mood in [m for m in RIGHT if RIGHT[m]]:
        for good in (True, False):
            tiles = []
            for s, a in [(s, a) for s, a in rows if s["mood"] == mood and (a["raw"] == RIGHT[mood]) == good][:5]:
                tile = cv2.resize(cv2.imread(s["out"])[:440], (240, 220), interpolation=cv2.INTER_AREA)
                for i, words in enumerate((f"{mood}: she says {a['raw'] or 'no face'}", f"{s['away']} m, {s['angle']} deg, {s['room']}")):
                    cv2.putText(tile, words, (6, 186 + 20 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255) if good else (90, 90, 255), 1, cv2.LINE_AA)
                tiles.append(tile)
            lines.append(np.hstack(tiles + [np.full((220, 240, 3), 40, np.uint8)] * (5 - len(tiles))))
    cv2.imwrite(str(out), np.vstack(lines))
    out.with_name(out.name + ".proof.txt").write_text("\n".join(
        ["made by: python sim/blender/tests/face_table.py --out DIR --keep sim/runs/faces/film", "from: sim/godot/models/film/person_b.glb", "from: sim/eyes/eyes.py", f"from: {HOUSE.relative_to(ROOT).as_posix()}",
         "shows: for each face, a row she read right in white words, then a row she read wrong in red words. The first 5 of each, not picked."]) + "\n", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shape", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep")
    a = ap.parse_args()
    folder = pathlib.Path(a.out).resolve()
    spots = SHAPE if a.shape else itertools.product(DISTANCES, ANGLES, LIGHTS)
    shots = [shot("a" if a.shape else "b", mood, *spot, folder) for spot in spots for mood in RIGHT]
    rows = list(zip(shots, her_eyes.see(room(), shots), strict=True))
    if a.shape:
        for s, answer in rows:
            print(pathlib.Path(s["out"]).stem, json.dumps(answer))
    print(table(rows, "mood", RIGHT) if a.shape else report(rows))
    if a.keep:
        keep = pathlib.Path(a.keep)
        keep.mkdir(parents=True, exist_ok=True)
        (keep / "table.md").write_text(report(rows), encoding="utf-8", newline="\n")
        (keep / "answers.json").write_text("[\n" + ",\n".join(json.dumps({k: s[k] for k in ("mood", "away", "angle", "room")} | a) for s, a in rows) + "\n]\n", newline="\n")
        sheet(rows, keep / "right_and_wrong.png")


if __name__ == "__main__":
    main()
