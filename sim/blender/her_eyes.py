"""What a camera on Belfy's front sees at one step of a day, and what her real reader (sim/eyes) says about that picture.

Run: python sim/blender/her_eyes.py --day DAY.json --step N --person I --out PICTURE.png
It prints one JSON line. "feeling" and "doing" are the reader's own words, "raw" is which of its 7 feelings scored highest and "score" is how sure it was.
"whose" is the person in the day who stands closest to where the reader saw the face, by its side and how far away it is, so a face that isn't person I's shows.
The camera sits level on her front, 1.25 m up, held upright like a phone, as wide as the reader expects (eyes.FOV_DEG).
People face the way people.py says: turn 0 looks toward -y. They stand or sit still in the picture, their legs don't show a stride.
A film trip only saves the walls near the film camera cut low, so in a practice home she can see over those.
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BLENDER = pathlib.Path("C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe")
HIGH, FRONT, SIZE, SAMPLES, SEAT_LIFT = 1.25, 0.30, (480, 640), 48, 0.15


def camera_at(path_row):
    x, y, heading = path_row[:3]
    return [x + FRONT * math.cos(heading), y + FRONT * math.sin(heading), heading]


def shoot(house, shots, field_of_view):
    """Runs inside Blender: one picture per shot, all in the same house."""
    import bpy
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import film
    import film_people
    import plan_house
    plan_house.LOW_WALL = 99
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    house, scene = plan_house.as_home(house), bpy.context.scene
    film.build_house(house)
    film.add_light(house)
    film.set_render(SAMPLES)
    scene.render.use_motion_blur, scene.cycles.use_animated_seed = False, False
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    cam = scene.camera = film.add("HerCamera", bpy.data.cameras.new("HerCamera"))
    cam.data.sensor_fit, cam.data.angle, cam.data.clip_start = "HORIZONTAL", math.radians(field_of_view), 0.01
    sky = scene.world.node_tree.nodes["Background"].inputs["Strength"]
    sun, bright = bpy.data.objects["Sun"].data, (bpy.data.objects["Sun"].data.energy, sky.default_value)
    lamps = {o.data: o.data.energy for o in bpy.data.objects if o.type == "LIGHT" and o.data != sun}
    for shot in shots:
        rigs = []
        for p in shot["people"]:
            rigs.append(film_people.load(p["look"], p["pose"]))
            film_people.place(rigs[-1], *p["at"], SEAT_LIFT if p["pose"] == "sit" else 0)
            film_people.mood(rigs[-1], p["mood"])
        x, y, heading = shot["eye"]
        cam.location, cam.rotation_euler = (x, y, HIGH), (math.pi / 2, 0, heading - math.pi / 2)
        sun.energy, sky.default_value = (v * shot["light"] for v in bright)
        for lamp, power in lamps.items():
            lamp.energy = power * shot["light"]
        scene.render.filepath = str(pathlib.Path(shot["out"]).resolve())
        bpy.ops.render.render(write_still=True)
        for rig in rigs:
            film_people.remove(rig)


def whose(eye, people, s, c, away):
    x, y, heading = eye
    turn = heading + math.atan2(s, c)
    face = x + away * math.cos(turn), y + away * math.sin(turn)
    off = [math.dist(p["at"][:2], face) for p in people]
    return off.index(min(off))


def read(shots):
    """What the real reader says about each picture."""
    sys.path.insert(0, str(ROOT / "sim" / "eyes"))
    import cv2
    import eyes
    import numpy as np
    reader, answers = eyes.Eyes(), []
    for shot in shots:
        picture = cv2.imread(shot["out"])
        feeling, doing, *where = reader.sense(picture)
        answer = {"feeling": feeling, "doing": doing, "raw": None, "score": 0.0, "whose": None}
        scores = reader.scores(picture)
        if scores is not None:
            sure = np.exp(scores - scores.max())
            answer |= {"raw": eyes.FEELINGS[int(scores.argmax())], "score": round(float(sure.max() / sure.sum()), 3), "whose": whose(shot["eye"], shot["people"], *where)}
        answers.append(answer)
    return answers


def see(house, shots):
    """Draws the shots on the graphics card, then reads them. A shot is {"eye": [x, y, heading], "people": [{"look", "mood", "pose", "at": [x, y, turn]}], "light", "out"}."""
    sys.path.insert(0, str(ROOT / "sim" / "eyes"))
    from eyes import FOV_DEG
    job = pathlib.Path(shots[0]["out"]).resolve().with_suffix(".job.json")
    job.parent.mkdir(parents=True, exist_ok=True)
    for shot in shots:
        pathlib.Path(shot["out"]).unlink(missing_ok=True)
    job.write_text(json.dumps([house, shots, FOV_DEG]))
    done = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", str(job)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    job.unlink()
    if done.returncode or not all(pathlib.Path(shot["out"]).exists() for shot in shots):
        raise SystemExit("Blender made no picture:\n" + done.stdout[-1500:] + done.stderr[-1500:])
    return read(shots)


def shot_of(day, step, out):
    people = [{"look": p["look"], "mood": p["mood"], "at": p["path"][step][:3], "pose": "sit" if p["path"][step][3] == "sit" else "stand"} for p in day["people"]]
    return {"eye": camera_at(day["path"][step]), "people": people, "light": 1.0, "out": str(out)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    ap.add_argument("--step", type=int, required=True)
    ap.add_argument("--person", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    day = json.loads(pathlib.Path(a.day).read_text(encoding="utf-8"))
    shot = shot_of(day, a.step, a.out)
    away = math.dist(shot["eye"][:2], shot["people"][a.person]["at"][:2])
    print(json.dumps({**see(day["house"], [shot])[0], "person": a.person, "true_mood": shot["people"][a.person]["mood"], "distance_m": round(away, 3)}))


if __name__ == "__main__":
    if "--" in sys.argv:
        shoot(*json.loads(pathlib.Path(sys.argv[-1]).read_text()))
    else:
        main()
