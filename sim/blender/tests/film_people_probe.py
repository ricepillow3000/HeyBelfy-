"""Loads the film people the way film.py should, and prints what really shows. test_film_people.py runs it inside Blender."""
import json
import pathlib
import sys

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import film_people as F

jobs = json.loads(pathlib.Path(sys.argv[sys.argv.index("--") + 1]).read_text())
FPS = 30


def seen(rig, only=""):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    out = []
    for obj in F.meshes(rig):
        if not obj.name.startswith(only):
            continue
        shape = obj.evaluated_get(depsgraph)
        mesh = shape.to_mesh()
        co = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", co)
        world = np.array(shape.matrix_world)
        out.append(co.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
        shape.to_mesh_clear()
    return np.concatenate(out)


def box(points):
    return [points.min(0).tolist(), points.max(0).tolist()]


def local(points, x, y, turn):
    c, s = np.cos(turn), np.sin(turn)
    d = points[:, :2] - (x, y)
    return np.c_[d @ (c, s), d @ (-s, c), points[:, 2]]


def face(rig):
    lips, upper, lower = (seen(rig, part) for part in ("Mouth", "LidsUp", "LidsLow"))
    mid = np.abs(lips[:, 0]) < 0.004
    out = lips[:, 0] > lips[:, 0].max() - 0.004
    return {"corner_lift": float(lips[out, 2].mean() - lips[mid, 2].mean()), "eye_open": float(np.median(upper[:, 2]) - np.median(lower[:, 2]))}


def looks():
    out = {}
    for look in F.LOOKS:
        for pose in ("stand", "sit"):
            rig = F.load(look, pose)
            bpy.context.view_layer.update()
            out[f"{look}_{pose}"] = {"box": box(seen(rig)), "seat": float(seen(rig, "Pants")[:, 2][np.abs(seen(rig, "Pants")[:, 1] - 0.1) < 0.1].min()), "faces": {}}
            for mood in F.MOODS:
                F.mood(rig, mood)
                bpy.context.view_layer.update()
                out[f"{look}_{pose}"]["faces"][mood] = face(rig)
            F.remove(rig)
    return out


def walk(job):
    rig = F.load(job["look"])
    walks, dt = job["walks"], job["dt"]
    frames = [round(k * dt * FPS) for k in range(len(walks))]
    F.walk(rig, frames, walks, dt)
    scene, down, slides, both_up, off, chest, lows, tops, landings = bpy.context.scene, {}, [], 0, [], [], [], [], 0
    for f in range(frames[0], frames[-1] + 1):
        scene.frame_set(f)
        shoes = {side: seen(rig, "Shoe" + side) for side in "LR"}
        touching = {side: s[:, 2] < 0.004 for side, s in shoes.items()}
        both_up += not (touching["L"].any() or touching["R"].any())
        lows.append(float(min(s[:, 2].min() for s in shoes.values())))
        for side, now in shoes.items():
            spot, was = down.get(side, (now, touching[side]))
            landings += bool(touching[side].any() and not was.any())
            stay = was & touching[side]
            if stay.any():
                slides.append(float(np.linalg.norm(now[stay, :2] - spot[stay, :2], axis=1).max()))
            down[side] = np.where(stay[:, None], spot, now), touching[side]
        if f in frames:
            x, y, turn = walks[frames.index(f)]
            at = rig.matrix_world
            off.append([at.translation.x - x, at.translation.y - y, float(np.arctan2(np.sin(at.to_euler().z - turn), np.cos(at.to_euler().z - turn)))])
            if job.get("chest"):
                body = local(seen(rig), x, y, turn)
                tops.append(float(body[:, 2].max()))
                high = body[body[:, 2] > job["chest"]]
                chest.append(box(high))
    x, y, turn = walks[-1]
    out = {"shoes_at_end": box(local(seen(rig, "Shoe"), x, y, turn)), "slides": slides, "both_up": both_up, "off": np.abs(off).max(0).tolist(), "landings": landings, "stride_m": rig["stride_m"], "lowest": min(lows)}
    if chest:
        out["dip"] = tops[0] - min(tops)
        out["chest"] = [np.min([c[0] for c in chest], 0).tolist(), np.max([c[1] for c in chest], 0).tolist()]
    F.remove(rig)
    return out


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.context.scene.render.fps = FPS
print("PEOPLE " + json.dumps({"looks": looks(), "walks": {name: walk(job) for name, job in jobs.items()}}))
