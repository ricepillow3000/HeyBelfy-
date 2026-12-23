"""Films one real saved flight. Everything in the picture comes from the trip file that Godot replays too (sim/python/export_replay.py).

Run: blender -b --factory-startup --python-exit-code 1 -P sim/blender/film.py -- --trip TRIP.json --results RESULTS.txt --out DIR [--frames 0-299,900] [--speed X] [--samples N] [--body seal|parts] [--parts FILE.glb]
It writes DIR/0000.png and up, 30 a second. Run python sim/blender/fetch_textures.py once first to get the wood, cloth and light pictures.
--results is the printout the trip was scored in. It names the brain and senses for the caption. A trip that holds its own "brain" and "senses" words doesn't need it.
The title only says "real saved flight" when git's last commit holds the trip and the printout just as they are on the disk.
--body parts is prototype 1 at true size. The trip then needs "power", her saved left and right flap power at every step.
The trip has no height, so she flies at 1.25 m, the height homes.py picks solid furniture for, and the picture says that's made up. A trip without "radius" gets it from how close she came to things: the sim always stops her middle exactly one radius away.
Walkers face the quarter turn the sim saved for them, the one nearest to the way they walk.
--check F,F,... prints where everything is at those frames, for tests/film_check.py.
"""
import argparse
import json
import math
import pathlib
import re
import subprocess
import sys
import textwrap

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from textures import apply_set_materials

GODOT = pathlib.Path(__file__).resolve().parents[1] / "godot"
MODELS, TEXTURES, ASSETS = GODOT / "models", GODOT / "textures", GODOT / "assets"
FILM_PEOPLE = pathlib.Path(__file__).resolve().with_name("film_people.py")
FPS, STEP, HOLD = 30, 0.1, 2
HIGH, POSTER, OFF_WALL = 1.25, 1.2, 0.006
RADII, SAME = {"seal": 0.30, "parts": 0.3487}, 0.01
FACING = {"N": 0.0, "E": -math.pi / 2, "S": math.pi, "W": math.pi / 2}
INWARD = {"N": (0, -1), "S": (0, 1), "E": (-1, 0), "W": (1, 0)}
AIM_Z, CAM_AWAY, CAM_TILT, CAM_SMOOTH = 0.6, 6.8, math.radians(45), 3.0
CAM_TURNS = [math.radians(a) for a in (-12, 12, -8, 8, -4, 4, 0)]
FLAP_HZ, POWER_SHARE, REAR_LAG, SWING = 1.2, 0.35, 0.25, math.radians(40)
FLAPS = {"flap_front_left": (1, 0, 0), "flap_front_right": (-1, 1, 0), "flap_back_left": (1, 0, REAR_LAG), "flap_back_right": (-1, 1, REAR_LAG)}
FRONT = ("EyeL", "EyeR", "sensor1")
SHELVED = ("books", "figures")
SMALL, LINE, LETTERS = 0.016, 0.0205, 100


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trip", required=True)
    ap.add_argument("--results")
    ap.add_argument("--out")
    ap.add_argument("--body", choices=RADII, default="seal")
    ap.add_argument("--parts", default=str(MODELS / "belfy_parts.glb"))
    ap.add_argument("--frames")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--check")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not a.out and not a.check:
        ap.error("say where the pictures go with --out")
    return a


def closest(trip):
    """The nearest her middle ever came to a wall or a solid piece."""
    still = np.array(trip["boxes"][:len(trip["boxes"]) - len(trip.get("people", []))], float).reshape(-1, 1, 4)
    at = np.array([p[:2] for p in trip["path"]])
    away = np.maximum(np.maximum(still[..., :2] - at, at - still[..., 2:]), 0)
    return min(np.hypot(away[..., 0], away[..., 1]).min(initial=np.inf), at.min(), (np.array(trip["room"]) - at).min())


def check_body(trip, body):
    flew = trip["radius"] if "radius" in trip else closest(trip)
    if "radius" not in trip and flew > max(RADII.values()) + SAME:
        raise SystemExit(f"she never came closer than {flew:.2f} m to anything, so this trip doesn't say how big she was: save it with a radius")
    if abs(flew - RADII[body]) > SAME:
        raise SystemExit(f"--body {body} is {200 * RADII[body]:.1f} cm across, but this trip flew a body {200 * flew:.1f} cm across")
    if body == "parts" and len(trip.get("power", [])) != len(trip["path"]):
        raise SystemExit("this trip has no saved flap power for every step, so I can't show the real parts flapping")


def in_git(file):
    file = pathlib.Path(file).resolve()
    kept, now = (subprocess.run(["git", "-C", str(file.parent), *ask], check=False, capture_output=True, text=True).stdout for ask in (("rev-parse", f"HEAD:./{file.name}"), ("hash-object", file.name)))
    return kept == now != ""


def flown_by(trip, results):
    if "brain" in trip and "senses" in trip:
        return trip["brain"], trip["senses"]
    if not results:
        raise SystemExit("this trip doesn't say which brain flew it: add --results, the printout it was scored in")
    said = pathlib.Path(results).read_text(encoding="utf-8")
    left = math.dist(trip["path"][-1][:2], trip["nest"])
    line = rf"trip seed={trip['seed']} end={'landed' if trip['landed'] else '(?!landed)'}.* steps={len(trip['path']) - 1}/.* left={left:.2f}m"
    levels = {int(n): part for part, n in re.findall(r"((?:.*\n)*?)^level (\d+): ", said, re.MULTILINE)}
    if not re.search(line, levels.get(trip["level"], "")):
        raise SystemExit(f"this trip is not in {results}, so I can't say which brain flew it")
    settings = dict(re.findall(r"(\w+)=(\S*)", said.splitlines()[0]))
    own_map = settings["PLANNER"] == "map"
    slows = " and slows her near things" if settings["GOVERN"] else ""
    told = ["exactly where she is", "how fast she goes", "which way she faces"]
    told.append(f"where the nest is once it is in view within {float(settings['LIDAR_RANGE']):g} m" if own_map else "the whole floor plan with the nest")
    if int(settings.get("WALKERS", 0)) > 0:
        told.append("which rays hit a person")
    return (f"{pathlib.Path(settings['brain']).stem}. Hand-written code picks her next stop{slows}",
            f"{settings['LIDAR_RAYS']} distance rays{' and a map drawn from them' * own_map}, more than prototype 1 has. The simulator also tells her {', '.join(told[:-1])}, and {told[-1]}")


def material(name, color, rough=0.6, glow=0.0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    shine(mat, color, glow)
    return mat


def shine(mat, color, glow):
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    bsdf.inputs["Emission Strength"].default_value = glow


def tiled(name, paint, photo, meters, rough):
    """A CC0 picture repeated every few meters, with this much photo over the paint color."""
    mat = material(name, paint, rough)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf, grow, uv, normal, mix = nodes["Principled BSDF"], nodes.new("ShaderNodeMapping"), nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeNormalMap"), nodes.new("ShaderNodeMix")
    grow.inputs["Scale"].default_value = (1 / meters,) * 3
    links.new(uv.outputs["UV"], grow.inputs["Vector"])
    pictures = {}
    for kind in ("diff", "nor_gl"):
        pictures[kind] = nodes.new("ShaderNodeTexImage")
        pictures[kind].image = bpy.data.images.load(str(ASSETS / f"polyhaven_{name}" / f"{name}_{kind}_1k.jpg"))
        links.new(grow.outputs["Vector"], pictures[kind].inputs["Vector"])
    pictures["nor_gl"].image.colorspace_settings.name = "Non-Color"
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = photo
    mix.inputs[6].default_value = (*paint, 1)
    links.new(pictures["diff"].outputs["Color"], mix.inputs[7])
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    links.new(pictures["nor_gl"].outputs["Color"], normal.inputs["Color"])
    links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add(name, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    obj.parent = parent
    bpy.context.collection.objects.link(obj)
    return obj


def slab(name, rect, z0, z1, mat):
    """A box of the trip's size, with its picture laid out in meters across the whole house."""
    low, high = Vector((rect[0], rect[1], z0)), Vector((rect[2], rect[3], z1))
    corners = [Vector((x, y, z)) for x in (low.x, high.x) for y in (low.y, high.y) for z in (z0, z1)]
    mid = (low + high) / 2
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([c - mid for c in corners], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for face, (across, up) in zip(mesh.polygons, ((1, 2), (1, 2), (0, 2), (0, 2), (0, 1), (0, 1))):
        for loop in face.loop_indices:
            c = corners[mesh.loops[loop].vertex_index]
            uv.data[loop].uv = (c[across], c[up])
    mesh.materials.append(mat)
    obj = add(name, mesh)
    obj.location = mid
    return obj


def load(path):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=str(path))
    return list(bpy.context.selected_objects)


def load_whole(path, root):
    new = load(path)
    for obj in new:
        if obj.parent is None:
            obj.parent = root
    return new


def reach(objs, turn=0.0):
    """The low and high corner of these objects' real points in the world, measured along axes turned this much."""
    points = []
    for obj in objs:
        if obj.type == "MESH":
            seen = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            raw = np.empty(3 * len(seen.data.vertices))
            seen.data.vertices.foreach_get("co", raw)
            points.append(raw.reshape(-1, 3) @ np.array(seen.matrix_world.to_3x3()).T + np.array(seen.matrix_world.translation))
    points = np.concatenate(points) @ np.array(Matrix.Rotation(turn, 3, "Z"))
    return points.min(axis=0), points.max(axis=0)


def furniture_mesh(kind, stock):
    """The kit's model for this kind of piece as one mesh with its size, or None when there is no model."""
    path = MODELS / "furniture" / f"{kind}.glb"
    if kind not in stock and path.exists():
        obj, = load(path)
        bpy.ops.object.transform_apply()
        for mat in obj.data.materials:
            if (kind, mat.name.split(".")[0]) in (("lamp", "Shade"), ("monitor", "Screen")):
                shine(mat, mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3], 1.5)
        apply_set_materials([obj], TEXTURES)
        stock[kind] = obj.data
        bpy.data.objects.remove(obj)
    return stock.get(kind)


def soften(obj, kind):
    edge = obj.modifiers.new("Soft", "BEVEL")
    edge.width, edge.segments, edge.limit_method, edge.harden_normals = 0.035 if "bed" in kind else 0.006, 4, "ANGLE", True


def put(name, kind, at, turn, stock, size=None):
    """The model at this spot, stretched to size as [along x, along y, high] in the house when the trip gives one, with its bottom at the spot."""
    mesh = furniture_mesh(kind, stock)
    if mesh is None:
        return None
    obj = add(name, mesh)
    obj.location, obj.rotation_euler = at, (0, 0, turn)
    if size:
        points = np.array([v.co for v in mesh.vertices])
        have = np.ptp(points, axis=0)
        want = [size[1], size[0], size[2]] if abs(math.sin(turn)) > 0.5 else size
        obj.scale = [w / h if w else 1 for w, h in zip(want, have)]
        obj.location.z -= points[:, 2].min() * obj.scale.z
    soften(obj, kind)
    return obj


def middle(rect):
    return (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2


def across(rect):
    return rect[2] - rect[0], rect[3] - rect[1]


def build_house(trip):
    wood, paint = tiled("laminate_floor_02", (0.60, 0.38, 0.22), 0.7, 2.0, 0.4), tiled("beige_wall_001", (0.86, 0.77, 0.66), 0.1, 2.0, 0.9)
    plain, stock = material("Plain", (0.55, 0.5, 0.45)), {}
    for i, rect in enumerate(trip["rooms"] + trip["doors"]):
        slab(f"Floor{i}", rect, -0.1, 0, wood)
    for i, (*rect, high) in enumerate(trip["shell"]):
        slab(f"Wall{i}", rect, 0, high, paint)
    for i, p in enumerate(trip["furniture"]):
        name = f"Piece{i}_{p['type']}"
        if not put(name, p["type"], (*middle(p["rect"]), 0), FACING[p["wall"]], stock, [*across(p["rect"]), p["height"]]):
            slab(name, p["rect"], 0, p["height"], plain)
    for i, d in enumerate(trip["decor"]):
        name = f"Decor{i}_{d['type']}"
        if "on" in d:
            host, inside = trip["furniture"][d["on"]], d["type"] in SHELVED
            made = put(name, d["type"], (*middle(host["rect"]), 0 if inside else host["height"]), FACING[host["wall"]], stock, None if inside else [None, None, d["height"]])
            if made and d["type"] == "lamp":
                lamp(i, made)
        elif "rect" in d:
            made = put(name, d["type"], (*middle(d["rect"]), 0), 0, stock, [*across(d["rect"]), None])
        else:
            (x, y), (dx, dy) = d["at"], INWARD[d["wall"]]
            made = put(name, d["type"], (x + dx * OFF_WALL, y + dy * OFF_WALL, POSTER), FACING[d["wall"]], stock)
            if made:
                made.visible_camera = made.visible_shadow = any(high > POSTER and x0 - SAME <= x <= x1 + SAME and y0 - SAME <= y <= y1 + SAME for x0, y0, x1, y1, high in trip["shell"])
        if not made:
            raise SystemExit(f"there is no model for the {d['type']} in this trip, and the trip doesn't give its size")
    nest = add("Nest")
    nest.location = (*trip["nest"], 0)
    for wide, high, mat in ((0.3, 0.03, material("Pad", (0.93, 0.93, 0.95))), (0.25, 0.035, material("PadGlow", (0.2, 0.8, 1.0), glow=5)), (0.22, 0.04, material("PadTop", (0.14, 0.15, 0.18)))):
        bpy.ops.mesh.primitive_cylinder_add(radius=wide, depth=high, location=(0, 0, high / 2), vertices=64)
        bpy.context.object.parent = nest
        bpy.context.object.data.materials.append(mat)


def lamp(i, shade):
    low, high = reach([shade])
    light = add(f"Lamp{i}", bpy.data.lights.new("Lamp", "POINT"))
    light.location = (*(low[:2] + high[:2]) / 2, high[2] + 0.06)
    light.data.energy, light.data.color, light.data.shadow_soft_size = 7, (1.0, 0.66, 0.36), 0.06


def animate(obj, what, frames, values):
    """Keys every saved step and blends straight between them."""
    if not obj.animation_data:
        obj.animation_data_create().action = bpy.data.actions.new(obj.name)
    straight = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value
    for i, column in enumerate(np.asarray(values, float).T):
        curve = obj.animation_data.action.fcurve_ensure_for_datablock(obj, what, index=i)
        curve.keyframe_points.add(len(frames))
        curve.keyframe_points.foreach_set("co", np.column_stack([frames, column]).ravel())
        curve.keyframe_points.foreach_set("interpolation", [straight] * len(frames))
        curve.update()


def turning(turns):
    return np.column_stack([np.zeros((len(turns), 2)), np.unwrap(turns)])


def smoothed(rows, seconds):
    rows, half = np.asarray(rows, float), round(seconds / STEP / 2)
    pad = np.pad(rows, ((half, half), (0, 0)), mode="edge")
    return np.array([pad[k:k + 2 * half + 1].mean(axis=0) for k in range(len(rows))])


def add_person(i, p, walk, frames):
    """The one place that picks what person i looks like and moves them. walk is their saved [x, y, turn] at every step, or None when they stay put.

    The film people (film_people.py) are used when they are in the repo, the simple ones until then.
    """
    if FILM_PEOPLE.exists():
        import film_people
        rig = film_people.load(film_people.LOOKS[i % len(film_people.LOOKS)], p["pose"], f"Person{i}")
        if walk is None:
            return film_people.place(rig, *p["at"], p["turn"], p["lift"])
        return film_people.walk(rig, frames, walk, STEP, p["lift"])
    root = add(f"Person{i}")
    models = {"stand": ("person.glb", "person_b_calm.glb"), "sit": ("person_sit.glb",)}[p["pose"]]
    load_whole(MODELS / models[i % len(models)], root)
    root.location, root.rotation_euler = (*p["at"], p["lift"]), (0, 0, p["turn"])
    if walk is not None:
        animate(root, "location", frames, np.column_stack([walk[:, :2], np.full(len(walk), p["lift"])]))
        animate(root, "rotation_euler", frames, turning(walk[:, 2]))


def add_belfy(trip, body, parts, frames):
    path = MODELS / "belfy.glb" if body == "seal" else pathlib.Path(parts)
    if not path.exists():
        raise SystemExit(f"there is no body model at {path}")
    belfy = add("Belfy")
    made = load_whole(path, belfy)
    if body == "seal":
        bpy.context.view_layer.update()
        low, high = reach([obj for obj in made if obj.name == "Body"])
        belfy.scale = (2 * RADII[body] / (high[0] - low[0]),) * 3
    path = np.array(trip["path"], float)
    animate(belfy, "location", frames, np.column_stack([path[:, :2], np.full(len(path), HIGH)]))
    animate(belfy, "rotation_euler", frames, turning(path[:, 2]))
    return belfy, {obj.name: (obj, obj.matrix_basis.copy()) for obj in made if obj.name in FLAPS}


def flap(flaps, trip, seconds):
    """Turns each flap about its motor shaft like sim/godot/belfy_parts.gd, with the trip's saved power."""
    steps = range(len(trip["path"]))
    for name, (obj, rest) in flaps.items():
        way, side, late = FLAPS[name]
        beat = (FLAP_HZ * seconds - late) % 1
        stroke = 1 - 2 * beat / POWER_SHARE if beat < POWER_SHARE else -1 + 2 * (beat - POWER_SHARE) / (1 - POWER_SHARE)
        obj.matrix_basis = rest @ Matrix.Rotation(-way * np.interp(seconds / STEP, steps, [p[side] for p in trip["power"]]) * SWING * stroke, 4, "Z")


def first_seen(origin, target):
    """The camera-visible object a ray from origin hits first on its way to target, or None."""
    direction = target - origin
    far, direction = direction.length, direction.normalized()
    while far > 0:
        hit, where, _, _, obj, _ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), origin, direction, distance=far)
        if not hit:
            return None
        while obj.parent and obj.visible_camera:
            obj = obj.parent
        if obj.visible_camera and obj.name != "Camera":
            return obj.name
        step = (where - origin).length + 1e-4
        origin, far = origin + direction * step, far - step
    return None


def sees(eye, belfy, trip):
    her = belfy.matrix_world.translation.copy()
    return first_seen(eye, her) == "Belfy", first_seen(eye, Vector((*trip["nest"], 0.045))) in ("Nest", None)


def add_camera(trip, belfy, frames):
    """Above every wall, so it is never inside one, on the side whose walls the trip keeps low, from the angle that sees her most."""
    path = smoothed([p[:2] for p in trip["path"]], CAM_SMOOTH)
    away = [Vector((math.sin(t) * math.cos(CAM_TILT), -math.cos(t) * math.cos(CAM_TILT), math.sin(CAM_TILT))) * CAM_AWAY for t in CAM_TURNS]
    seen = np.zeros(len(away))
    looks = range(0, len(path), max(1, len(path) // 100))
    for k in looks:
        set_frame(round(frames[k]))
        near = math.dist(trip["path"][k][:2], trip["nest"]) < 1
        for i, off in enumerate(away):
            her, nest = sees(Vector((*path[k], AIM_Z)) + off, belfy, trip)
            seen[i] += her and (nest or not near)
    best = away[int(np.argmax(seen))]
    if seen.max() < 0.9 * len(looks):
        raise SystemExit(f"the camera only sees her in {seen.max():.0f} of {len(looks)} looks along the trip, so I won't film it")
    print(f"the camera sees her in {seen.max():.0f} of {len(looks)} looks along the trip")
    cam = add("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens, cam.rotation_euler = 32, (-best).to_track_quat("-Z", "Y").to_euler()
    animate(cam, "location", frames, np.column_stack([path, np.full(len(path), AIM_Z)]) + np.array(best))
    bpy.context.scene.camera = cam
    return cam


def add_caption(cam, trip, who, speed):
    white, dark = material("CaptionWhite", (1, 1, 1), glow=3), material("CaptionPlate", (0.02, 0.02, 0.025))
    dark.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.75
    title, brain, senses = who
    said = [title, "", *textwrap.wrap(f"Brain: {brain}.", LETTERS), *textwrap.wrap(f"Senses: {senses}.", LETTERS), f"The simulator is flat and saves no height, so her {HIGH:g} m height is made up for the film."]
    top = -0.3 + LINE * (len(said) - 1)
    plate = add("CaptionPlate", bpy.data.meshes.new("CaptionPlate"), cam)
    plate.data.from_pydata([(x, y, -1.001) for x, y in ((-0.55, -0.32), (0, -0.32), (0, top + 0.035), (-0.55, top + 0.035))], [], [(0, 1, 2, 3)])
    plate.data.materials.append(dark)
    font = bpy.data.fonts.load(bpy.utils.system_resource("DATAFILES", path="fonts") + "/Inter.woff2")
    lines = []
    for i, text in enumerate(said):
        line = add(f"Caption{i}", bpy.data.curves.new(f"Caption{i}", "FONT"), cam)
        line.location, line.data.size, line.data.font, line.data.body = (-0.54, top - LINE * i if i else top + 0.006, -1), SMALL if i else 0.027, font, text
        line.data.materials.append(white)
        lines.append(line)
    for obj in (plate, *lines):
        obj.visible_diffuse = obj.visible_glossy = obj.visible_transmission = obj.visible_volume_scatter = obj.visible_shadow = False
    return lines[1].data


def clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def say(words, trip, seconds, speed):
    whole = (len(trip["path"]) - 1) * STEP
    pace = "real speed" if speed == 1 else f"{speed:g}x real speed"
    ending = ("She made it to her nest" if trip["landed"] else "She did not reach her nest") if seconds >= whole - 1e-6 else "Near walls cut low to see in"
    words.body = f"House {trip['seed']}, level {trip['level']}.  {clock(min(seconds, whole) + 1e-6)} of {clock(whole + 1e-6)}, {pace}.  {ending}."


def add_light(trip):
    w, h = trip["room"]
    sun = add("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 2.4, math.radians(6), (1.0, 0.86, 0.68)
    sun.location, sun.rotation_euler = (w / 2, h / 2, 8), Vector((0.35, 0.28, -1.0)).to_track_quat("-Z", "Y").to_euler()
    world = bpy.context.scene.world = bpy.data.worlds.new("World")
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg, out = nodes["Background"], nodes["World Output"]
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.75, 0.82, 0.95, 1), 0.9
    sky = TEXTURES / "lebombo" / "lebombo_2k.hdr"
    if sky.exists():
        env = nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(sky))
        links.new(env.outputs["Color"], bg.inputs["Color"])
    backdrop, ray, mix = nodes.new("ShaderNodeBackground"), nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader")
    backdrop.inputs["Color"].default_value = (0.42, 0.36, 0.30, 1)
    links.new(ray.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(bg.outputs["Background"], mix.inputs[1])
    links.new(backdrop.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])


def set_render(samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if not any(device.use for device in prefs.devices):
        raise SystemExit("no graphics card found, and I don't render on the processor")
    c = scene.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.use_animated_seed = "GPU", samples, True, 0.02, True
    c.use_denoising, c.denoiser, c.denoising_input_passes, c.denoising_use_gpu = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL", True
    scene.render.use_persistent_data = scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage, scene.render.fps = 1920, 1080, 100, FPS
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def set_frame(frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


def look(belfy, flaps, trip):
    """Everything the scene really holds right now, read back out of Blender."""
    scene, objects = bpy.context.scene, {}
    for root in (o for o in scene.objects if o.parent is None):
        family = [root, *root.children_recursive]
        real = [o for o in family if o.type == "MESH" and not o.name.startswith("Caption")]
        low, high = reach(real) if real else (root.matrix_world.translation,) * 2
        objects[root.name] = {"at": list(root.matrix_world.translation), "turn": root.matrix_world.to_euler().z, "box": [*map(float, low), *map(float, high)], "light": root.type == "LIGHT",
                              "hidden": any(o.hide_render or not o.visible_camera for o in real)}
    eye = scene.camera.matrix_world.translation.copy()
    her, nest = sees(eye, belfy, trip)
    turn = objects["Belfy"]["turn"]
    (low, high), eyes = (reach([o for o in belfy.children_recursive if o.name.split(".")[0] in part], turn) for part in (("Body",), FRONT))
    ahead = sum(eyes) - low - high
    objects["Belfy"] |= {"size": [float(v) for v in high - low], "eyes": turn + math.atan2(ahead[1], ahead[0])}
    lines = [o for o in scene.objects if o.type == "FONT"]
    x0, y0, _, x1, y1, _ = [pick(c[i] for c in bpy.data.objects["CaptionPlate"].bound_box) for pick in (min, max) for i in range(3)]
    spilled = [o.data.body for o in lines if any(not (x0 <= c.x <= x1 and y0 <= c.y <= y1) for c in (o.matrix_local @ Vector(b) for b in o.bound_box))]
    return {"objects": objects, "camera": list(eye), "sees_her": her, "sees_nest": nest, "caption": [o.data.body for o in lines], "spilled": spilled,
            "flaps": {name: (rest.inverted() @ obj.matrix_local).to_euler().z for name, (obj, rest) in flaps.items()}}


def main():
    a = args()
    trip = json.loads(pathlib.Path(a.trip).read_text(encoding="utf-8"))
    check_body(trip, a.body)
    kept = all(in_git(file) for file in (a.trip, a.results) if file)
    who = "Simulator, real saved flight" if kept else "Simulator, not a committed flight", *flown_by(trip, a.results)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    frames = np.arange(len(trip["path"])) * STEP * FPS / a.speed
    build_house(trip)
    for i, p in enumerate(trip.get("people", [])):
        add_person(i, p, np.array([now[i] for now in trip["walks"]], float) if "walks" in trip else None, frames)
    belfy, flaps = add_belfy(trip, a.body, a.parts, frames)
    words = add_caption(add_camera(trip, belfy, frames), trip, who, a.speed)
    add_light(trip)
    set_render(a.samples)

    def live(scene, _=None):
        say(words, trip, scene.frame_current * a.speed / FPS, a.speed)
        flap(flaps, trip, scene.frame_current * a.speed / FPS)

    bpy.app.handlers.frame_change_pre.append(live)
    if a.check:
        shown = {}
        for frame in a.check.split(","):
            set_frame(int(frame))
            shown[frame] = look(belfy, flaps, trip)
        drawn_on = sorted({d.type for d in bpy.context.preferences.addons["cycles"].preferences.devices if d.use})
        return print("SCENE " + json.dumps({"frames": shown, "draws_on": drawn_on}))
    scene = bpy.context.scene
    scene.render.filepath = str(pathlib.Path(a.out).resolve() / "####")
    for part in (a.frames or f"0-{math.ceil(frames[-1]) + HOLD * FPS}").split(","):
        first, _, last = part.partition("-")
        scene.frame_start, scene.frame_end = int(first), int(last or first)
        bpy.ops.render.render(animation=True)


main()
