"""Says how well a saved film shows the day's moments, measured with rays in the finished Blender scene and not with film_camera.py's own points.

Run: blender -b HOME.blend --python-exit-code 1 -P sim/blender/shot_report.py -- DAY.json FRAMES
FRAMES are the ones the film was planned with. It looks every half second for 3.5 seconds after each look, nudge, fish, chirp and landing, or until the next look or nudge begins, and prints one JSON line with the share of looks where:
her face or side is toward us with nothing in front of it, the face of the person it is about shows before the hair hides it at 80 degrees from the front, nothing covers more than a fifth of her, and she and her dock are in one picture at a landing.
"""
import json
import math
import pathlib
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from film import first_seen, set_frame, share_shown

SIDE, HAIR, MOMENTS, EACH, FACE, HEAD, MOST = 100, 80, ("look", "nudge", "fish", "chirp", "dock"), 3, 0.12, 1.59, 0.8


def in_picture(spot):
    scene = bpy.context.scene
    x, y, far = world_to_camera_view(scene, scene.camera, Vector(spot))
    return 0 < x < 1 and 0 < y < 1 and far > 0


def faces_us(eye, spot, ahead, side=SIDE):
    return abs(math.remainder(math.atan2(eye.y - spot[1], eye.x - spot[0]) - ahead, math.tau)) <= math.radians(side)


def look(day, belfy, what, who, step):
    set_frame(step * EACH)
    eye, her = bpy.context.scene.camera.matrix_world.translation.copy(), belfy.matrix_world.translation.copy()
    turn = day["path"][step][2]
    shows = in_picture(her) and share_shown(eye, belfy) >= MOST
    seen = {"her not blocked": shows, "her face or side": shows and faces_us(eye, her, turn) and first_seen(eye, her + 0.31 * Vector((math.cos(turn), math.sin(turn), 0))) in ("Belfy", None)}
    if who is not None:
        x, y, faces = day["walks"][step][who]
        ahead = faces - math.pi / 2
        face = Vector((x + FACE * math.cos(ahead), y + FACE * math.sin(ahead), HEAD))
        seen["the person's face"] = in_picture(face) and faces_us(eye, (x, y), ahead, HAIR) and first_seen(eye, face) in (f"Person{who}", None)
    if what == "dock":
        rim = [Vector((day["nest"][0] + 0.28 * c, day["nest"][1] + 0.28 * s, 0.05)) for c, s in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        seen["her and the dock"] = shows and sum(in_picture(spot) and first_seen(eye, spot) in ("Nest", None) for spot in rim) >= 3
    return seen


def main():
    file, frames = sys.argv[sys.argv.index("--") + 1:]
    day, belfy = json.loads(pathlib.Path(file).read_text(encoding="utf-8")), bpy.data.objects["Belfy"]
    asked, found, moments = [tuple(map(int, part.split("-"))) for part in frames.split(",")], {}, []
    visits = [e["step"] for e in day["events"] if e["what"] in ("look", "nudge")]
    for e in day["events"]:
        until = min([e["step"] + 36, *(k for k in visits if k > e["step"] and e["what"] in ("look", "nudge"))])
        steps = [k for k in range(e["step"], until, 5) if any(a <= k * EACH <= b for a, b in asked)]
        if e["what"] in MOMENTS and steps:
            seen = [look(day, belfy, e["what"], e["data"].get("person"), k) for k in steps]
            moments.append([e["step"], e["what"], {name: f"{sum(s[name] for s in seen)}/{len(seen)}" for name in seen[0]}])
            for name in seen[0]:
                found.setdefault(name, []).extend(s[name] for s in seen)
    found["her not blocked, whole film"] = [look(day, belfy, "", None, k)["her not blocked"] for a, b in asked for k in range(-(-a // EACH), b // EACH + 1, 5)]
    print("SHOTS " + json.dumps({"shares": {name: round(sum(v) / len(v), 2) for name, v in found.items()}, "looks": {name: len(v) for name, v in found.items()}, "moments": moments}))


if __name__ == "__main__":
    main()
