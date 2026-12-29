"""Shoots each look word on and off in a small test home, for test_nice_look.py and the proof sheet.

Run: blender -b --factory-startup -P sim/blender/tests/nice_look_probe.py -- OUT_DIR PERCENT SAMPLES
A thing whose real model is not in the repo yet is a plain stand-in made of boxes. Stand-ins live only in this file.
"""
import json
import pathlib
import sys

import bpy
from mathutils import Vector

BLENDER = pathlib.Path(__file__).resolve().parents[1]
MODELS = BLENDER.parent / "godot" / "models"
sys.path.insert(0, str(BLENDER))
import nice_look as look

ROOMS = [[0, 0, 5, 4], [5.1, 0, 7.6, 4]]
STAND_INS = {
    "floor_lamp": [("metal", 0.03, 0.03, 0, 1.3), ("shade", 0.35, 0.35, 1.25, 1.6), ("bulb", 0.08, 0.08, 1.38, 1.46)],
    "tv": [("screen", 1.23, 0.08, 0.39, 1.11)],
    "fish_tank": [("wood_walnut", 1.22, 0.46, 0, 0.7), ("glass", 1.22, 0.46, 0.7, 1.28), ("water", 1.18, 0.42, 0.74, 1.2)],
    "standing_mirror": [("mirror", 0.78, 0.06, 0, 1.96)],
    "bar_stool": [("wood_oak", 0.4, 0.4, 0.6, 0.65), *[("metal", 0.04, 0.04, 0, 0.6, dx, dy) for dx in (-0.16, 0.16) for dy in (-0.16, 0.16)]],
    "sideboard": [("wood_walnut", 1.6, 0.4, 0, 0.9)],
    "bookshelf": [("wood_oak", 0.9, 0.3, 0, 1.8)],
    "toilet": [("ceramic_white", 0.4, 0.6, 0, 0.8)],
}
PIECES = [("standing_mirror", 0.8, 3.95), ("floor_lamp", 1.6, 3.7), ("tv", 2.6, 3.9), ("bookshelf", 3.9, 3.8), ("fish_tank", 4.2, 1.9), ("bar_stool", 1.0, 1.6),
          ("sideboard", 2.6, 0.5), ("toilet", 6.3, 3.6)]
SHOTS = {look.NOISE: ("sideboard", 2.0), look.NORMAL: ("tiles", 1.3), look.ROUGH: ("tiles", 2.6), look.AO: ("bookshelf", 2.6), look.SHADOW: ("bar_stool", 2.0), look.SSS: ("floor_lamp", 1.9),
         look.MIRROR: ("standing_mirror", 3.2), look.CAUSTIC: ("fish_tank", 2.3), look.RIM: ("Belfy", 1.6), look.FOG: ("home", 9.0), look.BLOOM: ("floor_lamp", 2.2), look.ACES: ("home", 6.5)}


COLORS = {"wood_oak": (0.62, 0.45, 0.28), "wood_walnut": (0.30, 0.19, 0.12)}


def mat(name, color=(0.6, 0.6, 0.6)):
    made = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    look.shader(made).inputs["Base Color"].default_value = (*COLORS.get(name, color), 1)
    return made


def cube(name, x0, y0, z0, x1, y1, z1, skin):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    obj = bpy.context.object
    obj.name, obj.scale = name, (x1 - x0, y1 - y0, z1 - z0)
    obj.data.materials.append(skin)
    return obj


def model(name, path):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=str(path))
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    for obj in bpy.context.selected_objects:
        if obj.parent is None:
            obj.parent = root
    return root


def piece(i, kind, x, y):
    name, path = f"Piece{i}_{kind}", MODELS / "furniture" / f"{kind}.glb"
    if path.exists():
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.import_scene.gltf(filepath=str(path))
        obj, = bpy.context.selected_objects
        obj.location = x, y, 0
    else:
        parts = [cube(name, x + dx - w / 2, y + dy - d / 2, z0, x + dx + w / 2, y + dy + d / 2, z1, mat(skin)) for skin, w, d, z0, z1, dx, dy in ((*p, 0, 0)[:7] for p in STAND_INS[kind])]
        bpy.ops.object.select_all(action="DESELECT")
        for part in parts:
            part.select_set(True)
        bpy.context.view_layer.objects.active = obj = parts[0]
        bpy.ops.object.join()
    obj.name = name


def home():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for i, (a, b, c, d) in enumerate(ROOMS):
        cube(f"Floor{i}", a, b, -0.1, c, d, 0, mat("Wood"))
    for i, (a, b, c, d) in enumerate([(-0.1, 4, 7.7, 4.1), (-0.1, 0, 0, 4), (5, 0, 5.1, 4), (7.6, 0, 7.7, 4)]):
        cube(f"Wall{i}", a, b, 0, c, d, 2.5, mat("Paint", (0.8, 0.7, 0.6)))
    for i, p in enumerate(PIECES):
        piece(i, *p)
    model("Person0", MODELS / "film" / "person_a.glb").location = 3.4, 2.2, 0
    belfy = model("Belfy", MODELS / "belfy.glb")
    belfy.location = 2.4, 1.9, 1.25
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    bpy.context.collection.objects.link(sun)
    bpy.context.scene.world = bpy.data.worlds.new("World")
    trip = {"seed": 1, "room": [7.6, 4], "rooms": ROOMS, "furniture": [{"type": k, "rect": [x - 0.1, y - 0.1, x + 0.1, y + 0.1]} for k, x, y in PIECES]}
    return trip, belfy, sun


def box_of(obj):
    seen = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points = [seen.matrix_world @ v.co for v in seen.data.vertices]
    return [f(p[i] for p in points) for f in (min, max) for i in range(3)]


def boxes(names):
    bpy.context.view_layer.update()
    return {n: box_of(bpy.data.objects[n]) for n in names}


def round_the_tank_lamp():
    """What is right above and right below the lamp the look puts in the fish tank."""
    bpy.context.view_layer.update()
    lamp, found = next(o for o in bpy.context.scene.objects if o.name.endswith("fish_tank_light")), {}
    for word, way in (("above", 1), ("below", -1)):
        hit, _, _, face, obj, _ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), lamp.matrix_world.translation, (0, 0, way))
        found[word] = look.called(obj.data.materials[obj.data.polygons[face].material_index]) if hit else None
    return found


def aim(target, far):
    if target == "home":
        mid, way = Vector((3.0, 2.2, 0.7)), Vector((-0.15, -0.8, 0.75))
    elif target == "tiles":
        mid, way = Vector((6.4, 2.0, 0)), Vector((0.15, -0.8, 0.45))
    else:
        root = next(o for o in bpy.context.scene.objects if o.name == target or o.name.endswith("_" + target))
        edges = [box_of(o) for o in (root, *root.children_recursive) if o.type == "MESH"]
        low, high = (Vector(f(e[k + i] for e in edges) for i in range(3)) for k, f in ((0, min), (3, max)))
        mid, way = (low + high) / 2, Vector((-0.35, -0.85, 0.35))
        if target == "standing_mirror":
            way = Vector((0.45, -0.85, 0.3))
        elif target == "floor_lamp":
            mid.z = 1.45
        elif target == "bar_stool":
            mid.z, way = 0.2, Vector((-0.3, -0.7, 0.8))
    cam = bpy.context.scene.camera
    cam.location = mid + way.normalized() * far
    cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()


def main():
    out, percent, samples = sys.argv[sys.argv.index("--") + 1:]
    out = pathlib.Path(out).resolve()
    trip, belfy, sun = home()
    scene = bpy.context.scene
    scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(scene.camera)
    scene.camera.data.lens = 32
    names = [o.name for o in scene.objects if o.type == "MESH"]
    before = boxes(names)
    look.dress(trip, belfy, sun)
    (out / "boxes.json").write_text(json.dumps({"before": before, "after": boxes(names), "tank": round_the_tank_lamp()}))
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device, scene.cycles.samples, scene.cycles.denoiser, scene.cycles.denoising_use_gpu = "GPU", int(samples), "OPENIMAGEDENOISE", True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1920, 1080, int(percent)
    scene.render.use_persistent_data = True
    for i, (word, shot) in enumerate(SHOTS.items()):
        aim(*shot)
        for state in ("on", "off"):
            put_back = look.without(word) if state == "off" else None
            scene.render.filepath = str(out / f"{i:02d}_{state}.png")
            bpy.ops.render.render(write_still=True)
        put_back()
    aim("fish_tank", 6.0)
    scene.camera.location.z += 0.42
    scene.camera.data.lens, scene.render.filepath = 420, str(out / "tank.png")
    bpy.ops.render.render(write_still=True)
    aim("Person0", 6.0)
    scene.camera.location.z += 0.72
    scene.camera.data.lens, scene.render.filepath = 420, str(out / "hair.png")
    bpy.ops.render.render(write_still=True)


main()
