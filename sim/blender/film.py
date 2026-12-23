"""Films one real saved flight. Everything in the picture comes from the trip file that Godot replays too (sim/python/export_replay.py).

Run: blender -b --factory-startup --python-exit-code 1 -P sim/blender/film.py -- --trip TRIP.json --results RESULTS.txt --out DIR [--frames 0-299,900] [--speed X] [--samples N] [--look plain|home] [--view inside|above] [--save HOME.blend] [--body seal|parts] [--parts FILE.glb]
It writes DIR/0000.png and up, 30 a second. Run python sim/blender/fetch_textures.py once first for the nice wood, cloth and light.
--results is the printout the trip was scored in. It names the brain and senses for the caption. A trip that holds its own "brain" and "senses" words doesn't need it.
The title only says "real saved flight" when git's last commit holds the trip and the printout just as they are on the disk.
--body parts is prototype 1 at true size. The trip then needs "power", her saved left and right flap power at every step.
The trip has no height, so she flies at 1.25 m, the height homes.py picks solid furniture for. A trip through a real apartment (film_trip.py --plan) is put in the same words by plan_house.py. A trip without "radius" gets it from how close she came to things: the sim always stops her middle exactly one radius away. A saved home day (home_day.py) is a trip too.
--view inside, the usual one for --look home, films from her own height inside the rooms. It cuts every few seconds and at the edges of each range in --frames. --view above looks down over walls cut low.
A shot is refused when she shows in under 90% of its frames, whichever the view.
The picture has one small line. It says the simulator helps her. Everything else it owes you goes in a proof card next to the pictures: DIR/film.proof.txt, and HOME.blend.proof.txt with --save.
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
from itertools import pairwise

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from plan_house import as_home, floor_plan_credit, span
from textures import apply_set_materials

GODOT = pathlib.Path(__file__).resolve().parents[1] / "godot"
MODELS, TEXTURES, ASSETS = GODOT / "models", GODOT / "textures", GODOT / "assets"
FILM_PEOPLE = pathlib.Path(__file__).resolve().with_name("film_people.py")
FPS, STEP, HOLD = 30, 0.1, 2
HIGH, POSTER, OFF_WALL = 1.25, 1.2, 0.006
RADII, SAME = {"seal": 0.30, "parts": 0.3487}, 0.01
MOST_TRIANGLES, FEW_TRIANGLES, PICTURE, TINY, NEARBY = 5000, 2000, 512, 64, 0.25
GLOWS = (("lamp", "Shade"), ("floor_lamp", "Shade"), ("hanging_lamp", "Shade"), ("monitor", "Screen"))
SAME_AS = {"kitchen": "kitchen_counter", "sink": "vanity"}
FACING = {"N": 0.0, "E": -math.pi / 2, "S": math.pi, "W": math.pi / 2}
INWARD = {"N": (0, -1), "S": (0, 1), "E": (-1, 0), "W": (1, 0)}
CAM_SMOOTH = 3.0
AIM_Z, CAM_AWAY, CAM_TILT = 0.6, 6.8, math.radians(45)
CAM_TURNS = [math.radians(a) for a in (-12, 12, -8, 8, -4, 4, 0)]
SHOT, LOOKS, GRID, BEST_FAR, NEAREST, FARTHEST, ELBOW, CLOSE, DEEP = 4.5, 5, 0.3, 2.4, 1.3, 4.5, 0.4, 1.2, 6.0
CAPTION_FAR = 0.2
FLAP_HZ, POWER_SHARE, REAR_LAG, SWING = 1.2, 0.35, 0.25, math.radians(40)
FLAPS = {"flap_front_left": (1, 0, 0), "flap_front_right": (-1, 1, 0), "flap_back_left": (1, 0, REAR_LAG), "flap_back_right": (-1, 1, REAR_LAG)}
FRONT = ("EyeL", "EyeR", "sensor1")
SHELVED = ("books", "figures")
CORD, SWAY = 0.0035, 0.012
BRAIN_ENDS = r"\.zip|\. | with \{"
SHOWN, MOST_SHOTS, LOOK_EVERY = 0.5, 0.9, 15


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
    ap.add_argument("--look", choices=("plain", "home"), default="plain")
    ap.add_argument("--view", choices=("inside", "above"))
    ap.add_argument("--without")
    ap.add_argument("--save")
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--check")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not (a.out or a.check or a.save):
        ap.error("say where the pictures go with --out")
    a.view = a.view or ("inside" if a.look == "home" else "above")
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
        starts_home = math.dist(trip["path"][0][:2], trip["nest"]) < SAME
        nest = "where her nest is, from the start" if starts_home else nest_in_view(trip["lidar_range"]) if "lidar_range" in trip else None
        return trip["brain"], f"{trip['senses'].rstrip('.')}. {told_her(*filter(None, [nest]))}"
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
    nest = nest_in_view(settings["LIDAR_RANGE"]) if own_map else "the whole floor plan with the nest"
    return (f"{pathlib.Path(settings['brain']).stem}. Hand-written code picks her next stop{slows}",
            f"{settings['LIDAR_RAYS']} distance rays{' and a map drawn from them' * own_map}, more than prototype 1 has. {told_her(nest, *['which rays hit a person'] * (int(settings.get('WALKERS', 0)) > 0))}")


def nest_in_view(far):
    return f"where the nest is once it is in view within {float(far):g} m"


def told_her(*more):
    told = ["exactly where she is", "how fast she goes", "which way she faces", *more]
    return f"The simulator also tells her {', '.join(told[:-1])}{',' * bool(more)} and {told[-1]}"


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
    shrink({p.image for p in pictures.values()})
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


def furniture_mesh(p, stock):
    """The model for this piece as one mesh standing on its own middle: the file the trip names, or the kit's model for its type."""
    kind = p["type"]
    path = GODOT / p["model"].removeprefix("res://") if p.get("model") else MODELS / "furniture" / f"{SAME_AS.get(kind, kind)}.glb"
    if not path.exists():
        raise SystemExit(f"there is no model for the {kind} in this trip: {path.name} is not in {path.parent}")
    if path not in stock:
        new = load(path)
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.select_all(action="DESELECT")
        parts, empty = ([o for o in new if (o.type == "MESH") == mesh] for mesh in (True, False))
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obj = parts[0]
        bpy.ops.object.transform_apply()
        if len(parts) > 1:
            bpy.ops.object.join()
        if "cc0" in path.parts:
            low, high = reach([obj])
            obj.data.transform(Matrix.Translation((*-(low + high)[:2] / 2, -low[2])))
        for mat in obj.data.materials:
            if (kind, mat.name.split(".")[0]) in GLOWS:
                shine(mat, mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3], 1.5)
        apply_set_materials([obj], TEXTURES)
        lighten(obj, kind, "cc0" in path.parts)
        stock[path] = obj.data
        for o in (obj, *empty):
            bpy.data.objects.remove(o)
    return stock[path]


def lighten(obj, kind, scanned):
    """Gives a model only the detail a film can show, once, so every copy of it in the house shares the same mesh and pictures."""
    obj.data.calc_loop_triangles()
    thin(obj, MOST_TRIANGLES)
    if len(obj.data.loop_triangles) < FEW_TRIANGLES and not scanned:
        edge = obj.modifiers.new("Soft", "BEVEL")
        edge.width, edge.segments, edge.limit_method, edge.harden_normals = 0.035 if "bed" in kind else 0.006, 2, "ANGLE", True
        apply(obj, edge)
    shrink({node.image for mat in obj.data.materials for node in mat.node_tree.nodes if node.type == "TEX_IMAGE" and node.image})


def apply(obj, change):
    obj.modifiers.move(len(obj.modifiers) - 1, 0)
    with bpy.context.temp_override(object=obj, active_object=obj):
        bpy.ops.object.modifier_apply(modifier=change.name)


def thin(obj, most):
    obj.data.calc_loop_triangles()
    if len(obj.data.loop_triangles) > most:
        fewer = obj.modifiers.new("Light", "DECIMATE")
        fewer.ratio = most / len(obj.data.loop_triangles)
        apply(obj, fewer)


def plain(image):
    """True when a tiny copy of this picture is the same to the eye: under 1 step of 255 away on average."""
    wide, tall = image.size
    block, dots = max(image.size) // TINY, np.empty(4 * wide * tall, np.float32)
    image.pixels.foreach_get(dots)
    dots = dots.reshape(tall, wide, 4)[:tall // block * block, :wide // block * block, :3]
    if not dots.size:
        return False
    blocks = dots.reshape(tall // block, block, wide // block, block, 3)
    return np.abs(blocks - blocks.mean(axis=(1, 3), keepdims=True)).mean() * 255 < 1


def shrink(pictures):
    for image in pictures:
        if max(image.size) > PICTURE:
            full = tuple(image.size)
            image.scale(*(max(1, side * PICTURE // max(full)) for side in full))
            if plain(image):
                image.scale(*(max(1, side * TINY // max(full)) for side in full))
            small = pathlib.Path(bpy.app.tempdir) / "small"
            image.save(filepath=str(small), quality=90)
            image.pack(data=small.read_bytes(), data_len=small.stat().st_size)


def put(name, p, at, turn, stock, size=None, inside=None):
    """The model at this spot, stretched to fill size as [along x, along y, high] in the house when the trip gives one. inside is the top it stands on: a model that would stick out over it, where she feels nothing, is made smaller."""
    mesh = furniture_mesh(p, stock)
    obj = add(name, mesh)
    obj.location, obj.rotation_euler = at, (0, 0, turn)
    points = np.array([v.co for v in mesh.vertices])
    have, sideways = np.ptp(points, axis=0), abs(math.sin(turn)) > 0.5
    if inside:
        obj.scale = (min(1, *(w / h for w, h in zip(inside[::-1] if sideways else inside, have))),) * 3
    if size:
        want = [size[1], size[0], size[2]] if sideways else size
        obj.scale = [w / h if w else 1 for w, h in zip(want, have)]
        off = [mid if w else 0 for mid, w in zip((points.min(axis=0) + points.max(axis=0)) / 2, want)]
        off[2] = points[:, 2].min()
        obj.location = Vector(at) - Matrix.Rotation(turn, 3, "Z") @ (Vector(off) * obj.scale)
    return obj


def middle(rect):
    return (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2


def across(rect):
    return rect[2] - rect[0], rect[3] - rect[1]


def clear_glass():
    mat = material("WindowGlass", (0.92, 0.97, 1.0), 0.02)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Alpha"].default_value = 0.12
    return mat


def build_house(trip):
    wood, paint = tiled("laminate_floor_02", (0.60, 0.38, 0.22), 0.7, 2.0, 0.4), tiled("beige_wall_001", (0.80, 0.77, 0.72), 0.05, 3.0, 0.9)
    stock = {}
    for i, rect in enumerate(trip["rooms"] + trip["doors"]):
        slab(f"Floor{i}", rect, -0.1, 0, wood)
    for name, slabs, mat in (("Wall", trip["shell"], paint), ("Glass", trip.get("glass", []), clear_glass())):
        for i, (x0, y0, x1, y1, high, *low) in enumerate(slabs):
            made = slab(f"{name}{i}", (x0, y0, x1, y1), *(low or [0]), high, mat)
            made.visible_shadow = name == "Wall"
    white = material("CeilingPaint", (0.82, 0.81, 0.79), 0.9)
    for i, (*rect, high) in enumerate(trip.get("ceilings", [])):
        slab(f"Ceiling{i}", rect, high, high + 0.1, white)
    for i, p in enumerate(trip["furniture"]):
        low, high = span(p)
        made = put(f"Piece{i}_{p['type']}", p, (*middle(p["rect"]), low), FACING[p["wall"]] + p.get("yaw", 0), stock, [*across(p["rect"]), high - low])
        if p["type"] == "hanging_lamp":
            lamp(f"{i}Hanging", made, below=True)
            if trip.get("ceilings"):
                x, y = middle(p["rect"])
                slab(f"Cord{i}", (x - CORD, y - CORD, x + CORD, y + CORD), high, trip["ceilings"][0][4], material("Cord", (0.025, 0.025, 0.028), 0.45))
        if p["type"] == "fish_tank":
            sway(made)
    for i, d in enumerate(trip["decor"]):
        name = f"Decor{i}_{d['type']}"
        if "on" in d:
            host, own = trip["furniture"][d["on"]], "model" in d
            shelved = d["type"] in SHELVED and not own
            made = put(name, d, (*middle(host["rect"]), 0 if shelved else span(host)[1]), FACING[host["wall"]], stock, None if own or shelved else [None, None, d["height"]], across(host["rect"]) if own else None)
        elif "rect" in d:
            made = put(name, d, (*middle(d["rect"]), 0), 0, stock, [*across(d["rect"]), d.get("height")])
        else:
            (x, y), (dx, dy) = d["at"], INWARD[d["wall"]]
            made = put(name, d, (x + dx * OFF_WALL, y + dy * OFF_WALL, POSTER), FACING[d["wall"]], stock)
            made.visible_camera = made.visible_shadow = any(high > POSTER and x0 - SAME <= x <= x1 + SAME and y0 - SAME <= y <= y1 + SAME for x0, y0, x1, y1, high, *_ in trip["shell"])
        if d["type"] in ("lamp", "floor_lamp"):
            lamp(i, made)
    nest = add("Nest")
    nest.location = (*trip["nest"], 0)
    load_whole(MODELS / "furniture" / "charging_dock.glb", nest)


def fish_points(tank):
    fins = {i for i, mat in enumerate(tank.data.materials) if mat.name.startswith(("fish", "Eye"))}
    return sorted({v for face in tank.data.polygons if face.material_index in fins for v in face.vertices})


def sway(tank):
    """The fish drift up and down a little, each at its own time. Nothing else in the tank moves."""
    fish = tank.vertex_groups.new(name="Fish")
    fish.add(fish_points(tank), 1, "REPLACE")
    wave = tank.modifiers.new("Sway", "WAVE")
    wave.vertex_group, wave.height, wave.width, wave.narrowness, wave.speed, wave.time_offset = fish.name, SWAY, 0.5, 4, 0.006, -1000


def lamp(i, shade, below=False):
    low, high = reach([shade])
    light = add(f"Lamp{i}", bpy.data.lights.new("Lamp", "POINT"))
    light.location = (*(low[:2] + high[:2]) / 2, low[2] - 0.06 if below else high[2] + 0.06)
    light.data.energy, light.data.color, light.data.shadow_soft_size = 14, (1.0, 0.62, 0.32), 0.06


def animate(obj, what, frames, values, blend="LINEAR"):
    """Keys every saved step and blends straight between them, or holds each one until the next with CONSTANT."""
    if not obj.animation_data:
        obj.animation_data_create().action = bpy.data.actions.new(obj.name)
    straight = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items[blend].value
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
        rig = film_people.load(p.get("look", film_people.LOOKS[i % len(film_people.LOOKS)]), p["pose"], f"Person{i}")
        for part in (m for m in film_people.meshes(rig) if not m.data.shape_keys):
            thin(part, MOST_TRIANGLES)
        film_people.mood(rig, p.get("mood", "neutral"))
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
        belfy.scale = (2 * trip.get("radius", RADII[body]) / (high[0] - low[0]),) * 3
    path = np.array(trip["path"], float)
    animate(belfy, "location", frames, np.column_stack([path[:, :2], np.full(len(path), HIGH)]))
    animate(belfy, "rotation_euler", frames, turning(path[:, 2]))
    return belfy, {obj.name: (obj, obj.matrix_basis.copy()) for obj in made if obj.name in FLAPS}


def flap(flaps, trip, seconds):
    """Turns each flap about its motor shaft like sim/godot/belfy_parts.gd, with the trip's saved power, on every film frame."""
    steps = range(len(trip["path"]))
    for name, (obj, rest) in flaps.items():
        way, side, late = FLAPS[name]
        beat = (FLAP_HZ * seconds - late) % 1
        stroke = np.where(beat < POWER_SHARE, 1 - 2 * beat / POWER_SHARE, -1 + 2 * (beat - POWER_SHARE) / (1 - POWER_SHARE))
        turns = -way * np.interp(seconds / STEP, steps, [p[side] for p in trip["power"]]) * SWING * stroke
        obj.rotation_mode = "QUATERNION"
        animate(obj, "rotation_quaternion", range(len(seconds)), [rest.to_quaternion() @ Quaternion((0, 0, 1), turn) for turn in turns])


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


def camera(lens):
    cam = bpy.context.scene.camera = add("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens, cam.data.clip_start = lens, 0.05
    return cam


def share_shown(eye, belfy):
    """How much of her a camera at eye sees, from 0 to 1: her middle, both sides, her top and her bottom."""
    her = belfy.matrix_world.translation.copy()
    ahead = (her - eye).normalized()
    side = ahead.cross(Vector((0, 0, 1))).normalized() * 0.22
    return np.mean([first_seen(eye, her + off) == "Belfy" for off in (Vector(), side, -side, side.cross(ahead) * 0.7, ahead.cross(side) * 0.7)])


def refuse_hidden(belfy, shots):
    """Stops the film when a shot doesn't show her. A frame counts when at least half of her is in the picture with nothing in front."""
    scene, bad = bpy.context.scene, []
    for first, last in shots:
        looks = np.unique(np.linspace(first, last, max(8, round((last - first) / LOOK_EVERY) + 1)).round().astype(int))
        good = 0
        for frame in looks:
            set_frame(int(frame))
            x, y, far = world_to_camera_view(scene, scene.camera, belfy.matrix_world.translation)
            good += 0 < x < 1 and 0 < y < 1 and far > 0 and share_shown(scene.camera.matrix_world.translation, belfy) >= SHOWN
        if good < MOST_SHOTS * len(looks):
            bad.append(f"I won't film frames {first} to {last}: she shows in only {good} of the {len(looks)} frames I looked at, {good / len(looks):.0%}, and a shot needs {MOST_SHOTS:.0%}")
    if bad:
        raise SystemExit("\n".join(bad))


def above(trip, belfy, frames, asked):
    """Above every wall, so it is never inside one, on the side whose walls the trip keeps low, from the angle that sees her most."""
    path = smoothed([p[:2] for p in trip["path"]], CAM_SMOOTH)
    away = [Vector((math.sin(t) * math.cos(CAM_TILT), -math.cos(t) * math.cos(CAM_TILT), math.sin(CAM_TILT))) * CAM_AWAY for t in CAM_TURNS]
    seen = np.zeros(len(away))
    steps = [k for k in range(len(path)) if any(first <= frames[k] <= last for first, last in asked)] or [0]
    looks = steps[::max(1, len(steps) // 100)]
    for k in looks:
        set_frame(round(frames[k]))
        near = math.dist(trip["path"][k][:2], trip["nest"]) < 1
        for i, off in enumerate(away):
            her, nest = sees(Vector((*path[k], AIM_Z)) + off, belfy, trip)
            seen[i] += her and (nest or not near)
    best = away[int(np.argmax(seen))]
    print(f"the camera sees her in {seen.max():.0f} of {len(looks)} looks along the trip")
    cam = camera(32)
    cam.rotation_euler = (-best).to_track_quat("-Z", "Y").to_euler()
    animate(cam, "location", frames, np.column_stack([path, np.full(len(path), AIM_Z)]) + np.array(best))
    return cam, asked


def openness(eye, ahead):
    """How far the picture reaches, from 0 to 1, with a window counting as far. Below 0 when the camera would touch something, or when close things fill an eighth of the picture."""
    def reaches(way):
        hit, where, _, _, obj, _ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), eye, way, distance=DEEP)
        return (where - eye).length if hit and not obj.name.startswith("Glass") else DEEP
    around = min(reaches(Matrix.Rotation(math.radians(a), 3, "Z") @ ahead) for a in range(0, 360, 30))
    fan = np.array([reaches((Matrix.Rotation(math.radians(a), 3, "Z") @ ahead + Vector((0, 0, up))).normalized()) for a in range(-35, 36, 10) for up in (-0.3, 0, 0.3)])
    return fan.mean() / DEEP - (around < ELBOW) - ((fan < CLOSE).mean() > 0.12)


def inside(trip, belfy, frames, asked):
    """A camera at her height that stands still in a room for each shot. Shots are planned inside the asked frames only. Every shot takes the free spot that sees her the whole time, near her, with her face toward it, and that looks different from the shot before."""
    path, last_way = np.array(trip["path"], float)[:, :3], None
    spots = np.array([(x, y) for x0, y0, x1, y1 in trip["rooms"] + trip["doors"] for x in np.arange(x0 + ELBOW, x1 - ELBOW, GRID) for y in np.arange(y0 + ELBOW, y1 - ELBOW, GRID)])
    for x0, y0, x1, y1 in (p["rect"] for p in trip["furniture"] if span(p)[0] < HIGH < span(p)[1]):
        spots = spots[(spots[:, 0] < x0 - ELBOW) | (spots[:, 0] > x1 + ELBOW) | (spots[:, 1] < y0 - ELBOW) | (spots[:, 1] > y1 + ELBOW)]
    shots = [shot for first, last in sorted(asked) for shot in pairwise(np.linspace(first, last + 1, max(1, round((last + 1 - first) / FPS / SHOT)) + 1).round())]
    cam, eyes, turns, saw = camera(24), [], [], 0
    for first, last in shots:
        looks = np.interp(np.linspace(first, last - 1, LOOKS), frames, range(len(path))).round().astype(int)
        x, y, facing = path[looks].T
        away = (x + 1j * y)[None] - (spots @ [1, 1j])[:, None]
        far, aim = np.abs(away), away.mean(axis=1)
        framed = (np.abs(np.angle(away / aim[:, None])) < math.radians(28)) & (far > NEAREST) & (far < FARTHEST)
        nice = 0.4 * np.cos(np.angle(-away) - facing).mean(axis=1) - 0.3 * np.abs(far.mean(axis=1) - BEST_FAR)
        if eyes:
            nice -= (np.hypot(*(spots - eyes[-1][:2]).T) < 1.2) & (np.abs(np.angle(aim / last_way)) < math.radians(30))
        seen = np.zeros(framed.shape)
        tried = np.argsort(-10 * framed.mean(axis=1) - nice)[:200]
        for n, k in enumerate(looks):
            set_frame(round(frames[k]))
            near = math.dist(path[k, :2], trip["nest"]) < 1
            for i in tried[framed[tried, n]]:
                eye = Vector((*spots[i], HIGH))
                if not near or sees(eye, belfy, trip)[1]:
                    side = Vector((away[i, n].imag, -away[i, n].real, 0)).normalized() * 0.22
                    seen[i, n] = np.mean([first_seen(eye, belfy.matrix_world.translation + off) == "Belfy" for off in (side, -side, Vector((0, 0, 0.15)), Vector((0, 0, -0.15)))])
        ahead = [Vector((a.real, a.imag, 0)).normalized() for a in aim]
        i = max(tried, key=lambda i: 10 * seen[i].mean() + nice[i] + 2 * openness(Vector((*spots[i], HIGH)), ahead[i]))
        saw, last_way = saw + seen[i].sum(), aim[i]
        eyes.append([*spots[i], HIGH])
        turns.append((ahead[i] - Vector((0, 0, 0.09))).to_track_quat("-Z", "Y").to_euler())
    print(f"the camera sees her in {saw:.0f} of {LOOKS * len(eyes)} looks along the trip")
    starts = [first - 0.5 for first, _ in shots]
    animate(cam, "location", starts, eyes, "CONSTANT")
    animate(cam, "rotation_euler", starts, turns, "CONSTANT")
    return cam, [(int(first), int(last) - 1) for first, last in shots]


def add_caption(cam, trip, who, speed):
    """One small line. Every second of the trip has its own words, keyed to show only then, so a saved home tells the true time too."""
    white, dark = material("CaptionWhite", (1, 1, 1), glow=1.5), material("CaptionPlate", (0.02, 0.02, 0.025))
    dark.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.6
    half = CAPTION_FAR * cam.data.sensor_width / 2 / cam.data.lens
    low = -half * 9 / 16
    plate = add("CaptionPlate", bpy.data.meshes.new("CaptionPlate"), cam)
    plate.data.from_pydata([(x, y, -1.001 * CAPTION_FAR) for x, y in ((-1.1 * half, 1.1 * low), (1.1 * half, 1.1 * low), (1.1 * half, low + 0.052 * half), (-1.1 * half, low + 0.052 * half))], [], [(0, 1, 2, 3)])
    plate.data.materials.append(dark)
    font = bpy.data.fonts.load(bpy.utils.system_resource("DATAFILES", path="fonts") + "/Inter.woff2")

    def write(name, words, side):
        line = add(name, bpy.data.curves.new(name, "FONT"), cam)
        line.location, line.data.align_x = ((0.97 if side == "RIGHT" else -0.97) * half, low + 0.016 * half, -CAPTION_FAR), side
        line.data.body, line.data.size, line.data.font, line.data.resolution_u = words, 0.026 * half, font, 3
        line.data.materials.append(white)
        return line
    title, brain, _ = who
    eyes = "Her eyes are pretend.  " * any("NOT REAL" in said for said in read_by(trip))
    lines = [plate, write("Caption", f"{title}.  The simulator tells her where she is.  {eyes}Brain {re.split(BRAIN_ENDS, brain)[0]}", "LEFT")]
    said = [told(trip, frame * speed / FPS, speed) for frame in range(math.ceil((len(trip["path"]) - 1) * STEP * FPS / speed) + 1)]
    starts = [0, *(k for k in range(1, len(said)) if said[k] != said[k - 1])]
    for start, end in zip(starts, [*starts[1:], 1e6], strict=True):
        lines.append(write(f"Clock{start}", said[start], "RIGHT"))
        for hide in ("hide_render", "hide_viewport"):
            animate(lines[-1], hide, (start - 1, start, end), [[1], [0], [1]], "CONSTANT")
    for obj in lines:
        obj.visible_diffuse = obj.visible_glossy = obj.visible_transmission = obj.visible_volume_scatter = obj.visible_shadow = False


def read_by(trip):
    """What read the faces people had, in the day's own words."""
    return sorted({e["data"]["eyes"]["from"] for e in trip.get("events", []) if e["what"] == "look"})


def cut_waits(trip):
    """The waits a saved day leaves out, as (first step, last step, minutes). The gap sits between landing on the dock and a full battery."""
    said = [e for e in trip.get("events", []) if e["what"] == "charging"]
    return [(e["step"], next((full["step"] for full in said if full["step"] > e["step"]), len(trip["path"])), e["data"]["minutes"]) for e in said if "minutes" in e["data"]]


def card(trip, who, a):
    """Everything the picture owes whoever watches, for the proof card next to it."""
    title, brain, senses = who
    home = f"Home: {trip['real']['name']}, a real floor plan" if "real" in trip else f"Practice house {trip['seed']}, level {trip['level']}"
    said = [title, home, f"Brain: {brain}", f"Senses: {senses}", *(f"Her face reading is {eyes}" for eyes in read_by(trip))]
    said += [f"A wait of about {minutes:.0f} minutes at her dock is cut out between {clock(first * STEP)} and {clock(last * STEP)} on the clock, so that part isn't real speed. The minutes are a guess" for first, last, minutes in cut_waits(trip)]
    said += [f"The simulator is flat and saves no height, so her {HIGH:g} m height is made up for the film", "The simulator feels her as a circle, so a fin tip can go a few centimeters into a wall"]
    kinds = {p["type"] for p in trip["furniture"]}
    extras = ["the soft light in the rooms", "the light on her edges"] * (a.look == "home") + ["the cord on a hanging lamp"] * ("hanging_lamp" in kinds and a.view == "inside") + ["the sway of the fish"] * ("fish_tank" in kinds)
    said += [f"Only for the film, not in the simulator: {', '.join(extras)}"] * bool(extras) + ["Near walls are cut low to see in"] * (a.view == "above")
    said += [trip[k] for k in ("rules", "power_from") if k in trip] + [f"Left out: {said}" for said in [trip.get("left_out")] if said] + list(trip.get("guesses", []))
    if floor_plan_credit(trip):
        said += [trip["real"]["credits"], "We changed the plan: walls snapped to a 5 cm grid, and the furniture is ours"]
    return f"made by: blender -P sim/blender/film.py -- {' '.join(sys.argv[sys.argv.index('--') + 1:])}\nfrom: {a.trip}\nshows: {' '.join(s.rstrip('.') + '.' for s in said)}\n"


def clock(seconds):
    return f"{int(seconds + 1e-6) // 60}:{int(seconds + 1e-6) % 60:02d}"


def told(trip, seconds, speed):
    whole = (len(trip["path"]) - 1) * STEP
    pace = "real speed" if speed == 1 else f"{speed:g}x real speed"
    pace = next((f"about {minutes:.0f} minutes are cut out here" for first, last, minutes in cut_waits(trip) if first * STEP - 1e-6 <= seconds < last * STEP - 1e-6), pace)
    ending = ("  She made it to her nest" if trip["landed"] else "  She did not reach her nest") if seconds >= whole - 1e-6 else ""
    return f"{clock(min(seconds, whole))} of {clock(whole)}, {pace}.{ending}"


def drop_unused_pictures():
    """Throws out every picture that no surface or sky shows, so the saved home doesn't carry it."""
    for tree in (thing.node_tree for thing in (*bpy.data.materials, *bpy.data.worlds) if thing.node_tree):
        used, todo = set(), [node for node in tree.nodes if node.type.startswith("OUTPUT")]
        while todo:
            node = todo.pop()
            if node not in used:
                used.add(node)
                todo += [link.from_node for socket in node.inputs for link in socket.links]
        for node in [node for node in tree.nodes if node.type in ("TEX_IMAGE", "TEX_ENVIRONMENT") and node not in used]:
            tree.nodes.remove(node)
    bpy.data.orphans_purge(do_recursive=True)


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


def use_graphics_card():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if not any(device.use for device in prefs.devices):
        raise SystemExit("no graphics card found, and I don't render on the processor")


def set_render(samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_graphics_card()
    c = scene.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.use_animated_seed = "GPU", samples, True, 0.02, False
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPTIX", "RGB_ALBEDO_NORMAL"
    c.sample_clamp_indirect, c.max_bounces, c.diffuse_bounces, c.caustics_reflective, c.caustics_refractive = 30, 8, 3, False, False
    scene.render.use_persistent_data = scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage, scene.render.fps = 1920, 1080, 100, FPS
    scene.render.compositor_device = "GPU"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def hide_unseen(cam, frames):
    """Leaves furniture that no asked picture can hold out of the render, so it costs nothing."""
    scene, unseen = bpy.context.scene, [o for o in bpy.context.scene.objects if o.name.startswith(("Piece", "Decor"))]
    for frame in frames:
        set_frame(frame)
        for obj in list(unseen):
            x, y, far = np.array([world_to_camera_view(scene, cam, obj.matrix_world @ Vector(c)) for c in obj.bound_box]).T
            if far.max() > 0 and x.min() < 1 + NEARBY and x.max() > -NEARBY and y.min() < 1 + NEARBY and y.max() > -NEARBY:
                unseen.remove(obj)
    for obj in unseen:
        obj.hide_render = True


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
                              "hidden": any(o.hide_render or not o.visible_camera for o in real),
                              "mood": next((key.name for o in real if o.data.shape_keys for key in o.data.shape_keys.key_blocks[1:] if key.value), "neutral"),
                              "sweater": next((list(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3] for o in real for m in o.data.materials if m and m.name.startswith("Sweater")), None),
                              "feet": [list(root.matrix_world @ bone.head) for bone in root.pose.bones if bone.name.startswith("foot.")] if root.type == "ARMATURE" else []}
    eye = scene.camera.matrix_world.translation.copy()
    her, nest = sees(eye, belfy, trip)
    turn = objects["Belfy"]["turn"]
    (low, high), eyes = (reach([o for o in belfy.children_recursive if o.name.split(".")[0] in part], turn) for part in (("Body",), FRONT))
    ahead = sum(eyes) - low - high
    objects["Belfy"] |= {"size": [float(v) for v in high - low], "eyes": turn + math.atan2(ahead[1], ahead[0])}

    def shown(obj):
        return np.array([world_to_camera_view(scene, scene.camera, obj.matrix_world @ Vector(c))[:2] for c in obj.bound_box])
    x, y, _ = world_to_camera_view(scene, scene.camera, belfy.matrix_world.translation)
    words = {o.data.body: shown(o) for o in scene.objects if o.type == "FONT" and not o.hide_render}
    top, clock_at = shown(bpy.data.objects["CaptionPlate"])[:, 1].max(), max(spot[:, 0].min() for spot in words.values())
    spilled = [said for said, spot in words.items() if spot.min() < 0 or spot[:, 1].max() > top or spot[:, 0].max() > (1 if spot[:, 0].min() == clock_at else clock_at)]
    tank = next((o for o in scene.objects if o.name.endswith("_fish_tank")), None)
    fish = [list(tank.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices[v].co) for v in fish_points(tank)[::40]] if tank else []
    return {"objects": objects, "fish": fish, "camera": list(eye), "aim": scene.camera.matrix_world.to_euler().z, "sees_her": her and 0 < x < 1 and 0 < y < 1, "sees_nest": nest, "caption": list(words), "spilled": spilled,
            "flaps": {name: (rest.inverted() @ obj.matrix_local).to_euler().z for name, (obj, rest) in flaps.items()}}


def main():
    a = args()
    trip = json.loads(pathlib.Path(a.trip).read_text(encoding="utf-8"))
    check_body(trip, a.body)
    kept = all(in_git(file) for file in (a.trip, a.results) if file)
    who = "Simulator, real saved flight" if kept else "Simulator, not a committed flight", *flown_by(trip, a.results)
    trip = as_home(trip, a.view)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    frames = np.arange(len(trip["path"])) * STEP * FPS / a.speed
    asked = [(int(first), int(last or first)) for first, _, last in (part.partition("-") for part in (a.frames or f"0-{math.ceil(frames[-1]) + HOLD * FPS}").split(","))]
    build_house(trip)
    for i, p in enumerate(trip.get("people", [])):
        add_person(i, p, np.array([now[i] for now in trip["walks"]], float) if "walks" in trip else None, frames)
    belfy, flaps = add_belfy(trip, a.body, a.parts, frames)
    flap(flaps, trip, np.arange(math.ceil(frames[-1]) + HOLD * FPS + 1) * a.speed / FPS)
    cam, shots = {"inside": inside, "above": above}[a.view](trip, belfy, frames, asked)
    refuse_hidden(belfy, shots)
    add_caption(cam, trip, who, a.speed)
    add_light(trip)
    set_render(a.samples)
    bpy.context.scene.render.resolution_percentage = a.percent
    if a.look == "home":
        import nice_look
        nice_look.dress(trip, belfy, bpy.data.objects["Sun"])
        if a.without:
            nice_look.without(a.without)
    drop_unused_pictures()

    if a.check:
        shown = {}
        for frame in a.check.split(","):
            set_frame(int(frame))
            shown[frame] = look(belfy, flaps, trip)
        drawn_on = sorted({d.type for d in bpy.context.preferences.addons["cycles"].preferences.devices if d.use})
        return print("SCENE " + json.dumps({"frames": shown, "view": a.view, "card": card(trip, who, a), "draws_on": drawn_on}))
    scene = bpy.context.scene
    hide_unseen(scene.camera, sorted({f for first, last in asked for f in (*range(first, last, FPS // 3), last)}))
    if a.save:
        set_frame(asked[0][0])
        bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path(a.save).resolve()), compress=True)
        pathlib.Path(f"{a.save}.proof.txt").write_text(card(trip, who, a), encoding="utf-8")
    if not a.out:
        return None
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "film.proof.txt").write_text(card(trip, who, a), encoding="utf-8")
    scene.render.filepath = str(out / "####")
    for scene.frame_start, scene.frame_end in asked:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
