"""Shows the household pieces beside a 1.72 m person outline and Belfy's 0.70 m balloon at her flying height, 6 to a sheet.

Run: blender -b --factory-startup --python-exit-code 1 -P sim/blender/furniture_sheet.py -- OUT_DIR piece [piece ...]
It reads the saved glb files, so it shows what the film gets. A piece name can carry its hanging height, like tv@0.39.
"""
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from textures import apply_set_materials

MODELS = pathlib.Path(__file__).resolve().parents[1] / "godot" / "models"
WIDE, HIGH, ACROSS = 640, 480, 3
PERSON, BALLOON, FLYING = 1.72, 0.70, 1.25


def flat(name, color, rough=0.9, metal=0.0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    for key, value in (("Base Color", (*color, 1)), ("Roughness", rough), ("Metallic", metal)):
        bsdf.inputs[key].default_value = value
    return mat


def load(path):
    bpy.ops.import_scene.gltf(filepath=str(path))
    found = list(bpy.context.selected_objects)
    for obj in found:
        obj.rotation_mode = "XYZ"
    return found


def box_of(objects):
    points = [o.matrix_world @ Vector(c) for o in objects if o.type == "MESH" for c in o.bound_box]
    return Vector(map(min, zip(*points))), Vector(map(max, zip(*points)))


def light(where, power, size, target=(0, 0, 0.8)):
    lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "AREA"))
    lamp.data.energy, lamp.data.size, lamp.location = power, size, where
    lamp.rotation_euler = (Vector(target) - lamp.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(lamp)


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 64, True
    scene.view_settings.view_transform = "Standard"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.render.resolution_x, scene.render.resolution_y = WIDE, HIGH
    scene.world = bpy.data.worlds.new("World")
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.86, 0.89, 0.93, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    light((-2.6, -3.2, 3.6), 140, 2.4)
    light((3.4, -2.4, 2.2), 45, 2.0)
    for turn, y, mat in ((0, 0, flat("floor", (0.55, 0.50, 0.45))), (math.pi / 2, 0.75, flat("wall", (0.74, 0.72, 0.69)))):
        bpy.ops.mesh.primitive_plane_add(size=30, location=(0, y, 0), rotation=(turn, 0, 0))
        bpy.context.object.data.materials.append(mat)
    return scene


def cell(scene_file, name, lift):
    scene = stage()
    piece = load(MODELS / "furniture" / f"{name}.glb")
    bpy.context.view_layer.update()
    apply_set_materials([o for o in piece if o.type == "MESH"], MODELS.parent / "textures")
    low, high = box_of(piece)
    for obj in (o for o in piece if o.parent is None):
        obj.location.z += lift
    person = load(MODELS / "person.glb")
    bpy.context.view_layer.update()
    feet, head = box_of(person)
    gray = flat("outline", (0.10, 0.11, 0.13))
    for obj in person:
        if obj.type == "MESH":
            obj.data.materials.clear()
            obj.data.materials.append(gray)
    size = PERSON / (head.z - feet.z)
    left = low.x - 0.42
    for obj in (o for o in person if o.parent is None):
        obj.matrix_world = Matrix.Translation((left, 0.25, -feet.z * size)) @ Matrix.Diagonal((size, 0.06, size, 1)) @ obj.matrix_world
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=BALLOON / 2, location=(high.x + 0.45, 0.1, FLYING))
    balloon = bpy.context.object
    balloon.scale.y = 0.55
    bpy.ops.object.shade_smooth()
    balloon.data.materials.append(flat("foil", (0.86, 0.87, 0.90), 0.22, 1.0))
    bpy.ops.object.text_add(location=(left - 0.2, min(-0.5, low.y - 0.2), 0.002))
    words, d = bpy.context.object, high - low
    words.data.body = f"{name}  {d.x:.2f} x {d.y:.2f} x {d.z:.2f} m" + (f"\nstarts {lift:.2f} m up" if lift else "")
    words.data.size = 0.09 * max(1, (d.x + 1.6) / 2.4)
    words.data.materials.append(flat("ink", (0.02, 0.02, 0.02)))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera, cam.data.lens = cam, 50
    tall = max(1.75, lift + d.z)
    look = Vector(((left + high.x + 0.55) / 2, 0, tall / 2 - 0.02))
    cam.location = look + Vector((0.42, -1.0, 0.36)).normalized() * max(2.4 * tall, 1.62 * (high.x + 1.05 - left))
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(scene_file)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(scene_file))
    pixels = np.empty(WIDE * HIGH * 4, np.float32)
    image.pixels.foreach_get(pixels)
    scene_file.unlink()
    return pixels.reshape(HIGH, WIDE, 4)


out, *names = sys.argv[sys.argv.index("--") + 1:]
out = pathlib.Path(out).resolve()
out.mkdir(parents=True, exist_ok=True)
for first in range(0, len(names), 6):
    batch = [(name, float(lift or 0)) for name, _, lift in (n.partition("@") for n in names[first:first + 6])]
    rows = math.ceil(len(batch) / ACROSS)
    sheet = np.ones((rows * HIGH, ACROSS * WIDE, 4), np.float32)
    for i, (name, lift) in enumerate(batch):
        row, col = rows - 1 - i // ACROSS, i % ACROSS
        sheet[row * HIGH:(row + 1) * HIGH, col * WIDE:(col + 1) * WIDE] = cell(out / "cell.png", name, lift)
    image = bpy.data.images.new("sheet", ACROSS * WIDE, rows * HIGH)
    image.pixels.foreach_set(sheet.ravel())
    image.filepath_raw, image.file_format = str(out / f"sheet_{first // 6 + 1}.png"), "PNG"
    image.save()
    print("wrote", image.filepath_raw)
