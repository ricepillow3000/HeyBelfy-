"""Makes a real, very short beam film from the saved flights. It needs Blender, ffmpeg and Pillow, like the other tests here, so it doesn't run in the merge check."""
import json
import pathlib
import subprocess
import sys

import numpy as np
import pytest

SIM = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SIM / "blender"), str(SIM / "python" / "tests")]
import beam_camera
import beam_story as story
import beam_words
import check_beams
import make_beam_film
from beam_flights import KEPT, made_up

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


def make(folder, flight, moments):
    return subprocess.run([sys.executable, str(SIM / "blender" / "make_beam_film.py"), str(KEPT / flight), str(KEPT / "table.json"), str(folder), "--moments", moments, "--shapes", "wide", "--speed", "3"], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)


def test_a_real_film_matches_its_flight_and_the_same_film_with_a_lie_in_it_does_not(tmp_path):
    done = make(tmp_path / "film", "nose.json", "80-80.3")
    assert done.returncode == 0, done.stdout + done.stderr
    note, video = tmp_path / "film" / "wide.json", tmp_path / "film" / "wide.mp4"
    honest = [picture.copy() for picture in check_beams.frames(video, (1920, 1080))]
    assert check_beams.check(note) == 3 and len(honest) == 3 + beam_words.ENDING
    digit = [picture.copy() for picture in honest]
    digit[1][900:1000, 420:660] = digit[1][900:1000, 440:680]
    late = [*honest[:2], np.roll(honest[2], 24, axis=0), *honest[3:]]
    for lie in (digit, late, [np.full_like(picture, (255, 0, 0)) for picture in honest], honest[:-1]):
        make_beam_film.run("ffmpeg", ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", str(video)], lie)
        note.write_text(json.dumps(json.loads(note.read_text()) | check_beams.fingerprint(video)))
        with pytest.raises(SystemExit, match="doesn't match its flight"):
            check_beams.check(note)


def test_a_moment_where_a_beam_stops_in_the_air_is_refused(tmp_path):
    done = make(tmp_path / "film", "both.json", "200-200.3")
    assert done.returncode != 0 and "empty air" in done.stderr
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920)], ids=["wide", "tall"])
def test_real_words_stay_off_her_part_and_one_wrong_word_shows(tmp_path, size):
    (wide, tall), raw, flight = size, np.full((size[1], size[0], 3), (150, 140, 130), np.uint8), story.load(made_up(tmp_path, steps=600))
    _, top, _, bottom = beam_camera.FREE[wide > tall]
    for k in (0, 60, 200):
        said = beam_words.write(raw, flight, k, k, 3)
        rows, columns = np.nonzero((said != raw).any(axis=2))
        assert not ((rows > top * tall) & (rows < bottom * tall)).any()
        left, high, right, low = check_beams.SAFE_ON_PHONES
        assert wide > tall or (columns.min() > left * wide and columns.max() < right * wide and rows.min() > high * tall and rows.max() < low * tall)
        for wrong, speed in ((flight, 2), (flight._replace(speed=[0.101] * 600), 3)):
            assert check_beams.far_off(said, beam_words.write(raw, wrong, k, k, speed)) > 2 * check_beams.SAME


def test_a_beam_behind_glass_never_leaves_a_pale_box(tmp_path):
    done = subprocess.run([make_beam_film.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", BEHIND_GLASS, "--", str(SIM / "blender"), str(tmp_path)], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr
    edge, middle = map(float, done.stdout.split("EDGE AND MIDDLE")[1].split()[:2])
    assert abs(edge) < 0.02 < 0.1 < middle
