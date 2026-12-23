"""The shot report says how much of her a wall covers. A ball stands in for her here, so the right answer is plain geometry."""
import json
import subprocess

import pytest
from film_check import BLENDER, ROOT

SCENE = """
import json, sys
sys.path.insert(0, {folder!r})
import bpy
import shot_report
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(0, 0, 1))
belfy = bpy.context.object
belfy.name = "Belfy"
bpy.ops.object.camera_add(location=(2, 0, 1), rotation=(1.5708, 0, 1.5708))
bpy.context.scene.camera = bpy.context.object
bpy.ops.mesh.primitive_cube_add(size=1)
wall, said = bpy.context.object, []
wall.scale = 0.02, 1, 3
for edge in {edges}:
    wall.location = 1, edge + 0.5, 1
    bpy.context.view_layer.update()
    said.append(bool(shot_report.look({{"path": [[0, 0, 0]]}}, belfy, "", None, 0)["her not blocked"]))
print("SAID " + json.dumps(said))
"""
CASES = {"no wall": (0.6, True), "a tenth of her": (0.087, True), "a third of her": (0.033, False), "half of her": (-0.005, False)}


@pytest.fixture(scope="module")
def said():
    code = SCENE.format(folder=str(ROOT / "sim" / "blender"), edges=[edge for edge, _ in CASES.values()])
    done = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", code], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    lines = [line for line in done.stdout.splitlines() if line.startswith("SAID ")]
    assert lines, (done.stdout + done.stderr)[-1500:]
    return dict(zip(CASES, json.loads(lines[0][5:]), strict=True))


@pytest.mark.parametrize("name", CASES)
def test_a_wall_over_more_than_a_fifth_of_her_counts_as_blocked(said, name):
    assert said[name] == CASES[name][1]
