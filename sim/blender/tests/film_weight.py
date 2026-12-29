"""Weighs a home that film.py saved: file size, triangles, picture memory, and the time, memory and words of each frame.

Run: blender -b HOME.blend --python-exit-code 1 -P sim/blender/tests/film_weight.py -- OUT_DIR FRAME[,FRAME...] [CYCLES|BLENDER_EEVEE]
It draws every frame once to warm up the graphics card, then times it.
"""
import json
import os
import pathlib
import re
import sys
import time

import bpy


def tris(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def main():
    out, frames, *engine = sys.argv[sys.argv.index("--") + 1:]
    scene, peak, seconds, words = bpy.context.scene, [0.0], {}, {}
    if engine:
        scene.render.engine = engine[0]
    else:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"

    def heard(text, _=None):
        for number, unit in re.findall(r"Mem: ([\d.]+)([MG])", text):
            peak[0] = max(peak[0], float(number) * (1024 if unit == "G" else 1))

    bpy.app.handlers.render_stats.append(heard)
    scene.frame_set(int(frames.split(",")[0]))
    drawn, kept = 0, {}
    for spot in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = spot.object
        if obj.type == "MESH":
            key = obj.data.as_pointer()
            kept[key] = kept.get(key) or tris(obj.data)
            drawn += kept[key]
    for frame in map(int, frames.split(",")):
        scene.frame_set(frame)
        for name in ("warm", f"{frame:04d}"):
            scene.render.filepath, began = str(pathlib.Path(out).resolve() / f"{name}.png"), time.perf_counter()
            bpy.ops.render.render(write_still=True)
            seconds[frame] = round(time.perf_counter() - began, 2)
        words[frame] = " ".join(o.data.body for o in scene.objects if o.type == "FONT" and not o.hide_render)
    images = [i for i in bpy.data.images if i.size[0] and i.users and i.type == "IMAGE"]
    print("WEIGHT " + json.dumps({"engine": scene.render.engine, "blend_mb": round(os.path.getsize(bpy.data.filepath) / 1e6, 2), "triangles_drawn": drawn, "triangles_kept": sum(kept.values()),
                                  "pictures": len(images), "picture_mb": round(sum(i.size[0] * i.size[1] * 4 for i in images) / 1e6, 1), "render_peak_mb": peak[0], "seconds": seconds, "words": words}))


main()
