"""Draws Belfy's sensor beams inside the light Blender home, one picture for every moment of a saved flight. make_beam_film.py runs this, once for each shape.

Run: blender -b --factory-startup --python-exit-code 1 -P sim/blender/beam_scene.py -- --flight FLIGHT.json --out DIR --moments 97.5-142.5 [--size 1920x1080] [--speed 3] [--samples 16] [--percent 100] [--only 0,30] [--share 1/2]
It writes DIR/0000.png and DIR/0000.json. The json is what the scene really held in that picture, read back out of Blender after it was placed, for check_beams.py.

A beam is a slim line of light. The simulator measures one thin line for each sensor, so that is all that lights up, and never the wider view the real sensor has.
It starts on her skin where the simulator puts that sensor, points the way that sensor points, and is exactly as long as what she heard at that step.
When a reading came back, a small light sits where the beam ends. When none did, the beam is pale and fades out at the sensor's full reach, with no light at the end. A sensor that isn't on the real Belfy yet is dashed.
"""
import argparse
import json
import math
import pathlib
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import beam_camera
import beam_story as story
import film
import nice_look
from plan_house import as_home

AROUND, CORE, GLOW = 24, 0.011, 0.06
PALE, STRONG, FAINT, COMING = (0.62, 0.72, 0.86), 1.0, 0.3, 0.6
DASH, PULLED_BACK, DOT, DOT_GLOW, LAMP_W = 0.16, 0.07, 0.05, 5.0, 2.0
EVENING = {"Sun": 0.15, "RoomGlow": 0.38, "fish_tank": 0.3, "Sky": 0.5}


def tube(name):
    """A closed tube one meter long that starts at the middle, wide enough to hold the glow around the line."""
    points = [(x, GLOW * math.cos(a), GLOW * math.sin(a)) for x in (0, 1) for a in np.linspace(0, math.tau, AROUND, endpoint=False)]
    sides = [(k, (k + 1) % AROUND, AROUND + (k + 1) % AROUND, AROUND + k) for k in range(AROUND)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], [*sides, tuple(reversed(range(AROUND))), tuple(range(AROUND, 2 * AROUND))])
    return mesh


def light(name, dashed):
    """A thin bright line with a soft glow around it. How far each point of the picture is from the middle of the line sets how bright it is, so the line looks the same from every side."""
    mat = bpy.data.materials.new(name)
    n = nice_look.Nodes(mat.node_tree)
    knobs = {knob: n.add("ShaderNodeValue", knob) for knob in ("strength", "hit")}
    color, here = n.add("ShaderNodeRGB", "color"), n.add("ShaderNodeNewGeometry").outputs
    axis = n.add("ShaderNodeVectorTransform", props={"vector_type": "VECTOR", "convert_from": "OBJECT", "convert_to": "WORLD"}, i0=(1, 0, 0)).outputs[0]
    off = n.add("ShaderNodeVectorMath", props={"operation": "SUBTRACT"}, i0=here["Position"], i1=n.add("ShaderNodeObjectInfo").outputs["Location"]).outputs[0]
    across = n.add("ShaderNodeVectorMath", props={"operation": "NORMALIZE"}, i0=n.add("ShaderNodeVectorMath", props={"operation": "CROSS_PRODUCT"}, i0=axis, i1=here["Incoming"]).outputs[0]).outputs[0]
    away = n.math("ABSOLUTE", n.add("ShaderNodeVectorMath", props={"operation": "DOT_PRODUCT"}, i0=off, i1=across).outputs["Value"])
    along = n.add("ShaderNodeSeparateXYZ", i0=n.add("ShaderNodeTexCoord").outputs["Object"]).outputs[0]
    core = n.math("SUBTRACT", 1.0, n.steps(away, 0.5 * CORE, 1.5 * CORE))
    glow = n.math("POWER", n.math("SUBTRACT", 1.0, n.math("MINIMUM", n.math("DIVIDE", away, GLOW), 1.0)), 2.4)
    share = n.math("MAXIMUM", core, n.math("MULTIPLY", glow, 0.75))
    share = n.math("MULTIPLY", share, n.blend(knobs["hit"].outputs[0], n.math("SUBTRACT", 1.0, n.math("MINIMUM", along, 1.0)), 1.0))
    if dashed:
        meters = n.math("MULTIPLY", along, n.add("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=axis).outputs["Value"])
        share = n.math("MULTIPLY", share, n.steps(n.math("SINE", n.math("MULTIPLY", meters, math.tau / DASH)), -0.15, 0.15))
    front = n.math("SUBTRACT", 1.0, here["Backfacing"])
    share = n.math("MULTIPLY", n.math("MULTIPLY", share, front), knobs["strength"].outputs[0])
    shine = n.add("ShaderNodeEmission", Color=color.outputs[0], Strength=n.math("ADD", 1.6, n.math("MULTIPLY", core, 2.4)))
    n.put(n.add("ShaderNodeMixShader", i0=share, i1=n.add("ShaderNodeBsdfTransparent").outputs[0], i2=shine.outputs[0]).outputs[0], mat.node_tree.nodes["Material Output"].inputs["Surface"])
    return mat, {**knobs, "color": color}


def bright(name):
    mat = bpy.data.materials.new(name)
    n = nice_look.Nodes(mat.node_tree)
    shine = n.add("ShaderNodeEmission", Strength=DOT_GLOW)
    middle = n.math("POWER", n.math("SUBTRACT", 1.0, n.add("ShaderNodeLayerWeight", Blend=0.5).outputs["Facing"]), 3.0)
    n.put(n.add("ShaderNodeMixShader", i0=middle, i1=n.add("ShaderNodeBsdfTransparent").outputs[0], i2=shine.outputs[0]).outputs[0], mat.node_tree.nodes["Material Output"].inputs["Surface"])
    return mat, shine


def evening():
    """The same home after the sun has gone low, so her light is the brightest thing in the room."""
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            obj.data.energy *= next((share for name, share in EVENING.items() if name in obj.name), 1)
    for node in bpy.context.scene.world.node_tree.nodes:
        if node.bl_idname == "ShaderNodeBackground":
            node.inputs["Strength"].default_value *= EVENING["Sky"]


class Things:
    """Everything drawn in the home except her and her light, to measure how far a point is from the nearest real surface."""

    def __init__(self, hers):
        ready, self.shapes = bpy.context.evaluated_depsgraph_get(), []
        for obj in bpy.data.objects:
            if obj.type == "MESH" and obj not in hers and not obj.hide_render:
                shape = obj.evaluated_get(ready)
                mesh = shape.to_mesh()
                self.shapes.append((obj.name, BVHTree.FromPolygons([shape.matrix_world @ v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons])))
                shape.to_mesh_clear()

    def nearest(self, point):
        return min((far, name) for name, shape in self.shapes for *_, far in [shape.find_nearest(point)] if far is not None)


class Beam:
    def __init__(self, sensor):
        self.sensor = sensor
        mat, self.knobs = light(f"Beam {sensor.name}", not sensor.works)
        self.line = film.add(f"Beam {sensor.name}", tube(sensor.name))
        self.line.data.materials.append(mat)
        dot, self.shine = bright(f"Dot {sensor.name}")
        ball = bpy.data.meshes.new(f"Dot {sensor.name}")
        self.end = film.add(f"End {sensor.name}", ball)
        import bmesh
        shape = bmesh.new()
        bmesh.ops.create_icosphere(shape, subdivisions=3, radius=DOT)
        shape.to_mesh(ball)
        ball.materials.append(dot)
        self.lamp = film.add(f"Lamp {sensor.name}", bpy.data.lights.new(f"Lamp {sensor.name}", "POINT"))
        self.lamp.data.shadow_soft_size = 0.03
        for obj in (self.line, self.end):
            obj.visible_diffuse = obj.visible_glossy = obj.visible_transmission = obj.visible_volume_scatter = obj.visible_shadow = False

    def show(self, flight, at):
        x, y, turn = beam_camera.spot_of(flight, at)
        read, aim = story.hit(self.sensor, story.step_of(at)), turn + math.radians(self.sensor.left_deg)
        way, hit = Vector((math.cos(aim), math.sin(aim), 0)), read is not None
        self.line.location = Vector((x, y, beam_camera.HIGH)) + flight.radius * way
        self.line.rotation_euler, self.line.scale = (0, 0, aim), (max(read, 0.001) if hit else self.sensor.reach_m, 1, 1)
        color = story.glow(read) if hit else PALE
        self.knobs["color"].outputs[0].default_value = self.shine.inputs["Color"].default_value = (*color, 1)
        self.knobs["hit"].outputs[0].default_value = float(hit)
        self.knobs["strength"].outputs[0].default_value = (STRONG if hit else FAINT) * (1 if self.sensor.works else COMING)
        self.end.hide_render = self.lamp.hide_render = not (hit and self.sensor.works)
        if hit:
            self.end.location = self.line.location + read * way
            self.lamp.location = self.end.location - min(PULLED_BACK, read / 2) * way
            self.lamp.data.color, self.lamp.data.energy = color, LAMP_W

    def seen(self, things):
        """What the scene holds, measured on the finished line, and what its end touches."""
        shape = self.line.evaluated_get(bpy.context.evaluated_depsgraph_get())
        points = [shape.matrix_world @ v.co for v in shape.data.vertices]
        tip, end = (sum(ring, Vector()) / AROUND for ring in (points[:AROUND], points[AROUND:]))
        hit = bool(self.knobs["hit"].outputs[0].default_value)
        gap, on = things.nearest(end) if hit else (None, None)
        return {"name": self.sensor.name, "from": list(tip), "to": list(end), "thick_m": 2 * (points[0] - tip).length, "hit": hit, "gap_m": gap, "on": on, "dashed": not self.sensor.works,
                "color": list(self.knobs["color"].outputs[0].default_value)[:3], "strength": self.knobs["strength"].outputs[0].default_value,
                "end_light": None if self.end.hide_render else list(self.end.matrix_world.translation)}


def aim_camera(cam, view, aspect):
    cam.location, cam.rotation_euler, cam.data.lens = view.eye, Vector(view.aim).to_track_quat("-Z", "Y").to_euler(), view.lens
    cam.data.shift_y = beam_camera.shift(aspect)


def on_screen(cam, objs):
    """The box around these objects in the picture, as [left, top, right, bottom] from 0 to 1."""
    points = [world_to_camera_view(bpy.context.scene, cam, o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    x, y = [p.x for p in points], [1 - p.y for p in points]
    return [min(x), min(y), max(x), max(y)]


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flight", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--moments", required=True)
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--speed", type=float, default=3)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--only")
    ap.add_argument("--share", default="1/1")
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1:])


def build(flight, home):
    film.HIGH = beam_camera.HIGH
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    film.build_house(home)
    for i, person in enumerate(home.get("people", [])):
        film.add_person(i, person, None, None)
    belfy, _ = film.add_belfy({**home, "path": flight.path}, "seal", None, np.arange(len(flight.path)))
    film.add_light(home)
    return belfy


def look(samples):
    film.set_render(samples)
    bpy.context.scene.cycles.sample_clamp_indirect, bpy.context.scene.cycles.transparent_max_bounces = 2, 64


def main():
    a = args()
    flight = story.load(a.flight)
    home, out = as_home(flight.home, "inside"), pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    moments = story.pictures(story.moments(a.moments), a.speed)
    every = [at for moment in moments for at in moment]
    wide, tall = map(int, a.size.split("x"))
    belfy = build(flight, home)
    look(a.samples)
    nice_look.dress(home, belfy, bpy.data.objects["Sun"])
    evening()
    hers = [o for o in belfy.children_recursive if o.type == "MESH"]
    bpy.context.view_layer.update()
    things = Things(hers)
    beams, scene, cam = [Beam(sensor) for sensor in flight.sensors if sensor.on], bpy.context.scene, film.camera(24)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = wide, tall, a.percent
    scene.render.use_motion_blur, cam.data.sensor_fit = False, "HORIZONTAL"
    film.drop_unused_pictures()
    views = beam_camera.plan(home, flight, moments, wide / tall)
    part, parts = map(int, a.share.split("/"))
    asked = [int(k) for k in a.only.split(",")] if a.only else range(len(every))
    asked = np.array_split(np.array(asked), parts)[part - 1]
    for picture in map(int, asked):
        file, at = out / f"{picture:04d}.png", every[picture]
        if file.with_suffix(".json").exists():
            continue
        scene.frame_set(int(at), subframe=at % 1)
        for beam in beams:
            beam.show(flight, at)
        aim_camera(cam, views[picture], wide / tall)
        bpy.context.view_layer.update()
        middle = belfy.matrix_world
        said = {"picture": picture, "at": at, "her": [*middle.translation, middle.to_euler().z], "her_size_m": max(o.dimensions.x for o in hers if o.name == "Body"),
                "room_m": things.nearest(middle.translation)[0], "beams": [beam.seen(things) for beam in beams], "her_box": on_screen(cam, hers), "shot": views[picture].shot}
        scene.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)
        file.with_suffix(".json").write_text(json.dumps(said), encoding="utf-8")


if __name__ == "__main__":
    main()
