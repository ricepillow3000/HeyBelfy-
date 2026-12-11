"""Builds Belfy (a soft white baby seal) from primitives and exports sim/godot/models/belfy.glb.

Run: blender -b --factory-startup --python-exit-code 1 --python sim/blender/make_belfy.py -- [--no-render] [--out file.glb]
+X is forward (her head). Body is 0.30 m long, to match the physics RADIUS of 0.15 m.
The glb bytes change on every rebuild (vertex order), the shape does not, so the tests compare names and sizes, not bytes.
"""
import argparse
import atexit
import os
import math
import pathlib
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
A, B, C = 0.15, 0.13, 0.12  # half length, half width, half height (wider than tall)

parser = argparse.ArgumentParser()
parser.add_argument("--no-render", action="store_true")
parser.add_argument("--out", default=str(ROOT / "sim" / "godot" / "models" / "belfy.glb"))
parser.add_argument("--render-out", default=str(ROOT / "sim" / "runs" / "belfy_render.png"))
parser.add_argument("--front-out", default=str(ROOT / "sim" / "runs" / "belfy_render_front.png"))
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()


def material(name, color, roughness, **extra):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    for key, value in extra.items():
        bsdf.inputs[key.replace("_", " ")].default_value = value
    return mat


WHITE = material("BelfyWhite", (0.96, 0.97, 1.0, 1), 0.25, Subsurface_Weight=0.15, Subsurface_Radius=(0.4, 0.3, 0.3),
                 Coat_Weight=0.3, Coat_Roughness=0.1)
BLACK = material("BelfyBlack", (0.01, 0.01, 0.015, 1), 0.04, Coat_Weight=1.0, Coat_Roughness=0.02)
MOUTH = material("BelfyMouth", (0.02, 0.015, 0.03, 1), 0.45)
NOSE = material("BelfyNose", (0.02, 0.015, 0.03, 1), 0.3)
PINK = material("BelfyPink", (1.0, 0.42, 0.55, 1), 0.5, Subsurface_Weight=0.2)
SHINE = material("BelfyShine", (1, 1, 1, 1), 0.2, Emission_Strength=2.0, Emission_Color=(1, 1, 1, 1))


def blob(name, radii, center, mat, location=(0, 0, 0), shape=None, segments=48):
    """An ellipsoid whose mesh is already sized and offset, so the object origin is where I want it."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * radii[0] + center[0], v.co.y * radii[1] + center[1], v.co.z * radii[2] + center[2]))
        if shape:
            shape(v)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    bpy.context.collection.objects.link(obj)
    return obj


def add_part(obj, other, slot_mat):
    """Folds a small extra blob into obj as a material slot (so no extra named object)."""
    if slot_mat not in obj.data.materials[:]:
        obj.data.materials.append(slot_mat)
    slot = obj.data.materials[:].index(slot_mat)
    first = len(obj.data.polygons)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.from_mesh(other.data)
    bm.faces.ensure_lookup_table()
    for face in list(bm.faces)[first:]:
        face.material_index = slot
        face.smooth = True
    bm.to_mesh(obj.data)
    bm.free()
    bpy.data.objects.remove(other)


HEAD = 0.10  # the front is a bit taller and rounder than the back


def egg(v):
    f = 1 + HEAD * (v.co.x / A)
    v.co.y *= f
    v.co.z *= f


def surf(yaw, pitch, inset=0.0):
    """Point on her body seen from the center: yaw left of straight ahead (+X), pitch above the middle (degrees)."""
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)))
    f = 1.0
    for _ in range(4):
        t = 1 / math.sqrt((d.x / A) ** 2 + (d.y / (B * f)) ** 2 + (d.z / (C * f)) ** 2)
        f = 1 + HEAD * (t * d.x / A)
    return d * (t - inset)


body = blob("Body", (A, B, C), (0, 0, 0), WHITE, shape=egg, segments=40)
nose_at = surf(0, -4, 0.002)
add_part(body, blob("Part", (0.012, 0.017, 0.011), nose_at, BLACK, segments=16), NOSE)
for i in range(21):
    k = (i - 10) / 10  # tiny smile: a thin dark curve of little beads
    dot = surf(k * 15, -19 + 7 * k * k, -0.0005)
    add_part(body, blob("Part", (0.0032, 0.0032, 0.0032), dot, BLACK, segments=8), MOUTH)
for sign in (1, -1):
    add_part(body, blob("Part", (0.032, 0.009, 0.018), surf(sign * 158, -14, 0.004) + Vector((-0.016, sign * 0.012, 0)), WHITE,
                        segments=16), WHITE)
body.modifiers.new("Soft", "SUBSURF")
body.modifiers["Soft"].levels = 1
body.modifiers["Soft"].render_levels = 3

for side, sign in (("L", 1), ("R", -1)):
    joint = surf(sign * 88, -30, 0.012)
    fin = blob("Fin" + side, (0.042, 0.009, 0.02), (-0.034, sign * 0.01, -0.006), WHITE, location=joint, segments=24)
    fin.rotation_euler = (math.radians(-sign * 10), 0, math.radians(sign * -22))

    eye_at = surf(sign * 31, 15, 0.009)
    eye = blob("Eye" + side, (0.019, 0.025, 0.029), (0, 0, 0), BLACK, location=eye_at, segments=24)
    add_part(eye, blob("Part", (0.0055, 0.0055, 0.0065), (0.015, sign * 0.004, 0.012), SHINE, segments=12), SHINE)

    cheek = blob("Cheek" + side, (0.008, 0.022, 0.014), (0, 0, 0), PINK, location=surf(sign * 50, -12, 0.003), segments=24)
    cheek.rotation_euler = (0, 0, math.radians(sign * 50))

for obj in bpy.data.objects:
    obj.select_set(True)
tmp = pathlib.Path(args.out).with_suffix(".tmp.glb")
atexit.register(lambda: tmp.unlink(missing_ok=True))
bpy.ops.export_scene.gltf(filepath=str(tmp), export_format="GLB", export_apply=True, export_materials="EXPORT",
                          export_yup=True, use_selection=True)

if args.no_render:
    os.replace(tmp, args.out)
    print("wrote", args.out)
    sys.exit(0)

# ---- gallery stills ----
scene = bpy.context.scene
for obj in bpy.data.objects:
    if obj.type == "MESH" and not obj.modifiers:
        obj.modifiers.new("Soft", "SUBSURF").levels = 1

# glossy blue studio: floor and wall share a screen-space radial gradient (bright middle, navy edges)
mat = bpy.data.materials.new("Backdrop")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
coord = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeMapping")
sep.inputs["Location"].default_value = (-0.5, -0.45, 0)
grad = nt.nodes.new("ShaderNodeTexGradient")
grad.gradient_type = "SPHERICAL"
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.18, 0.45, 0.95, 1)
ramp.color_ramp.elements[1].position = 0.62
ramp.color_ramp.elements[1].color = (0.01, 0.03, 0.14, 1)
invert = nt.nodes.new("ShaderNodeMath")
invert.operation = "MULTIPLY"
invert.inputs[1].default_value = 1.35
links = nt.links
links.new(coord.outputs["Window"], sep.inputs["Vector"])
links.new(sep.outputs["Vector"], grad.inputs["Vector"])
links.new(grad.outputs["Fac"], invert.inputs[0])
links.new(invert.outputs[0], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.3
bsdf.inputs["Coat Weight"].default_value = 0.3

floor = bpy.data.objects.new("Floor", bpy.data.meshes.new("Floor"))
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6)
bm.to_mesh(floor.data)
bm.free()
floor.location = (0, 0, -C - 0.001)
floor.data.materials.append(mat)
bpy.context.collection.objects.link(floor)
wall = bpy.data.objects.new("Wall", floor.data)
bpy.context.collection.objects.link(wall)


def light(name, loc, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = energy, size, color
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    direction = Vector((0, 0, 0)) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(obj)


light("Key", (0.7, -0.9, 1.0), 120, 1.2, (1.0, 0.97, 0.93))
light("Fill", (0.8, 0.9, 0.5), 50, 1.5, (0.85, 0.92, 1.0))
light("Rim", (-1.0, 0.1, 0.8), 70, 0.8, (0.8, 0.9, 1.0))

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 70
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam

scene.world = bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.03, 0.12, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4

scene.render.engine = "CYCLES"
scene.cycles.samples = 128
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPTIX"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type == "OPTIX"
scene.cycles.device = "GPU"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = args.render_out
scene.view_settings.view_transform = "AgX"


def shoot(cam_loc, target, path):
    cam.location = cam_loc
    view = Vector(target) - Vector(cam_loc)
    cam.rotation_euler = view.to_track_quat("-Z", "Y").to_euler()
    flat = Vector((view.x, view.y, 0)).normalized()
    wall.location = Vector(target) + flat * 2.5
    wall.rotation_euler = Vector((0, 0, 1)).rotation_difference(-flat).to_euler()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


shoot((0.95, -0.7, 0.2), (0.05, 0, 0.0), args.render_out)
shoot((1.25, 0, 0.12), (0.05, 0, 0.0), args.front_out)

os.replace(tmp, args.out)
print("wrote", args.out)
