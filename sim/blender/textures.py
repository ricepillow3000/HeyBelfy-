"""apply_set_materials(objects, textures_dir): gives each material named after a texture set its real maps.

A material gets Color (sRGB), Roughness and NormalGL (Non-Color) from <textures_dir>/<set>/<set>_<Map>.jpg.
A material whose folder is missing keeps its flat color.
"""
import pathlib
import re

MAPS = ("Color", "Roughness", "NormalGL")


def picture(nodes, path, srgb):
    import bpy

    node = nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(path), check_existing=True)
    node.image.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    return node


def set_files(textures_dir, name):
    base = re.sub(r"\.\d{3,}$", "", name)
    files = {kind: pathlib.Path(textures_dir) / base / f"{base}_{kind}.jpg" for kind in MAPS}
    return files if all(path.is_file() for path in files.values()) else None


def apply_set_materials(objects, textures_dir):
    for mat in {m for obj in objects for m in getattr(obj.data, "materials", ()) if m}:
        files = set_files(textures_dir, mat.name)
        if not files:
            continue
        nodes, links, bsdf = mat.node_tree.nodes, mat.node_tree.links, mat.node_tree.nodes["Principled BSDF"]
        normal = nodes.new("ShaderNodeNormalMap")
        links.new(picture(nodes, files["Color"], True).outputs["Color"], bsdf.inputs["Base Color"])
        links.new(picture(nodes, files["Roughness"], False).outputs["Color"], bsdf.inputs["Roughness"])
        links.new(picture(nodes, files["NormalGL"], False).outputs["Color"], normal.inputs["Color"])
        links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
        if files["Color"].parent.name == "metal_brushed":
            bsdf.inputs["Metallic"].default_value = 1.0
