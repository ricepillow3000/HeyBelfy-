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


def peeks(rig):
    """How far above the hem of the sweater the trousers show from outside, in meters. The sweater is the outer one, so they never should."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    depsgraph = bpy.context.evaluated_depsgraph_get()
    top, pants = (next(o for o in F.meshes(rig) if o.name.startswith(part)) for part in ("Top", "Pants"))
    hem = min(v.co.z for v in top.data.vertices)
    worn, legs, high = BVHTree.FromObject(top, depsgraph), pants.evaluated_get(depsgraph).data.vertices, 0.0
    waist = [(rest.co.z - hem, now.co) for rest, now in zip(pants.data.vertices, legs, strict=True) if rest.co.z > hem]
    middle = sum((spot for _, spot in waist), Vector()) / len(waist)
    for up, spot in waist:
        out = Vector((spot.x - middle.x, spot.y - middle.y, 0))
        if up > high and out.length > 0.05 and worn.ray_cast(spot, out)[0] is None:
            high = up
    return high


def walk(job):
    rig = F.load(job["look"])
    walks, dt = job["walks"], job["dt"]
    frames = [round(k * dt * FPS) for k in range(len(walks))]
    F.walk(rig, frames, walks, dt)
    scene, down, slides, both_up, off, chest, lows, tops, landings, peeked = bpy.context.scene, {}, [], 0, [], [], [], [], 0, 0.0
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
                peeked = max(peeked, peeks(rig))
                body = local(seen(rig), x, y, turn)
                tops.append(float(body[:, 2].max()))
                high = body[body[:, 2] > job["chest"]]
                chest.append(box(high))
    x, y, turn = walks[-1]
    out = {"shoes_at_end": box(local(seen(rig, "Shoe"), x, y, turn)), "slides": slides, "both_up": both_up, "off": np.abs(off).max(0).tolist(), "landings": landings, "stride_m": rig["stride_m"], "lowest": min(lows), "peeks": peeked}
    if chest:
        out["dip"] = tops[0] - min(tops)
        out["chest"] = [np.min([c[0] for c in chest], 0).tolist(), np.max([c[1] for c in chest], 0).tolist()]
    F.remove(rig)
    return out


def whole(jobs):
    """Every frame of every walker, read off the bones: how far they sink, and how the hips, knees and feet point."""
    rigs, step_at, off, out = {}, {}, dict.fromkeys(jobs, 0.0), {name: [] for name in jobs}
    for name, job in jobs.items():
        rigs[name] = rig = F.load(job["look"])
        bpy.data.batch_remove(F.meshes(rig))
        step_at[name] = {round(k * job["dt"] * FPS): k for k in range(len(job["walks"]))}
        F.walk(rig, list(step_at[name]), job["walks"], job["dt"])
    for f in range(max(max(steps) for steps in step_at.values()) + 1):
        bpy.context.scene.frame_set(f)
        for name, rig in rigs.items():
            if f > max(step_at[name]):
                continue
            if f in step_at[name]:
                x, y, turn = jobs[name]["walks"][step_at[name][f]]
                at = rig.matrix_world.translation
                off[name] = max(off[name], abs(at.x - x), abs(at.y - y), abs((rig.matrix_world.to_euler().z - turn + np.pi) % (2 * np.pi) - np.pi))
            bones = rig.pose.bones
            turned = {b: np.array(bones[b].matrix @ bones[b].bone.matrix_local.inverted())[:2, :2] for b in ("pelvis", "chest", "foot.L", "foot.R")}
            yaw = {b: float(np.arctan2(m[1, 0] - m[0, 1], m[0, 0] + m[1, 1])) for b, m in turned.items()}
            apart = np.array(bones["foot.L"].head - bones["foot.R"].head)[:2] @ (np.cos(yaw["pelvis"]), np.sin(yaw["pelvis"]))
            knees = [np.array(bones[f"shin.{s}"].head - (bones[f"thigh.{s}"].head + bones[f"foot.{s}"].head) / 2)[:2] @ (np.sin(yaw[f"foot.{s}"]), -np.cos(yaw[f"foot.{s}"])) for s in "LR"]
            feet = [abs(np.arctan2(*turned[f"foot.{s}"][:, 1] * (-1, 1))) for s in "LR"]
            waist = abs((yaw["pelvis"] - yaw["chest"] + np.pi) % (2 * np.pi) - np.pi)
            out[name].append([bones["pelvis"].bone.head_local.z - bones["pelvis"].head.z, np.degrees(max(feet)), apart, np.degrees(waist), *knees])
    for rig in rigs.values():
        F.remove(rig)
    return {name: {"off": off[name], "sinks": max(r[0] for r in rows), "foot_off_body": max(r[1] for r in rows), "feet_apart": min(r[2] for r in rows),
                   "waist": max(r[3] for r in rows), "knees_back": min(min(r[4:]) for r in rows), "knees_front": max(max(r[4:]) for r in rows)} for name, rows in out.items()}


def placed(job):
    rig = F.load("a", job["pose"])
    F.place(rig, *job["at"], job["turn"], job["lift"])
    bpy.context.view_layer.update()
    out = box(seen(rig))
    F.remove(rig)
    return out


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.context.scene.render.fps = FPS
print("PEOPLE " + json.dumps({"looks": looks(), "walks": {name: walk(job) for name, job in jobs["close"].items()},
                              "whole": whole(jobs["whole"]), "placed": placed(jobs["placed"])}))
