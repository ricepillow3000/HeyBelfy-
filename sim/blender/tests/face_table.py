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
DISTANCES, ANGLES, LIGHTS = (0.6, 0.8, 1.1, 1.4, 1.7, 2.0), (0, 10, 25, 40), (1.0, 0.1)
WORDS = ("happy", "sad", "neutral", "surprised", "angry", "disgust", "fearful", "no face")


def shot(look, mood, away, angle, light, folder):
    return {"eye": [SPOT[0], SPOT[1] - away, math.pi / 2], "people": [{"look": look, "mood": mood, "pose": "stand", "at": [*SPOT, math.radians(angle)]}],
            "light": light, "out": str(folder / f"{look}_{mood}_{away}m_{angle}deg_{'bright' if light == 1 else 'dim'}.png"), "mood": mood, "away": away, "angle": angle}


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
    print(table(rows, "mood", RIGHT))


if __name__ == "__main__":
    main()
