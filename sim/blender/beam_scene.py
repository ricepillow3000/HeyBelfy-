"""Draws Belfy's sensor beams inside the light Blender home, one picture for every moment of a saved flight. make_beam_film.py runs this, once for each shape.

Run: blender -b --factory-startup --python-exit-code 1 -P sim/blender/beam_scene.py -- --flight FLIGHT.json --out DIR --moments 97.5-142.5 --size 1920x1080 --speed 3 --samples 16
It writes DIR/0000.png and so on. Before each picture it measures the scene, and it stops with an error when she or the end of a beam isn't where it should be.

A beam is a slim line of light. The simulator measures one thin line for each sensor, so that is all that lights up, and never the wider view the real sensor has.
It starts on her skin where the simulator puts that sensor, points the way that sensor points, and is exactly as long as what she heard at that step.
When a reading came back, a small light sits where the beam ends. When none did, the beam is pale and fades out at the sensor's full reach, with no light at the end. A sensor that isn't on the real Belfy yet is dashed.
"""
import argparse
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import beam_camera
import beam_story as story
import film
import nice_look
from plan_house import as_home

AROUND, CORE = 24, 0.011
PULLED_BACK, DOT, DOT_GLOW, LAMP_W = 0.07, 0.05, 5.0, 2.0
EVENING = {"Sun": 0.15, "RoomGlow": 0.38, "fish_tank": 0.3, "Sky": 0.5}


def tube(name):
    """A closed tube one meter long that starts at the middle, wide enough to hold the glow around the line."""
    points = [(x, story.GLOW * math.cos(a), story.GLOW * math.sin(a)) for x in (0, 1) for a in np.linspace(0, math.tau, AROUND, endpoint=False)]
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
    glow = n.math("POWER", n.math("SUBTRACT", 1.0, n.math("MINIMUM", n.math("DIVIDE", away, story.GLOW), 1.0)), 2.4)
    share = n.math("MAXIMUM", core, n.math("MULTIPLY", glow, 0.75))
    share = n.math("MULTIPLY", share, n.blend(knobs["hit"].outputs[0], n.math("SUBTRACT", 1.0, n.math("MINIMUM", along, 1.0)), 1.0))
    if dashed:
        meters = n.math("MULTIPLY", along, n.add("ShaderNodeVectorMath", props={"operation": "LENGTH"}, i0=axis).outputs["Value"])
        share = n.math("MULTIPLY", share, n.steps(n.math("SINE", n.math("MULTIPLY", meters, math.tau / story.DASH)), -0.15, 0.15))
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
                self.shapes.append(BVHTree.FromPolygons([shape.matrix_world @ v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons]))
                shape.to_mesh_clear()

    def nearest(self, point):
        return min(far for shape in self.shapes for *_, far in [shape.find_nearest(point)] if far is not None)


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
        x, y, turn = story.spot_of(flight, at)
        read, way = story.hit(self.sensor, story.step_of(at)), Vector(story.way_of(self.sensor, turn))
        hit = read is not None
        self.line.location = Vector((x, y, story.HIGH)) + flight.radius * way
        self.line.rotation_euler, self.line.scale = (0, 0, turn + math.radians(self.sensor.left_deg)), (max(read, 0.001) if hit else self.sensor.reach_m, 1, 1)
        color = story.glow(read)
        self.knobs["color"].outputs[0].default_value = self.shine.inputs["Color"].default_value = (*color, 1)
        self.knobs["hit"].outputs[0].default_value = float(hit)
        self.knobs["strength"].outputs[0].default_value = (1 if hit else story.FAINT) * (1 if self.sensor.works else story.COMING)
        self.end.hide_render = self.lamp.hide_render = not (hit and self.sensor.works)
        if hit:
            self.end.location = self.line.location + read * way
            self.lamp.location = self.end.location - min(PULLED_BACK, read / 2) * way
            self.lamp.data.color, self.lamp.data.energy = color, LAMP_W

    def gap(self, things):
        """How far the end of the finished line is from anything drawn. 0 when nothing came back."""
        shape = self.line.evaluated_get(bpy.context.evaluated_depsgraph_get())
        end = sum((shape.matrix_world @ v.co for v in shape.data.vertices[AROUND:]), Vector()) / AROUND
        return things.nearest(end) if self.knobs["hit"].outputs[0].default_value else 0


def aim_camera(cam, view, aspect):
    cam.location, cam.rotation_euler, cam.data.lens = view.eye, Vector(view.aim).to_track_quat("-Z", "Y").to_euler(), view.lens
    cam.data.shift_y = beam_camera.shift(aspect)


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flight", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--moments", required=True)
    ap.add_argument("--size", required=True)
    ap.add_argument("--speed", type=float, required=True)
    ap.add_argument("--samples", type=int, required=True)
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1:])


def build(flight, home):
    film.HIGH = story.HIGH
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
    moments = story.pictures(story.moments(a.moments, flight), a.speed)
    wide, tall = map(int, a.size.split("x"))
    belfy = build(flight, home)
    look(a.samples)
    nice_look.dress(home, belfy, bpy.data.objects["Sun"])
    evening()
    hers = [o for o in belfy.children_recursive if o.type == "MESH"]
    bpy.context.view_layer.update()
    things = Things(hers)
    beams, scene, cam = [Beam(sensor) for sensor in flight.sensors if sensor.on], bpy.context.scene, film.camera(24)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = wide, tall, 100
    scene.render.use_motion_blur, cam.data.sensor_fit = False, "HORIZONTAL"
    film.drop_unused_pictures()
    every = [at for moment in moments for at in moment]
    for picture, (at, view) in enumerate(zip(every, beam_camera.plan(home, flight, moments, wide / tall), strict=True)):
        scene.frame_set(int(at), subframe=at % 1)
        for beam in beams:
            beam.show(flight, at)
        aim_camera(cam, view, wide / tall)
        bpy.context.view_layer.update()
        middle = belfy.matrix_world
        if wrong := story.misdrawn(flight, at, middle.translation, middle.to_euler().z, max(o.dimensions.x for o in hers if o.name == "Body"), things.nearest(middle.translation), [beam.gap(things) for beam in beams]):
            raise SystemExit(f"flight second {at * story.DT:.1f}: {', '.join(wrong)}")
        scene.render.filepath = str(out / f"{picture:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
