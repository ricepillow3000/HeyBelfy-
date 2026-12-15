"""Build the showcase film's scene from a fly log, then render it.

Run: blender -b --factory-startup --python-exit-code 1 -P sim/blender/film.py -- --log FILE.json --kit DIR --out DIR [--check] [--frames A-B] [--samples N] [--speed X] [--hdri FILE] [--site DIR]
--site is a folder with gymnasium in it (Blender's own Python has none, homes.py needs it).
"""
import argparse
import json
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
FPS, BELFY_Z, WALL_H, WALL_T = 30, 1.25, 2.5, 0.1
FACING = {"N": 0.0, "E": -math.pi / 2, "S": math.pi, "W": math.pi / 2}
CAM_BACK, CAM_Z = 1.5, 3.4
INWARD = {"N": (0, -1), "S": (0, 1), "E": (-1, 0), "W": (1, 0)}


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--kit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--frames")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--hdri")
    ap.add_argument("--site")
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1:])


def material(name, color, rough=0.6, glow=0.0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = glow
    return mat


def slab(name, rect, z0, z1, mat):
    x0, y0, x1, y1 = rect
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    obj = bpy.context.object
    obj.name, obj.scale = name, (x1 - x0, y1 - y0, z1 - z0)
    obj.data.materials.append(mat)
    return obj


def load_glb(path, name):
    """The glb as one object whose origin is the world origin, or None if the file is missing."""
    if not path.exists():
        return None
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = list(bpy.context.selected_objects)
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = world
    bpy.data.batch_remove([o for o in new if o.type != "MESH"])
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.name = name
    return obj


def place(obj, x, y, z, turn):
    obj.rotation_mode = "XYZ"
    obj.location, obj.rotation_euler = (x, y, z), (0, 0, turn)


def world_box(obj):
    """The xy box (x0, y0, x1, y1) the object really covers in the world."""
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return [min(c.x for c in corners), min(c.y for c in corners), max(c.x for c in corners), max(c.y for c in corners)]


def box_piece(name, rect, mat):
    x0, y0, x1, y1 = rect
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name, obj.scale = name, (x1 - x0, y1 - y0, 0.5)
    bpy.ops.object.transform_apply(scale=True)
    obj.data.transform(Matrix.Translation((0, 0, 0.25)))
    obj.data.materials.append(mat)
    return obj


def build_home(home, kit):
    floor, wall = material("Floor", (0.55, 0.42, 0.30), 0.5), material("Wall", (0.85, 0.83, 0.80), 0.9)
    w, h = home["size"]
    for i, rect in enumerate(home["rooms"]):
        slab(f"Floor{i}", rect, -0.05, 0, floor)
    t = WALL_T
    hidden = [slab("WallS", [-t, -t, w + t, 0], 0, WALL_H, wall), slab("WallW", [-t, 0, 0, h], 0, WALL_H, wall)]
    for obj in hidden:
        obj.visible_camera = obj.visible_shadow = False
    slab("WallN", [-t, h, w + t, h + t], 0, WALL_H, wall)
    slab("WallE", [w, 0, w + t, h], 0, WALL_H, wall)
    for i, rect in enumerate(home["walls"]):
        slab(f"Wall{i}", rect, 0, WALL_H, wall)
    gray = material("Box", (0.6, 0.6, 0.65))
    for i, p in enumerate(home["furniture"]):
        name, (x0, y0, x1, y1) = f"Piece{i}_{p['type']}", p["rect"]
        obj = load_glb(kit / f"{p['type']}.glb", name)
        turn = FACING[p["wall"]] if obj else 0
        place(obj or box_piece(name, p["rect"], gray), (x0 + x1) / 2, (y0 + y1) / 2, 0, turn)
    for i, d in enumerate(home["decor"]):
        obj = load_glb(kit / f"{d['type']}.glb", f"Decor{i}_{d['type']}")
        if obj is None:
            continue
        if "on" in d:
            host = home["furniture"][d["on"]]
            x0, y0, x1, y1 = host["rect"]
            place(obj, (x0 + x1) / 2, (y0 + y1) / 2, 0, FACING[host["wall"]])
        elif "rect" in d:
            x0, y0, x1, y1 = d["rect"]
            place(obj, (x0 + x1) / 2, (y0 + y1) / 2, 0, 0)
            obj.scale = (x1 - x0, y1 - y0, 1)
        else:
            dx, dy = INWARD[d["wall"]]
            place(obj, d["at"][0] + dx * 0.006, d["at"][1] + dy * 0.006, 1.2, FACING[d["wall"]])
            obj.visible_camera = obj.visible_shadow = d["wall"] in "NE"
    nx, ny = home["nest"]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.005, location=(nx, ny, 0.025))
    bpy.context.object.name = "Nest"
    bpy.context.object.data.materials.append(material("Nest", (0, 0.9, 1), glow=6))


def make_linear(obj):
    for fc in fcurves(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def step_frames(log, speed):
    frames = [round(k * log["dt"] * FPS / speed) for k in range(len(log["steps"]))]
    if len(set(frames)) < len(frames):
        raise SystemExit(f"--speed {speed:g} puts two steps on one frame, max allowed is {log['dt'] * FPS:g}")
    return frames


def add_belfy(log, speed):
    root = bpy.data.objects.new("Belfy", None)
    bpy.context.collection.objects.link(root)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "sim" / "godot" / "models" / "belfy.glb"))
    for o in [o for o in bpy.context.selected_objects if o.type == "MESH"]:
        o.parent = root
    frames = step_frames(log, speed)
    for f, (x, y, heading, _) in zip(frames, log["steps"]):
        root.location, root.rotation_euler = (x, y, BELFY_Z), (0, 0, heading)
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
    make_linear(root)
    return root, frames


def fcurves(obj):
    anim = obj.animation_data
    return list(anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves)


def smoothed(steps, dt):
    """Her logged xy as a moving average over about 1.5 s, clamped at both ends."""
    xy, half = np.array([s[:2] for s in steps]), round(0.75 / dt)
    pad = np.pad(xy, ((half, half), (0, 0)), mode="edge")
    return np.array([pad[k:k + 2 * half + 1].mean(axis=0) for k in range(len(xy))])


def key_camera(cam, frames, path, offset):
    for f, (x, y) in zip(frames, path):
        cam.location = (x + offset[0], y + offset[1], CAM_Z)
        cam.keyframe_insert("location", frame=f)
    make_linear(cam)


def add_camera_and_light(home, belfy, log, frames):
    w, h = home["size"]
    center = Vector((w / 2, h / 2, 0))
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 28
    cam.data.dof.use_dof, cam.data.dof.focus_object, cam.data.dof.aperture_fstop = True, belfy, 2.8
    track = cam.constraints.new("TRACK_TO")
    track.target, track.track_axis, track.up_axis = belfy, "TRACK_NEGATIVE_Z", "UP_Y"
    bpy.context.scene.camera = cam
    path, home_angle = smoothed(log["steps"], log["dt"]), math.atan2(-1, -1)
    for turn in sorted(range(-4, 4), key=abs):
        angle = home_angle + turn * math.pi / 4
        key_camera(cam, frames, path, (CAM_BACK * math.sqrt(2) * math.cos(angle), CAM_BACK * math.sqrt(2) * math.sin(angle)))
        seen = sight(bpy.context.scene, belfy, home, log, frames)
        if all(s["nest_ok"] and s["belfy_ok"] for s in seen):
            break
    else:
        blocked = [(s["step"], s["nest"], s["belfy"]) for s in seen if not (s["nest_ok"] and s["belfy_ok"])]
        raise SystemExit(f"no camera angle sees the nest and Belfy near the nest, blocked (step, nest blocker, Belfy blocker) at the last angle: {blocked}")
    sun = bpy.data.objects.new("Window", bpy.data.lights.new("Window", "AREA"))
    bpy.context.collection.objects.link(sun)
    sun.data.size, sun.data.energy = max(w, h), 800
    sun.location = (w / 2, h + 1.5, 3.2)
    sun.rotation_euler = (center - sun.location).to_track_quat("-Z", "Y").to_euler()


def add_world(hdri):
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    bpy.context.scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg, out = nodes["Background"], nodes["World Output"]
    if hdri:
        env = nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri)
        lit = env.outputs["Color"]
    else:
        sky = nodes.new("ShaderNodeRGB")
        sky.outputs[0].default_value = (0.55, 0.7, 0.9, 1)
        lit = sky.outputs[0]
    backdrop = nodes.new("ShaderNodeBackground")
    backdrop.inputs["Color"].default_value = (0.85, 0.82, 0.77, 1)
    ray, mix = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader")
    links.new(lit, bg.inputs["Color"])
    links.new(ray.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(bg.outputs["Background"], mix.inputs[1])
    links.new(backdrop.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])


def set_render(scene, samples):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = True
    c = scene.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.use_animated_seed = "GPU", samples, True, True
    c.adaptive_threshold = 0.02
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.5
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1920, 1080, 100
    scene.render.fps = FPS
    scene.view_settings.view_transform = "AgX"


def first_seen(scene, origin, target):
    """The camera-visible object a ray from origin hits first on its way to target, or None."""
    direction = target - origin
    far, direction = direction.length, direction.normalized()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    while far > 0:
        hit, where, _, _, obj, _ = scene.ray_cast(depsgraph, origin, direction, distance=far)
        if not hit:
            return None
        if obj.visible_camera:
            return obj.name
        step = (where - origin).length + 1e-4
        origin, far = origin + direction * step, far - step
    return None


def sight(scene, belfy, home, log, frames):
    """Per step with Belfy within 1 m of the nest: what the camera sees first on its way to the nest and to her."""
    nest = Vector((*home["nest"], 0.025))
    mine = {o.name for o in belfy.children_recursive}
    out = []
    for k, (f, step) in enumerate(zip(frames, log["steps"])):
        if math.dist(step[:2], home["nest"]) > 1:
            continue
        scene.frame_set(f)
        eye = scene.camera.matrix_world.translation.copy()
        to_nest, to_belfy = first_seen(scene, eye, nest), first_seen(scene, eye, belfy.matrix_world.translation.copy())
        out.append({"step": k, "nest": to_nest, "belfy": to_belfy, "nest_ok": to_nest == "Nest", "belfy_ok": to_belfy in mine})
    return out


def main():
    a = args()
    if a.site:
        sys.path.append(a.site)
    sys.path.insert(0, str(ROOT / "sim" / "python"))
    import homes
    log = json.loads(pathlib.Path(a.log).read_text())
    home = homes.make_home(log["seed"], log["level"])
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    scene = bpy.context.scene
    build_home(home, pathlib.Path(a.kit))
    belfy, frames = add_belfy(log, a.speed)
    last = frames[-1]
    add_camera_and_light(home, belfy, log, frames)
    add_world(a.hdri)
    set_render(scene, a.samples)
    scene.frame_start, scene.frame_end = 0, last + 2 * FPS
    if a.frames:
        scene.frame_start, scene.frame_end = (int(v) for v in a.frames.split("-"))
    scene.render.filepath = str(pathlib.Path(a.out).resolve() / "frames" / "####")
    if a.check:
        flown = []
        for f in frames:
            scene.frame_set(f)
            flown.append([*belfy.matrix_world.translation[:2], belfy.matrix_world.to_euler().z])
        seen = sight(scene, belfy, home, log, frames)
        scene.frame_set(0)
        first = list(belfy.matrix_world.translation)
        scene.frame_set(last + 2 * FPS)
        cam = scene.camera
        objs = [{"name": o.name, "loc": list(o.matrix_world.translation), "rot_z": o.rotation_euler.z, "bbox": world_box(o)}
                for o in bpy.data.objects if o.name.startswith(("Piece", "Decor"))]
        print("SCENE " + json.dumps({"objects": objs, "belfy_first": first, "belfy_last": list(belfy.matrix_world.translation),
                                     "frames": [0, last + 2 * FPS], "last_step_frame": last,
                                     "flown": flown, "sight": seen, "interps": sorted({kp.interpolation for o in (belfy, cam) for fc in fcurves(o) for kp in fc.keyframe_points}),
                                     "camera_keys": len(fcurves(cam)[0].keyframe_points),
                                     "walls": {o.name: [o.visible_camera, o.visible_shadow] for o in bpy.data.objects if o.name in ("WallS", "WallW", "WallN", "WallE")}}))
        return
    bpy.ops.render.render(animation=True)


main()
