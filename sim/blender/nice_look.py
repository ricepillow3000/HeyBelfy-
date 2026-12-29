"""The 12 look words that make a Belfy picture nice to look at.

dress(trip, belfy, sun) runs after film.py has built the true house. It never moves a wall, a piece of furniture, a person or Belfy.
It only paints and lights what the simulator has. The one thing it adds is plain ground under the house.

Each word leaves its own name on every node and object it makes, and each named node has one knob (KNOB). without(word) turns that knob to
zero, so any one word can be shown and tested by itself.
"""
import math
import re

import bpy
from mathutils import Vector

NOISE, NORMAL, ROUGH, AO, SHADOW, SSS, MIRROR, CAUSTIC, RIM, FOG, BLOOM, ACES = WORDS = (
    "procedural noise", "normal mapping", "roughness map", "ambient occlusion", "soft directional shadows", "subsurface scattering",
    "planar reflection", "water caustics", "fresnel rim light", "volumetric fog", "emissive bloom", "ACES filmic tone mapping")
KNOB = {"ShaderNodeMix": 0, "ShaderNodeMath": 1, "ShaderNodeBump": "Strength", "ShaderNodeBsdfPrincipled": "Subsurface Weight",
        "CompositorNodeGlare": "Strength"}


NARROW = 0.35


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
        open_air = self.add("ShaderNodeAmbientOcclusion", props={"samples": 1}, Distance=far).outputs["AO"]
        return self.mix(self.math("POWER", open_air, power), (*dark, 1), (1, 1, 1, 1))


def shader(mat):
    return mat.node_tree.nodes["Principled BSDF"]


def paint(name, color, rough=0.6, **sockets):
    mat = bpy.data.materials.new(name)
    for key, value in {"Base Color": (*color, 1), "Roughness": rough, **sockets}.items():
        shader(mat).inputs[key.replace("_", " ")].default_value = value
    return mat


def patch_of(n):
    """Where a point is on its own surface, in metres: across and up on a wall, x and y on a floor."""
    here = n.add("ShaderNodeNewGeometry")
    x, y, z = n.add("ShaderNodeSeparateXYZ", i0=here.outputs["Position"]).outputs
    flat = n.math("GREATER_THAN", n.math("ABSOLUTE", n.add("ShaderNodeSeparateXYZ", i0=here.outputs["True Normal"]).outputs[2]), 0.5)
    return here.outputs["Position"], n.add("ShaderNodeCombineXYZ", X=n.blend(flat, n.math("ADD", x, y), x), Y=n.blend(flat, z, y)).outputs[0], flat


def bumped(n, bsdf, height, deep, strong=1.0, word=""):
    bump = n.add("ShaderNodeBump", word, Strength=strong, Distance=deep, Height=height)
    old = bsdf.inputs["Normal"]
    if old.is_linked:
        n.put(old.links[0].from_socket, bump.inputs["Normal"])
    n.put(bump.outputs[0], old)


def base(bsdf, name):
    socket = bsdf.inputs[name]
    return socket.links[0].from_socket if socket.is_linked else socket.default_value[:] if name == "Base Color" else socket.default_value


def weather(mat, grain=0.35, scale=9.0, crease=0.6, rough=0.3):
    """Grain, uneven shine and dark creases on a surface that already has its color."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    where = n.add("ShaderNodeNewGeometry").outputs["Position"]
    speck = n.steps(n.noise(where, scale, 8.0), 0.3, 0.7)
    color = n.mix(grain, base(bsdf, "Base Color"), n.gray(speck), "OVERLAY", NOISE)
    n.put(n.mix(crease, color, n.crease(0.35, 1.5, (0.12, 0.07, 0.05)), "MULTIPLY", AO), bsdf.inputs["Base Color"])
    n.put(n.blend(rough, base(bsdf, "Roughness"), n.steps(n.noise(where, scale * 0.35, 3.0), 0.35, 0.65), ROUGH), bsdf.inputs["Roughness"])
    bumped(n, bsdf, speck, 0.004, 0.15, NOISE)


def plaster(mat):
    """Smooth warm white paint. The cut top is plain cream, like the edge of a paper model."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    where, _, flat = patch_of(n)
    trowel = n.noise(where, 2.2, 7.0)
    paint = n.mix(0.08, base(bsdf, "Base Color"), n.gray(n.steps(trowel, 0.25, 0.75)), "SOFT_LIGHT", NOISE)
    paint = n.mix(0.2, paint, n.crease(0.5, 1.4, (0.16, 0.09, 0.06)), "MULTIPLY", AO)
    n.put(n.mix(flat, paint, (0.60, 0.56, 0.50, 1)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bumped(n, bsdf, n.noise(where, 90.0, 3.0), 0.001, 0.4, NOISE)


def grain(mat):
    """Furniture wood: long fibers along the longer way, darker rings, a satin finish."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    _, flat, _ = patch_of(n)
    fiber = n.steps(n.noise(n.add("ShaderNodeMapping", Vector=flat, Scale=(1.5, 22, 1)).outputs[0], 3.0, 10.0), 0.3, 0.7)
    rings = n.steps(n.noise(n.add("ShaderNodeMapping", Vector=flat, Scale=(0.7, 5, 1)).outputs[0], 3.0, 2.0), 0.35, 0.65)
    deeper = n.mix(0.55, base(bsdf, "Base Color"), (0.40, 0.21, 0.10, 1), "MULTIPLY")
    color = n.mix(0.5, deeper, n.gray(n.blend(0.35, fiber, rings)), "OVERLAY", NOISE)
    n.put(n.mix(0.8, color, n.crease(0.3, 1.5, (0.10, 0.05, 0.03)), "MULTIPLY", AO), bsdf.inputs["Base Color"])
    n.put(n.blend(n.math("MULTIPLY", 1.0, 1.0, ROUGH), 0.5, n.blend(fiber, 0.30, 0.55)), bsdf.inputs["Roughness"])
    bumped(n, bsdf, fiber, 0.002, 0.5, NOISE)


CLOTHS = {"fabric": ((0.42, 0.13, 0.055), (0.13, 0.19, 0.12), (0.50, 0.30, 0.10), (0.16, 0.20, 0.27)),
          "blanket": ((0.55, 0.20, 0.10), (0.20, 0.28, 0.17), (0.62, 0.37, 0.12), (0.45, 0.17, 0.17)),
          "rug": ((0.40, 0.25, 0.15), (0.20, 0.22, 0.20), (0.45, 0.20, 0.13), (0.19, 0.22, 0.30))}


DYES = (1.9, 0.95, 0.62), (0.85, 1.25, 0.80), (0.80, 1.05, 1.55), (2.0, 1.45, 0.70)


def calm(n, colors):
    """One of these colors for each thing, always the same one for the same thing."""
    pick = n.add("ShaderNodeValToRGB", i0=n.add("ShaderNodeObjectInfo").outputs["Random"])
    pick.color_ramp.interpolation = "CONSTANT"
    for i, color in enumerate(colors):
        spot = pick.color_ramp.elements[i] if i < 2 else pick.color_ramp.elements.new(i / 4)
        spot.position, spot.color = i / 4, (*color, 1)
    return pick.outputs[0]


def cloth(mat, kind, weave=0.012, folds=0.02):
    """Woven thread, soft folds and a little fuzz. Each thing picks one of four calm colors, so no two rooms match."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    where, flat, _ = patch_of(n)
    x, y, _ = n.add("ShaderNodeSeparateXYZ", i0=flat).outputs
    thread = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", x, math.tau / weave)), n.math("SINE", n.math("MULTIPLY", y, math.tau / weave)))
    stripe = n.steps(n.math("SINE", n.math("MULTIPLY", y, math.tau / (0.42 if kind == "rug" else 0.16))), 0.55, 0.75)
    color = n.mix(n.math("MULTIPLY", stripe, 0.0 if kind == "fabric" else 0.45), calm(n, CLOTHS[kind]), (0.72, 0.60, 0.45, 1))
    color = n.mix(0.5, color, n.gray(n.steps(n.noise(where, 60, 4.0), 0.3, 0.7)), "OVERLAY", NOISE)
    n.put(n.mix(0.8, color, n.crease(0.25, 1.4, (0.12, 0.06, 0.05)), "MULTIPLY", AO), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Sheen Weight"].default_value = 0.9, 0.35
    bumped(n, bsdf, thread, weave / 4, 0.7, NORMAL)
    bumped(n, bsdf, n.noise(where, 4.0, 2.0), folds, 1.0, NOISE)


def linen(mat):
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    bsdf.inputs["Sheen Weight"].default_value = 0.3
    weather(mat, 0.1, 40.0)
    bumped(n, bsdf, n.noise(n.add("ShaderNodeNewGeometry").outputs["Position"], 5.0, 3.0), 0.03, 0.8, NOISE)


def tiles(mat, wide=0.3, wet=1.0, light=(0.50, 0.56, 0.54), dark=(0.33, 0.41, 0.40)):
    """Glazed tiles with sunk grout. wet leaves shiny patches of water between the dry ones."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    where, flat, _ = patch_of(n)
    brick = n.add("ShaderNodeTexBrick", props={"offset": 0.0}, Vector=flat, Color1=(0, 0, 0, 1), Color2=(1, 1, 1, 1), Mortar=(0.5, 0.5, 0.5, 1), Scale=1.0,
                  Mortar_Size=0.005, Mortar_Smooth=0.3, Brick_Width=wide, Row_Height=wide)
    cloudy, grout = n.steps(n.noise(where, 7.0, 6.0), 0.3, 0.7), n.math("MULTIPLY", brick.outputs["Factor"], 1.0, NORMAL)
    puddle = n.math("MULTIPLY", n.math("MULTIPLY", n.steps(n.noise(where, 1.7, 3.0), 0.46, 0.52), wet), 1.0, ROUGH)
    color = n.mix(0.18, n.mix(brick.outputs["Color"], (*light, 1), (*dark, 1)), n.gray(cloudy), "OVERLAY", NOISE)
    color = n.mix(n.math("MULTIPLY", puddle, 0.45), color, (0.05, 0.07, 0.07, 1))
    color = n.mix(n.math("MULTIPLY", grout, 0.8), color, (0.10, 0.09, 0.08, 1))
    n.put(n.mix(0.8, color, n.crease(0.4, 1.4, (0.08, 0.07, 0.06)), "MULTIPLY", AO), bsdf.inputs["Base Color"])
    n.put(n.blend(puddle, 0.55, 0.03), bsdf.inputs["Roughness"])
    bumped(n, bsdf, n.math("SUBTRACT", 1.0, grout), 0.015)


def planks(name, light, dark, wide=0.14, long=2.2, turn=0.0):
    """Wood boards with cut grooves, each board its own shade."""
    mat = paint(name, light)
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    spot = n.add("ShaderNodeNewGeometry").outputs["Position"]
    where = n.add("ShaderNodeMapping", Vector=spot, Rotation=(0, 0, turn)).outputs[0]
    board = n.add("ShaderNodeTexBrick", props={"offset": 0.37}, Vector=where, Color1=(0, 0, 0, 1), Color2=(1, 1, 1, 1), Mortar=(0.5, 0.5, 0.5, 1), Scale=1.0,
                  Mortar_Size=0.004, Mortar_Smooth=0.35, Brick_Width=long, Row_Height=wide)
    own = n.add("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=where, i1=n.add("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", board.outputs["Color"], 37.0), Z=n.math("MULTIPLY", board.outputs["Color"], 11.0)).outputs[0]).outputs[0]
    fiber = n.steps(n.noise(n.add("ShaderNodeMapping", Vector=own, Scale=(1.3, 24, 1)).outputs[0], 3.0, 10.0), 0.28, 0.74)
    worn = n.steps(n.noise(spot, 0.9, 5.0), 0.3, 0.7)
    groove = n.math("MULTIPLY", board.outputs["Factor"], 1.0, NORMAL)
    wood = n.mix(board.outputs["Color"], (*light, 1), (*dark, 1))
    wood = n.mix(0.6, wood, n.gray(n.blend(0.3, fiber, worn)), "OVERLAY", NOISE)
    wood = n.mix(0.8, wood, n.crease(0.45, 1.5, (0.08, 0.05, 0.04)), "MULTIPLY", AO)
    n.put(n.mix(n.math("MULTIPLY", groove, 0.8), wood, (0.02, 0.01, 0.006, 1)), bsdf.inputs["Base Color"])
    n.put(n.blend(n.math("MULTIPLY", 1.0, 1.0, ROUGH), 0.5, n.blend(worn, 0.22, n.blend(fiber, 0.40, 0.60))), bsdf.inputs["Roughness"])
    bumped(n, bsdf, n.math("SUBTRACT", n.math("MULTIPLY", fiber, 0.10, NOISE), groove), 0.008)
    return mat


def shadow_free(mat, share=1.0):
    """Lets light through on its way to other things. The eye still sees the real surface."""
    n, out = Nodes(mat.node_tree), mat.node_tree.nodes["Material Output"].inputs["Surface"]
    clear = n.math("MULTIPLY", n.add("ShaderNodeLightPath").outputs["Is Shadow Ray"], share)
    n.put(n.add("ShaderNodeMixShader", i0=clear, i1=out.links[0].from_socket, i2=n.add("ShaderNodeBsdfTransparent").outputs[0]).outputs[0], out)


def set_all(mat, **sockets):
    for name, value in sockets.items():
        shader(mat).inputs[name.replace("_", " ")].default_value = value


def glass(mat, tint=(0.96, 0.99, 0.98), edge=0.45):
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    set_all(mat, Base_Color=(*tint, 1), Roughness=0.0, Metallic=0.0, Transmission_Weight=1.0, Thin_Wall=True, Emission_Color=(0.75, 0.92, 1.0, 1))
    n.put(n.math("MULTIPLY", n.math("POWER", n.add("ShaderNodeLayerWeight", Blend=0.35).outputs["Fresnel"], 1.5), edge, RIM), bsdf.inputs["Emission Strength"])
    shadow_free(mat)


def glow_through(mat, color=None, glow=0.0):
    """Thin cloth, paper or leaf: light on one side shows on the other."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    if color:
        set_all(mat, Base_Color=(*color, 1))
    before = base(bsdf, "Base Color")
    set_all(mat, Subsurface_Weight=1.0, Subsurface_Radius=(1.0, 0.42, 0.16), Subsurface_Scale=0.05, Thin_Wall=True, Emission_Strength=glow)
    bsdf.label = SSS
    n.put(before if color else n.mix(0.25, before, n.gray(n.noise(n.add("ShaderNodeNewGeometry").outputs["Position"], 30.0)), "OVERLAY", NOISE), bsdf.inputs["Base Color"])


def shiny(mat, color, dull, metal):
    """A flat mirror: the standing mirror, or the dark front of a TV."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    clean = n.math("MULTIPLY", 1.0, 1.0, MIRROR)
    set_all(mat, Base_Color=(*color, 1), Emission_Strength=0.0)
    n.put(n.blend(clean, dull, 0.01), bsdf.inputs["Roughness"])
    n.put(n.math("MULTIPLY", clean, metal), bsdf.inputs["Metallic"])
    if not metal:
        n.put(clean, bsdf.inputs["Coat Weight"])
        set_all(mat, Coat_Roughness=0.01, Coat_IOR=2.2)


def screen(mat):
    """A TV left on low: a slow warm and blue picture under dark shiny glass."""
    shiny(mat, (0.006, 0.007, 0.010), 0.6, 0.0)
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    wide = n.add("ShaderNodeMapping", Vector=n.add("ShaderNodeNewGeometry").outputs["Position"], Scale=(0.5, 0.5, 3)).outputs[0]
    blob = n.steps(n.noise(wide, 1.6, 1.0), 0.40, 0.64)
    n.put(n.mix(blob, (0.03, 0.10, 0.30, 1), (1.0, 0.45, 0.18, 1)), bsdf.inputs["Emission Color"])
    n.put(n.blend(blob, 0.25, 2.6), bsdf.inputs["Emission Strength"])


def bulb(mat):
    set_all(mat, Base_Color=(1.0, 0.85, 0.65, 1), Emission_Color=(1.0, 0.62, 0.30, 1), Emission_Strength=14.0)
    shadow_free(mat)


def metal(mat):
    set_all(mat, Metallic=1.0, Roughness=0.3)
    weather(mat, 0.15, 30.0)


def dyed(mat):
    """The scanned bed and armchair have gray cloth. Each one gets its own calm color, and the dark wood around it stays wood."""
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    gray = base(bsdf, "Base Color")
    pale = n.steps(n.add("ShaderNodeRGBToBW", i0=gray).outputs[0], 0.06, 0.16)
    n.put(n.mix(pale, gray, n.mix(1.0, gray, calm(n, DYES), "MULTIPLY")), bsdf.inputs["Base Color"])
    weather(mat, 0.1, 40.0, 0.6, 0.0)


def black_hair(mat):
    """The warm lamps turn black hair brown, and her own camera sees it black. A cooler black looks black again here."""
    if max(shader(mat).inputs["Base Color"].default_value[:3]) < 0.05:
        set_all(mat, Base_Color=(0.012, 0.016, 0.028, 1))


def pane(mat):
    """Thin clear window glass: the real outside shows, and the daylight comes in."""
    set_all(mat, Base_Color=(1.0, 1.0, 1.0, 1), Alpha=1.0, Roughness=0.0, Transmission_Weight=1.0, Thin_Wall=True)
    shadow_free(mat)


STYLE = {"gothicbed_01": dyed, "armchair_01": dyed, "windowglass": pane, "wood_oak": grain, "wood_walnut": grain, "fabric": lambda m: cloth(m, "fabric"), "blue": lambda m: cloth(m, "fabric"), "blanket": lambda m: cloth(m, "blanket"),
         "rug": lambda m: cloth(m, "rug", 0.03, 0.008), "curtain": lambda m: glow_through(m, (0.75, 0.52, 0.32)), "tile": tiles, "glass": glass,
         "water": lambda m: glass(m, (0.45, 0.85, 0.88), 0.15), "shade": lambda m: glow_through(m, (1.0, 0.80, 0.55), 0.12), "leaf": lambda m: glow_through(m, (0.13, 0.30, 0.07)),
         "bulb": bulb, "screen": screen, "mirror": lambda m: shiny(m, (0.88, 0.90, 0.90), 0.6, 1.0), "metal": metal, "metal_brushed": metal, "white": linen,
         "paint": plaster, "beige_wall_001": plaster, "ceramic_white": lambda m: weather(m, 0.05, 6.0, 0.6, 0.05)}
WET_ROOM, COOK_ROOM = {"toilet", "bathtub", "shower"}, {"kitchen", "kitchen_counter", "fridge", "stove"}
BOARDS = ((0.42, 0.215, 0.095), (0.215, 0.098, 0.042)), ((0.52, 0.36, 0.21), (0.36, 0.23, 0.125)), ((0.20, 0.095, 0.045), (0.10, 0.045, 0.022))


def called(mat):
    return re.sub(r"\.\d+$", "", mat.name).lower()


def middle_of(obj, name):
    """The middle and size of the faces painted with this material, or None."""
    slots = {i for i, m in enumerate(obj.data.materials) if m and called(m) == name}
    points = [obj.matrix_world @ obj.data.vertices[v].co for f in obj.data.polygons if f.material_index in slots for v in f.vertices]
    if not points:
        return None
    low, high = (Vector(f(p[i] for p in points) for i in range(3)) for f in (min, max))
    return (low + high) / 2, high - low


class Extras:
    """The only things the look adds: lights, plus the plain ground outside."""

    def __init__(self):
        self.home = bpy.data.collections.new("Look")
        bpy.context.scene.collection.children.link(self.home)

    def keep(self, name, data, at):
        obj = bpy.data.objects.new(name, data)
        obj.location = at
        self.home.objects.link(obj)
        return obj

    def box(self, name, x0, y0, z0, x1, y1, z1, mat):
        mesh = bpy.data.meshes.new(name)
        half = Vector((x1 - x0, y1 - y0, z1 - z0)) / 2
        mesh.from_pydata([(x * half.x, y * half.y, z * half.z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [],
                         [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        mesh.materials.append(mat)
        return self.keep(name, mesh, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

    def light(self, name, kind, at, power, color, size=0.05, aim=None):
        obj = self.keep(name, bpy.data.lights.new(name, kind), at)
        obj.data.energy, obj.data.color = power, color
        setattr(obj.data, "size" if kind == "AREA" else "shadow_soft_size", size)
        if aim is not None:
            obj.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        return obj


def tank_light(g, name, at, wide):
    """The tank's lamp shines down through the water, and the waves bend it into moving lines. The lines are painted into the lamp."""
    lamp = g.light(name, "SPOT", at, 90, (0.62, 0.95, 1.0), 0.004, at - Vector((0, 0, 1)))
    lamp.data.spot_size, lamp.data.spot_blend = 2 * math.atan((wide * 0.5 + 0.5) / at.z), 0.5
    lamp.data.use_nodes = True
    n = Nodes(lamp.data.node_tree)
    x, y, z = n.add("ShaderNodeSeparateXYZ", i0=n.add("ShaderNodeTexCoord").outputs["Normal"]).outputs
    ray = n.add("ShaderNodeCombineXYZ", X=n.math("DIVIDE", x, z), Y=n.math("DIVIDE", y, z)).outputs[0]
    bent = n.add("ShaderNodeVectorMath", props={"operation": "ADD"}, i0=ray, i1=n.gray(n.math("MULTIPLY", n.noise(ray, 5.0, 2.0), 0.25))).outputs[0]
    line = n.add("ShaderNodeTexVoronoi", props={"feature": "DISTANCE_TO_EDGE"}, Vector=bent, Scale=9.0).outputs[0]
    lines = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1.0, n.math("MINIMUM", n.math("MULTIPLY", line, 2.2), 1.0)), 5.0), 5.0)
    emit = next(x for x in lamp.data.node_tree.nodes if x.bl_idname == "ShaderNodeEmission")
    n.put(n.blend(1.0, 0.6, n.math("MULTIPLY", lines, 1.6), CAUSTIC), emit.inputs["Strength"])


def light_piece(g, obj):
    """Lamps that exist get their light, right where their bulb or shade is."""
    lit = middle_of(obj, "bulb") or middle_of(obj, "shade")
    if lit and "_lamp" in obj.name:
        g.light(f"{obj.name}_light", "POINT", lit[0], 22, (1.0, 0.60, 0.28), 0.05)
    water = middle_of(obj, "water")
    if water:
        mid, size = water
        tank_light(g, f"{obj.name}_light", mid + Vector((0, 0, size.z / 2 + 0.04)), size.x)


def ground(g, wide, deep):
    mat = paint("Ground", (0.44, 0.45, 0.34), 0.95)
    n, bsdf = Nodes(mat.node_tree), shader(mat)
    where = n.add("ShaderNodeNewGeometry").outputs["Position"]
    color = n.mix(n.steps(n.noise(where, 0.35, 5.0), 0.3, 0.7), (0.38, 0.40, 0.28, 1), (0.50, 0.50, 0.40, 1))
    blade = n.noise(where, 45.0, 6.0)
    n.put(n.mix(0.3, color, n.gray(n.steps(blade, 0.3, 0.7)), "OVERLAY", NOISE), bsdf.inputs["Base Color"])
    bumped(n, bsdf, blade, 0.03, 1.0, NOISE)
    g.box("Ground", -900, -900, -0.14, wide + 900, deep + 900, -0.1, mat)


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
    for name, off, power, color in (("RimLeft", (-1.1, 1.3, 0.9), 70, (0.55, 0.78, 1.0)), ("RimRight", (1.3, 1.0, 0.7), 60, (1.0, 0.62, 0.40))):
        lamp = g.light(name, "AREA", off, power, color, 0.6, (0, 0, 0))
        lamp["word"], lamp.light_linking.receiver_collection = RIM, hers
        follow = lamp.constraints.new("COPY_LOCATION")
        follow.target, follow.use_offset = belfy, True


def sky(scene, sun, sunny):
    """A clear late afternoon: a real sky, with one low warm sun that comes in through the windows, so every leg and stool has a shadow to stand on."""
    n, down = Nodes(scene.world.node_tree), Vector((0.62, 0.42, -0.50))
    air = n.add("ShaderNodeTexSky", props={"sky_type": "MULTIPLE_SCATTERING", "sun_disc": False, "sun_elevation": math.asin(-down.normalized().z), "sun_rotation": math.atan2(-down.x, -down.y)})
    n.put(n.add("ShaderNodeBackground", Color=air.outputs[0], Strength=0.12).outputs[0], scene.world.node_tree.nodes["World Output"].inputs["Surface"])
    sun["word"], sun.data.energy, sun.data.angle, sun.data.color = SHADOW, sunny, math.radians(2.5), (1.0, 0.84, 0.66)
    sun.rotation_euler = down.to_track_quat("-Z", "Y").to_euler()


def tone(scene, bloom=1.1, exposure=0.9, haze=0.45):
    """Far things get a little hazy, bright things get a glow, then film-like color at the very end. The haze is worked out from how far each point is, so it costs no light rays. How far is random behind glass, so it is cleaned first, or the haze puts white dots there."""
    group = bpy.data.node_groups.new("BelfyLook", "CompositorNodeTree")
    group.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n = Nodes(group)
    scene.view_layers[0].use_pass_mist = True
    scene.world.mist_settings.start, scene.world.mist_settings.depth, scene.world.mist_settings.falloff = 4, 26, "LINEAR"
    drawn = n.add("CompositorNodeRLayers")
    far = n.add("CompositorNodeDenoise", Image=drawn.outputs["Mist"]).outputs[0]
    hazy = n.mix(n.math("MULTIPLY", far, haze), drawn.outputs["Image"], (0.82, 0.78, 0.74, 1), word=FOG)
    glare = n.add("CompositorNodeGlare", BLOOM, Type="Bloom", Quality="High", Threshold=2.0, Smoothness=0.2, Strength=bloom, Size=0.62, Image=hazy)
    n.put(glare.outputs["Image"], n.add("NodeGroupOutput").inputs[0])
    scene.compositing_node_group = group
    scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = "ACES 2.0", "None", exposure


class Floors:
    """Wet tiles where there is a bath or toilet, dry warm tiles where people cook, and three woods for the rest."""

    def __init__(self):
        self.made = {}

    def under(self, things, room):
        kind = "bath" if things & WET_ROOM else "kitchen" if things & COOK_ROOM else 2 if any("bed" in t for t in things) and room % 2 else 1 if any("bed" in t for t in things) else 0
        if kind not in self.made:
            self.made[kind] = mat = planks("HomePlanks", *BOARDS[kind], 0.15, 1.9) if isinstance(kind, int) else paint("HomeTiles", (0.5, 0.5, 0.5))
            if kind == "bath":
                tiles(mat)
            elif kind == "kitchen":
                tiles(mat, 0.4, 0.0, (0.58, 0.47, 0.36), (0.45, 0.35, 0.26))
        return self.made[kind]


def dress(trip, belfy, sun):
    scene, g, (wide, deep) = bpy.context.scene, Extras(), trip["room"]
    bpy.context.view_layer.update()
    things = [o for o in scene.objects if o.type == "MESH" and o.name.startswith(("Wall", "Glass", "Piece", "Decor"))]
    for mat in {m for o in things for m in o.data.materials if m}:
        STYLE.get(called(mat), weather)(mat)
    for mat in (m for m in bpy.data.materials if called(m) == "hair"):
        black_hair(mat)
    for obj in things:
        light_piece(g, obj)
    floors, (sunny, fill, exposure) = Floors(), (12.0, 6.0, 0.9) if trip.get("ceilings") else (4.0, 2.8, 0.5)
    room_of, here = trip.get("room_of", range(len(trip["rooms"]))), {}
    for room, (a, b, c, d) in zip(room_of, trip["rooms"], strict=True):
        here.setdefault(room, set()).update(p["type"] for p in trip["furniture"] if a <= (p["rect"][0] + p["rect"][2]) / 2 <= c and b <= (p["rect"][1] + p["rect"][3]) / 2 <= d)
    for i, (room, (a, b, c, d)) in enumerate(zip(room_of, trip["rooms"], strict=True)):
        scene.objects[f"Floor{i}"].data.materials[0] = floors.under(here[room], room)
        if min(c - a, d - b) < NARROW:
            continue
        glow = g.light(f"RoomGlow{i}", "AREA", ((a + c) / 2, (b + d) / 2, 2.45), fill * (c - a) * (d - b), (1.0, 0.85, 0.70), min(c - a, d - b) * 0.6, ((a + c) / 2, (b + d) / 2, 0))
        glow.visible_camera = glow.visible_glossy = False
    for i in range(len(trip["rooms"]), len(trip["rooms"]) + len(trip.get("doors", []))):
        scene.objects[f"Floor{i}"].data.materials[0] = floors.under(set(), 0)
    ground(g, wide, deep)
    sky(scene, sun, sunny)
    rim_her(g, belfy)
    tone(scene, exposure=exposure)


def without(word):
    """Takes one word back out of the finished picture and leaves the other eleven. Call what it returns to put the word back."""
    scene, back = bpy.context.scene, []

    def turn(thing, name, value):
        back.append((thing, name, getattr(thing, name)))
        setattr(thing, name, value)

    lamps = [x.node_tree for x in bpy.data.lights if x.node_tree]
    for tree in (*(m.node_tree for m in bpy.data.materials if m.node_tree), *lamps, scene.compositing_node_group):
        for node in (n for n in tree.nodes if n.label == word):
            knob = node.inputs[KNOB[node.bl_idname]]
            for link in list(knob.links):
                back.append((tree, link.from_socket, knob))
                tree.links.remove(link)
            turn(knob, "default_value", 0.0)
    for obj in (o for o in scene.objects if o.get("word") == word):
        turn(obj.data, *(("energy", 0) if word == RIM else ("use_shadow", False)))
    if word == ACES:
        turn(scene.view_settings, "view_transform", "Standard")

    def put_back():
        for thing, name, value in back:
            thing.links.new(name, value) if isinstance(thing, bpy.types.NodeTree) else setattr(thing, name, value)

    return put_back
