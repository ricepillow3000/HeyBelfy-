import pathlib
import re

import belfy_env

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"
MAIN = (GODOT / "main.gd").read_text(encoding="utf-8")
BELFY = (GODOT / "belfy.gd").read_text(encoding="utf-8")


def test_room_size_is_one_slider_in_the_inspector():
    m = re.search(r"^@export_range\(([0-9.]+), ([0-9.]+), [0-9.]+[^)]*\) var room_size := ([0-9.]+)", MAIN, re.M)
    assert m, "main.gd needs one Room Size slider: @export_range(...) var room_size := 4.0"
    low, high, default = map(float, m.groups())
    assert low <= default <= high
    assert default == belfy_env.ROOM, "the slider starts at the Python room's size, so the trained brain still fits"


def test_room_numbers_come_from_the_slider_not_typed_in():
    assert not re.search(r"^const ROOM", BELFY, re.M), "belfy.gd should get the room size from main.gd, not a fixed const"
    assert "3.5" not in MAIN, "nest spots should use room_size, not a typed-in 3.5"


def test_scripts_run_in_the_editor_but_keys_only_work_in_the_game():
    for name, text in (("main.gd", MAIN), ("belfy.gd", BELFY)):
        assert text.startswith("@tool"), f"{name} needs @tool so the editor shows the real room and Belfy in the middle"
        assert "Engine.is_editor_hint()" in text, f"{name} must not move Belfy or the nest while you are just editing"


def test_docs_name_the_godot_version_the_project_uses():
    project = (GODOT / "project.godot").read_text(encoding="utf-8")
    version = re.search(r'config/features=PackedStringArray\("([0-9.]+)"', project).group(1)
    root = GODOT.parents[1]
    for doc in (root / "sim" / "README.md", root / "docs" / "90-days.md"):
        found = re.findall(r"Godot ([0-9]+\.[0-9]+)", doc.read_text(encoding="utf-8"))
        assert found, f"{doc.name} should say which Godot to install"
        for v in found:
            assert v == version, f"{doc.name} says Godot {v} but the project uses {version}; update the doc"
