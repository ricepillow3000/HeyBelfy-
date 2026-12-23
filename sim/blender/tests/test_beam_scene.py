"""Runs the whole beam film maker, tiny, on the repo's own practice flight. It needs Blender and ffmpeg, like the other tests here."""
import json
import pathlib
import subprocess
import sys

SIM = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SIM / "blender"), str(SIM / "python" / "tests")]
import make_beam_film
from beam_flights import TRIP, repo_flight

BEHIND_GLASS = """
import sys, types
sys.path.insert(0, sys.argv[-2])
import bpy, beam_scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
def paint(kind):
    mat = bpy.data.materials.new(kind)
    tree = mat.node_tree
    tree.links.new(tree.nodes.new(kind).outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    return mat
clear, back = paint("ShaderNodeBsdfTransparent"), paint("ShaderNodeBsdfDiffuse")
for name, low, high in [("Back", (-1, 1, -1), (3, 1.1, 3))] + [(f"Pane{k}", (0, -1 + k / 10, 0), (2, -0.98 + k / 10, 2)) for k in range(3)]:
    bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(low, high)], scale=[b - a for a, b in zip(low, high)])
    bpy.context.object.data.materials.append(back if name == "Back" else clear)
bpy.ops.object.light_add(type="SUN", rotation=(1.0, 0, 0))
beam = beam_scene.Beam(types.SimpleNamespace(name="nose", works=True))
beam.line.location, beam.line.scale = (0, 0, 1), (2, 1, 1)
beam.knobs["strength"].outputs[0].default_value = beam.knobs["hit"].outputs[0].default_value = 1
beam.end.hide_render = beam.lamp.hide_render = True
bpy.ops.object.camera_add(location=(1, -3, 1), rotation=(1.5707963, 0, 0))
scene = bpy.context.scene
scene.camera, scene.camera.data.lens = bpy.context.object, 600
beam_scene.look(16)
scene.render.resolution_x = scene.render.resolution_y = 128
shades = []
for hidden in (True, False):
    beam.line.hide_render, scene.render.filepath = hidden, sys.argv[-1] + f"/{hidden}.png"
    bpy.ops.render.render(write_still=True)
    pixels = bpy.data.images.load(scene.render.filepath).pixels[:]
    shades.append([sum(pixels[4 * (128 * row + across)] for across in range(44, 84)) / 40 for row in (24, 64)])
print("EDGE AND MIDDLE", *[round(lit - dark, 3) for dark, lit in zip(*shades)])
"""


def make(folder, moments):
    repo_flight(folder)
    table = folder / "table.json"
    table.write_text(json.dumps({"nose": {"rows": [{"soft_touches": 1, "hard_hits": 0}]}}))
    return subprocess.run([sys.executable, str(SIM / "blender" / "make_beam_film.py"), str(folder / "repo_flight.json"), str(table), str(folder), "--moments", moments, "--shapes", "wide", "--speed", "12",
                           "--percent", "10", "--samples", "1", "--blenders", "1"], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)


def test_a_film_drawn_by_blender_matches_its_flight(tmp_path):
    done = make(tmp_path, "30-32")
    assert done.returncode == 0, done.stdout + done.stderr
    film = json.loads((tmp_path / "wide.json").read_text())
    assert len(film["pictures"]) == 5 and (tmp_path / "wide.mp4").stat().st_size > 1000
    assert film["flight_sha256"] == make_beam_film.sha(tmp_path / "repo_flight.json") != make_beam_film.sha(TRIP)
    said = (tmp_path / "wide.mp4.proof.txt").read_text(encoding="utf-8").splitlines()
    assert said[0].startswith("made by: ") and said[1] == f"from: {tmp_path / 'repo_flight.json'}"


def test_a_moment_where_a_beam_stops_in_the_air_is_refused(tmp_path):
    done = make(tmp_path, "42.4-43.2")
    assert done.returncode != 0 and "empty air" in done.stderr
    assert not (tmp_path / "wide.mp4.proof.txt").exists()


def test_a_beam_behind_glass_never_leaves_a_pale_box(tmp_path):
    done = subprocess.run([make_beam_film.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", BEHIND_GLASS, "--", str(SIM / "blender"), str(tmp_path)], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr
    edge, middle = map(float, done.stdout.split("EDGE AND MIDDLE")[1].split()[:2])
    assert abs(edge) < 0.02 < 0.1 < middle
