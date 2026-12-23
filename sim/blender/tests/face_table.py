"""Tests her real reader (sim/eyes) on the film people's faces and prints true face against answer.

python sim/blender/tests/face_table.py --shape --out DIR     look a at 3 camera spots, for shaping the faces
python sim/blender/tests/face_table.py --out DIR --keep DIR     the one test, planned in sim/runs/faces/PREREG.md round 3. It saves every answer, the report and a sheet of right and wrong pictures
Both rooms are real apartments (sim/runs/film/real_homes). The kitchen has no model yet, so it is left out. Bright is the film's own light, dim is 3 tenths of it.
"""
import argparse
import itertools
import json
import math
import pathlib
import sys
from collections import Counter
from statistics import median

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "sim" / part) for part in ("blender", "eyes", "runs/faces")]
import her_eyes
from faces import wilson

RIGHT = {"happy": "happy", "sad": "sad", "plain": "neutral", "surprised": "surprised", "tired": None}
JUDGED = [mood for mood in RIGHT if RIGHT[mood]]
WORDS = ("happy", "sad", "neutral", "surprised", "angry", "disgust", "fearful", "no face")
SHAPE = {"house": "site85_10aa8e7b", "spot": [4.5, 14.1], "heading": 90, "looks": "a", "poses": ("stand",), "views": [(0.8, 0, 1.0), (1.3, 15, 1.0), (1.0, 30, 1.0)]}
DISTANCES, ANGLES, LIGHTS = (0.9, 1.4, 1.85), (-35, -20, -5, 20), (1.0, 0.3)
TEST = {"house": "site210_3c3b1d6c", "spot": [4.4, 6.8], "heading": 0, "looks": "ab", "poses": ("stand", "sit"), "views": list(itertools.product(DISTANCES, ANGLES, LIGHTS))}
HALF_DRAWN = {"away": (0.6, 1.0, 1.5, 2.0), "angle": (0, 10, 25, 40)}
SURE = ((0.0, 0.6), (0.6, 0.9), (0.9, 1.01))


def shots(plan, folder="."):
    (x, y), heading, out = plan["spot"], math.radians(plan["heading"]), []
    for look, pose, (away, angle, light), mood in itertools.product(plan["looks"], plan["poses"], plan["views"], RIGHT):
        room = "bright" if light == 1 else "dim"
        out.append({"eye": [x - away * math.cos(heading), y - away * math.sin(heading), heading], "people": [{"look": look, "mood": mood, "pose": pose, "at": [x, y, heading - math.pi / 2 + math.radians(angle)]}],
                    "light": light, "out": str(pathlib.Path(folder) / f"{look}_{pose}_{mood}_{away}m_{angle}deg_{room}.png"), "look": look, "pose": pose, "mood": mood, "away": away, "angle": angle, "room": room})
    return out


def room_of(plan):
    house = json.loads((ROOT / "sim" / "runs" / "film" / "real_homes" / f"{plan['house']}.json").read_text(encoding="utf-8"))
    house["real"]["furniture"] = [f for f in house["real"]["furniture"] if f["type"] not in ("kitchen", "sink")]
    house["real"]["decor"] = []
    return house


def right(rows):
    return sum(a["raw"] == RIGHT[s["mood"]] for s, a in rows)


def readable(rows):
    return wilson(right(rows), len(rows))[0] > 0.5


def table(rows, key, names):
    lines = [f"| {key} | right | " + " | ".join(WORDS) + " |", "|---" * (len(WORDS) + 2) + "|"]
    for name in names:
        mine = [(s, a) for s, a in rows if s[key] == name]
        got, judged = Counter(a["raw"] or "no face" for _, a in mine), [(s, a) for s, a in mine if RIGHT[s["mood"]]]
        lines.append(f"| {name} | {f'{right(judged)}/{len(judged)}' if judged else 'no word for it'} | " + " | ".join(str(got[w]) for w in WORDS) + " |")
    return "\n".join(lines)


def bar(rows):
    lines = ["| person | true face | she read it right | 95% range | readable? |", "|---|---|---|---|---|"]
    for look, mood in itertools.product(sorted({s["look"] for s, _ in rows}), RIGHT):
        mine = [(s, a) for s, a in rows if (s["look"], s["mood"]) == (look, mood)]
        if mine and RIGHT[mood]:
            low, high = wilson(right(mine), len(mine))
            lines.append(f"| {look} | {mood} | {right(mine)}/{len(mine)} | {100 * low:.1f}% to {100 * high:.1f}% | {'yes' if readable(mine) else 'no'} |")
        elif mine:
            lines.append(f"| {look} | {mood} | no word for it | | no |")
    return "\n".join(lines)


def sure(rows):
    lines = ["| how sure she was | pictures | right |", "|---|---|---|"]
    found = [(s, a) for s, a in rows if a["raw"]]
    for low, high in SURE:
        mine = [(s, a) for s, a in found if low <= a["score"] < high]
        lines.append(f"| {low:.1f} to {min(high, 1.0):.1f} | {len(mine)} | {right(mine)} |")
    middles = [f"{word} {median(scores):.2f}" for word, scores in (("right", [a["score"] for s, a in found if a["raw"] == RIGHT[s["mood"]]]), ("wrong", [a["score"] for s, a in found if a["raw"] != RIGHT[s["mood"]]])) if scores]
    return "\n".join(lines) + f"\n\nThe middle score when she was {' and when she was '.join(middles)}. She found no face in {len(rows) - len(found)} of {len(rows)}."


def brain_word(rows):
    words = ("happy", "sad", "neutral", "no_face")
    lines = ["| true face | " + " | ".join(words) + " |", "|---" * (len(words) + 1) + "|"]
    for mood in RIGHT:
        got = Counter(a["feeling"] for s, a in rows if s["mood"] == mood)
        lines.append(f"| {mood} | " + " | ".join(str(got[w]) for w in words) + " |")
    return "\n".join(lines)


def report(rows):
    judged = [(s, a) for s, a in rows if RIGHT[s["mood"]]]
    parts = [f"{len(rows)} pictures. Right: {right(judged)} of {len(judged)} that she has a word for. Always giving one answer gets {len(judged) // len(JUDGED)}.",
             "## The bar", bar(rows), "## The mix-up table, all pictures", table(rows, "mood", RIGHT)]
    for look in TEST["looks"]:
        parts += [f"## The mix-up table, person {look}", table([(s, a) for s, a in rows if s["look"] == look], "mood", RIGHT)]
    for key, names in (("pose", TEST["poses"]), ("away", DISTANCES), ("angle", ANGLES), ("room", ("bright", "dim"))):
        parts += [f"## By {key}, tired left out", table(judged, key, names)]
    return "\n\n".join([*parts, "## How sure she was, tired left out", sure(judged), "## The one word her brain gets", brain_word(rows)]) + "\n"


def spread(rows, count=5):
    return [rows[i * len(rows) // count] for i in range(count)] if len(rows) > count else rows


def sheet(rows, out):
    import cv2
    import numpy as np
    lines = []
    for mood in JUDGED:
        for good in (True, False):
            tiles = []
            for s, a in spread([(s, a) for s, a in rows if s["mood"] == mood and (a["raw"] == RIGHT[mood]) == good]):
                tile = cv2.resize(cv2.imread(s["out"])[:440], (240, 220), interpolation=cv2.INTER_AREA)
                for i, words in enumerate((f"{mood}: she says {a['raw'] or 'no face'}", f"{s['look']} {s['pose']}, {s['away']} m, {s['angle']} deg, {s['room']}")):
                    cv2.putText(tile, words, (6, 186 + 20 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255) if good else (90, 90, 255), 1, cv2.LINE_AA)
                tiles.append(tile)
            lines.append(np.hstack(tiles + [np.full((220, 240, 3), 40, np.uint8)] * (5 - len(tiles))))
    cv2.imwrite(str(out), np.vstack(lines))
    out.with_name(out.name + ".proof.txt").write_text("\n".join(
        ["made by: python sim/blender/tests/face_table.py --out DIR --keep sim/runs/faces/film", *(f"from: sim/godot/models/film/person_{look}{pose}.glb" for look in "ab" for pose in ("", "_sit")), "from: sim/eyes/eyes.py", f"from: sim/runs/film/real_homes/{TEST['house']}.json",
         "shows: for each face, a row she read right in white words, then a row she read wrong in red words. 5 of each, evenly spaced through the list, not picked."]) + "\n", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shape", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep")
    a = ap.parse_args()
    plan = SHAPE if a.shape else TEST
    todo = shots(plan, pathlib.Path(a.out).resolve())
    rows = list(zip(todo, her_eyes.see(room_of(plan), todo), strict=True))
    if a.shape:
        for s, answer in rows:
            print(pathlib.Path(s["out"]).stem, json.dumps(answer))
    print(table(rows, "mood", RIGHT) if a.shape else report(rows))
    if a.keep:
        keep = pathlib.Path(a.keep)
        keep.mkdir(parents=True, exist_ok=True)
        (keep / "report.md").write_text(report(rows), encoding="utf-8", newline="\n")
        (keep / "answers.json").write_text("[\n" + ",\n".join(json.dumps({k: s[k] for k in ("look", "pose", "mood", "away", "angle", "room")} | a) for s, a in rows) + "\n]\n", newline="\n")
        sheet(rows, keep / "right_and_wrong.png")


if __name__ == "__main__":
    main()
