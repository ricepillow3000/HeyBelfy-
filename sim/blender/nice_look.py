"""The 12 look words that make a Belfy picture nice to look at.

dress(trip, belfy, sun) runs after film.py has built the true house. It never moves a wall, a piece of furniture, a person or Belfy.
It only paints and lights what the simulator has. The one thing it adds is plain ground under the house.

Each word leaves its own name on every node and object it makes, and each named node has one knob (KNOB). without(word) turns that knob to
zero, so any one word can be shown and tested by itself.
"""
import math
import random

import bpy
from mathutils import Vector

NOISE, NORMAL, ROUGH, AO, SHADOW, SSS, MIRROR, CAUSTIC, RIM, FOG, BLOOM, ACES = WORDS = (
    "procedural noise", "normal mapping", "roughness map", "ambient occlusion", "soft directional shadows", "subsurface scattering",
    "planar reflection", "water caustics", "fresnel rim light", "volumetric fog", "emissive bloom", "ACES filmic tone mapping")
KNOB = {"ShaderNodeMix": 0, "ShaderNodeMath": 1, "ShaderNodeBump": "Strength", "ShaderNodeNormalMap": "Strength", "ShaderNodeBsdfPrincipled": "Subsurface Weight",
        "ShaderNodeVolumeScatter": "Density", "CompositorNodeGlare": "Strength"}
CLEAR = 0.3
DECK, WATER, BED = -0.12, -0.2, -0.62


class Nodes:
    """Adds nodes to one node tree. A socket is named by its words, or by i and its number."""

    def __init__(self, tree):
        self.tree = tree

    def put(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def add(self, kind, word="", props=None, **sockets):
        node = self.tree.nodes.new(kind)
        node.label = word
        for name, value in (props or {}).items():
            setattr(node, name, value)
        for name, value in sockets.items():
            self.put(value, node.inputs[int(name[1:]) if name[0] == "i" and name[1:].isdigit() else name.replace("_", " ")])
        return node

    def math(self, how, a, b=0.0, word=""):
        return self.add("ShaderNodeMath", word, {"operation": how}, i0=a, i1=b).outputs[0]

    def mix(self, factor, a, b, how="MIX", word=""):
        return self.add("ShaderNodeMix", word, {"data_type": "RGBA", "blend_type": how}, i0=factor, i6=a, i7=b).outputs[2]

    def blend(self, factor, a, b, word=""):
        return self.add("ShaderNodeMix", word, {"data_type": "FLOAT"}, i0=factor, i2=a, i3=b).outputs[0]

    def noise(self, where, scale, detail=6.0):
        return self.add("ShaderNodeTexNoise", Vector=where, Scale=scale, Detail=detail, Roughness=0.6).outputs[0]

    def steps(self, value, low, high):
        return self.add("ShaderNodeMapRange", props={"interpolation_type": "SMOOTHSTEP"}, i0=value, i1=low, i2=high).outputs[0]

    def gray(self, value):
        return self.add("ShaderNodeCombineColor", i0=value, i1=value, i2=value).outputs[0]

    def crease(self, far, power, dark):
        open_air = self.add("ShaderNodeAmbientOcclusion", props={"samples": 8}, Distance=far).outputs["AO"]
        return self.mix(self.math("POWER", open_air, power), (*dark, 1), (1, 1, 1, 1))


def shader(mat):
    return mat.node_tree.nodes["Principled BSDF"]


def paint(name, color, rough=0.6, **sockets):
    mat = bpy.data.materials.new(name)
    for key, value in {"Base Color": (*color, 1), "Roughness": rough, **sockets}.items():
        shader(mat).inputs[key.replace("_", " ")].default_value = value
    return mat


def weather(mat, grain=0.35, scale=9.0, crease=0.9, rough=0.3):
    """Grain, uneven shine and dark creases on a surface that already has its color."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    before = {name: s.links[0].from_socket if s.is_linked else s.default_value for name in ("Base Color", "Roughness", "Normal") for s in [bsdf.inputs[name]]}
    where = n.add("ShaderNodeNewGeometry").outputs["Position"]
    speck = n.steps(n.noise(where, scale, 8.0), 0.3, 0.7)
    color = n.mix(grain, before["Base Color"], n.gray(speck), "OVERLAY", NOISE)
    n.put(n.mix(crease, color, n.crease(0.45, 1.6, (0.10, 0.06, 0.05)), "MULTIPLY", AO), bsdf.inputs["Base Color"])
    n.put(n.blend(rough, before["Roughness"], n.steps(n.noise(where, scale * 0.35, 3.0), 0.35, 0.65), ROUGH), bsdf.inputs["Roughness"])
    bump = n.add("ShaderNodeBump", NOISE, Strength=0.15, Distance=0.004, Height=speck)
    if isinstance(before["Normal"], bpy.types.NodeSocket):
        n.put(before["Normal"], bump.inputs["Normal"])
    n.put(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def planks(name, light, dark, wide=0.14, long=2.2, wet=0.0, turn=0.0):
    """Wood boards with cut grooves. wet is how much of them the rain left shiny."""
    mat = paint(name, light)
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    spot = n.add("ShaderNodeNewGeometry").outputs["Position"]
    where = n.add("ShaderNodeMapping", Vector=spot, Rotation=(0, 0, turn)).outputs[0]
    board = n.add("ShaderNodeTexBrick", props={"offset": 0.37}, Vector=where, Color1=(0, 0, 0, 1), Color2=(1, 1, 1, 1), Mortar=(0.5, 0.5, 0.5, 1), Scale=1.0,
                  Mortar_Size=0.006, Mortar_Smooth=0.35, Brick_Width=long, Row_Height=wide)
    fiber = n.steps(n.noise(n.add("ShaderNodeMapping", Vector=where, Scale=(1.6, 26, 1)).outputs[0], 3.0, 10.0), 0.3, 0.72)
    puddle = n.math("MULTIPLY", n.steps(n.noise(spot, 0.75, 4.0), 0.50, 0.545), wet, ROUGH)
    groove = n.math("MULTIPLY", board.outputs["Factor"], 1.0, NORMAL)
    wood = n.mix(n.math("MULTIPLY", board.outputs["Color"], 0.75), (*light, 1), (*dark, 1))
    wood = n.mix(0.75, wood, n.gray(fiber), "OVERLAY", NOISE)
    wood = n.mix(n.math("MULTIPLY", puddle, 0.55), wood, (0.012, 0.014, 0.02, 1))
    wood = n.mix(0.9, wood, n.crease(0.6, 1.5, (0.06, 0.05, 0.06)), "MULTIPLY", AO)
    n.put(n.mix(n.math("MULTIPLY", groove, 0.85), wood, (0.01, 0.008, 0.008, 1)), bsdf.inputs["Base Color"])
    n.put(n.blend(puddle, n.blend(fiber, 0.42, 0.62), 0.03), bsdf.inputs["Roughness"])
    n.put(puddle, bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value, bsdf.inputs["Coat IOR"].default_value = 0.015, 1.9
    high = n.math("SUBTRACT", n.math("MULTIPLY", fiber, 0.12, NOISE), groove)
    n.put(n.add("ShaderNodeBump", Strength=n.blend(puddle, 1.0, 0.06), Distance=0.014, Height=high).outputs[0], bsdf.inputs["Normal"])
    return mat


class Garden:
    """Everything that is only decoration, kept in its own collection."""

    def __init__(self, trip):
        self.home = bpy.data.collections.new("Garden")
        bpy.context.scene.collection.children.link(self.home)
        self.random = random.Random(trip["seed"])

    def keep(self, name, data, mat=None, at=(0, 0, 0)):
        obj = bpy.data.objects.new(name, data)
        obj.location = at
        if mat:
            data.materials.append(mat)
        self.home.objects.link(obj)
        return obj

    def take(self, obj, mat, name):
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        self.home.objects.link(obj)
        obj.data.materials.append(mat)
        obj.name = name
        return obj

    def box(self, name, x0, y0, z0, x1, y1, z1, mat, soft=0.006):
        mesh = bpy.data.meshes.new(name)
        half = Vector((x1 - x0, y1 - y0, z1 - z0)) / 2
        mesh.from_pydata([(x * half.x, y * half.y, z * half.z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [],
                         [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        obj = self.keep(name, mesh, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        if soft:
            self.soften(obj, soft)
        return obj

    def soften(self, obj, width):
        edge = obj.modifiers.new("Soft", "BEVEL")
        edge.width, edge.segments, edge.limit_method = width, 3, "ANGLE"

    def tube(self, name, at, radius, high, mat, top=None, sides=40):
        bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=radius, radius2=radius if top is None else top, depth=high, location=(at[0], at[1], at[2] + high / 2))
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
        self.soften(bpy.context.object, min(0.008, high / 5))
        return self.take(bpy.context.object, mat, name)

    def light(self, name, kind, at, power, color, size=0.05, aim=None):
        obj = self.keep(name, bpy.data.lights.new(name, kind), at=at)
        obj.data.energy, obj.data.color = power, color
        setattr(obj.data, "size" if kind == "AREA" else "shadow_soft_size", size)
        if aim is not None:
            obj.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        return obj


def smooth(mesh):
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def water():
    """A flat mirror on top of see-through water. The mesh itself has small waves: they bend the light below but not the mirror."""
    mat = bpy.data.materials.new("Water")
    n = Nodes(mat.node_tree)
    mat.node_tree.nodes.remove(shader(mat))
    flat = n.add("ShaderNodeCombineXYZ", Z=1.0).outputs[0]
    deep = n.add("ShaderNodeBsdfRefraction", Color=(0.72, 0.90, 0.90, 1), Roughness=0.0, IOR=1.33, Normal=flat).outputs[0]
    top = n.add("ShaderNodeBsdfAnisotropic", Color=(1, 1, 1, 1), Roughness=0.0, Normal=flat).outputs[0]
    share = n.math("MULTIPLY", n.add("ShaderNodeFresnel", IOR=1.45, Normal=flat).outputs[0], 1.8, MIRROR)
    n.put(n.add("ShaderNodeMixShader", i0=n.math("MINIMUM", share, 1.0), i1=deep, i2=top).outputs[0], mat.node_tree.nodes["Material Output"].inputs["Surface"])
    return mat


def fog(g, x0, y0, z0, x1, y1, z1, thick, tint):
    mat = bpy.data.materials.new("Fog")
    n = Nodes(mat.node_tree)
    mat.node_tree.nodes.remove(shader(mat))
    n.put(n.add("ShaderNodeVolumeScatter", FOG, Color=(*tint, 1), Density=thick, Anisotropy=0.35).outputs[0], mat.node_tree.nodes["Material Output"].inputs["Volume"])
    cloud = g.box("Fog", x0, y0, z0, x1, y1, z1, mat, 0)
    cloud.visible_shadow, cloud.display_type = False, "WIRE"


def rim_her(g, belfy):
    """Her edges catch the light. The two lamps behind her shine on nothing but her."""
    family = [o for o in belfy.children_recursive if o.type == "MESH"]
    for mat in {m for o in family for m in o.data.materials if m and m.name.startswith("BelfyWhite")}:
        n = Nodes(mat.node_tree)
        edge = n.math("POWER", n.add("ShaderNodeLayerWeight", Blend=0.42).outputs["Fresnel"], 1.4)
        shader(mat).inputs["Emission Color"].default_value = 0.52, 0.80, 1.0, 1
        n.put(n.math("MULTIPLY", edge, 0.9, RIM), shader(mat).inputs["Emission Strength"])
    hers = bpy.data.collections.new("Belfy only")
    for obj in family:
        hers.objects.link(obj)
    for name, off, power, color in (("RimLeft", (-1.1, 1.3, 0.9), 60, (0.45, 0.72, 1.0)), ("RimRight", (1.3, 1.0, 0.7), 45, (1.0, 0.55, 0.72))):
        lamp = g.light(name, "AREA", off, power, color, 0.6, (0, 0, 0))
        lamp["word"], lamp.light_linking.receiver_collection = RIM, hers
        follow = lamp.constraints.new("COPY_LOCATION")
        follow.target, follow.use_offset = belfy, True


def sky(scene, sun):
    """Blue hour outside, and one low soft light so every leg and stool has a shadow to stand on."""
    n = Nodes(scene.world.node_tree)
    up = n.steps(n.add("ShaderNodeSeparateXYZ", i0=n.add("ShaderNodeTexCoord").outputs["Generated"]).outputs[2], -0.05, 0.55)
    dusk = n.add("ShaderNodeBackground", Color=n.mix(up, (0.46, 0.34, 0.52, 1), (0.05, 0.10, 0.28, 1)), Strength=0.8)
    n.put(dusk.outputs[0], scene.world.node_tree.nodes["World Output"].inputs["Surface"])
    sun["word"], sun.data.energy, sun.data.angle, sun.data.color = SHADOW, 2.3, math.radians(3.2), (0.52, 0.68, 1.0)
    sun.rotation_euler = Vector((0.55, 0.42, -0.95)).to_track_quat("-Z", "Y").to_euler()


def tone(scene, bloom=0.5, exposure=0.5):
    """The glow around bright things, then film-like color at the very end."""
    group = bpy.data.node_groups.new("BelfyLook", "CompositorNodeTree")
    group.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n = Nodes(group)
    glare = n.add("CompositorNodeGlare", BLOOM, Type="Bloom", Quality="High", Threshold=3.0, Smoothness=0.2, Strength=bloom, Size=0.62, Image=n.add("CompositorNodeRLayers").outputs["Image"])
    n.put(glare.outputs["Image"], n.add("NodeGroupOutput").inputs[0])
    scene.compositing_node_group = group
    scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "ACES 2.0", "None", exposure


def dress(trip, belfy, sun):
    scene, g, (wide, deep) = bpy.context.scene, Garden(trip), trip["room"]
    for mat in {m for o in scene.objects if o.type == "MESH" and o.name.startswith(("Wall", "Piece", "Decor")) for m in o.data.materials if m}:
        weather(mat, 0.2, 14.0)
        if mat.name.startswith("Shade"):
            bsdf = shader(mat)
            bsdf.label, bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Radius"].default_value = SSS, 1.0, (1.0, 0.42, 0.16)
            bsdf.inputs["Subsurface Scale"].default_value = 0.05
    boards = planks("HomePlanks", (0.50, 0.27, 0.13), (0.30, 0.145, 0.065), 0.15, 1.9)
    for floor in (o for o in scene.objects if o.name.startswith("Floor")):
        floor.data.materials[0] = boards
    for i, (a, b, c, d) in enumerate(trip["rooms"]):
        glow = g.light(f"RoomGlow{i}", "AREA", ((a + c) / 2, (b + d) / 2, 2.45), 8 * (c - a) * (d - b), (1.0, 0.68, 0.40), min(c - a, d - b) * 0.6, ((a + c) / 2, (b + d) / 2, 0))
        glow.visible_camera = glow.visible_glossy = False
    g.box("Ground", -60, -60, -0.14, wide + 60, deep + 60, -0.1, paint("Ground", (0.20, 0.22, 0.30), 0.55), 0)
    fog(g, -60, -60, -0.12, wide + 60, deep + 60, 2.6, 0.012, (0.80, 0.84, 1.0))
    sky(scene, sun)
    rim_her(g, belfy)
    tone(scene)


def without(word):
    """Takes one word back out of the finished picture and leaves the other eleven."""
    scene = bpy.context.scene
    for tree in (*(m.node_tree for m in bpy.data.materials if m.node_tree), scene.compositing_node_group):
        for node in (n for n in tree.nodes if n.label == word):
            knob = node.inputs[KNOB[node.bl_idname]]
            for link in list(knob.links):
                tree.links.remove(link)
            knob.default_value = 0.0
    for obj in (o for o in scene.objects if o.get("word") == word):
        if word == RIM:
            obj.data.energy = 0
        elif word == SHADOW:
            obj.data.use_shadow = False
        elif obj.type == "LIGHT":
            obj.data.cycles.is_caustics_light = False
        else:
            obj.cycles.is_caustics_caster = False
    if word == ACES:
        scene.view_settings.view_transform = "Standard"
