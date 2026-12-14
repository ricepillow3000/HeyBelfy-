import pathlib
import re

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"
ASSETS = GODOT / "assets"
PHYSICS_WORDS = r"StaticBody3D|RigidBody3D|CharacterBody3D|Area3D|CollisionShape3D|CollisionPolygon3D|create_\w*collision"


def test_the_bedroom_decor_is_its_own_node_built_from_the_box_layout():
    scene = (GODOT / "main.tscn").read_text(encoding="utf-8")
    assert 'path="res://decor.gd"' in scene and '[node name="Decor" type="Node3D" parent="."' in scene, "add a Decor node with decor.gd to main.tscn (HB-92)"
    build_room = (GODOT / "main.gd").read_text(encoding="utf-8").split("func _build_room()", 1)[1].split("\nfunc ", 1)[0]
    assert "$Decor.build(s, belfy.boxes, home)" in build_room, "dress the room from belfy.boxes, the same boxes she bumps into, so furniture can't drift from physics"


def test_the_decor_can_never_touch_physics():
    decor = (GODOT / "decor.gd").read_text(encoding="utf-8")
    assert not re.search(PHYSICS_WORDS, decor), "decor.gd is only a skin: no bodies, areas or collision shapes"
    assert not re.search(r"\bbelfy\b|boxes\s*[+\-*/]?=|\.append\(", decor), "decor.gd must not change Belfy or the box list it is given"
    for path in ("decor.gd", "tests/test_decor.gd"):
        assert "#" not in (GODOT / path).read_text(encoding="utf-8"), f"{path}: no code comments (John 2026-12-14), say it with names instead"
    for glb in ASSETS.rglob("*.glb"):
        assert b"-col" not in glb.read_bytes(), f"{glb.name} has a -col node, which Godot turns into a collision shape"


def test_every_asset_is_credited_cc0_and_small():
    credits = (ASSETS / "CREDITS.md").read_text(encoding="utf-8")
    folders = [d for d in ASSETS.iterdir() if d.is_dir()]
    assert folders, "the bedroom needs its CC0 assets in sim/godot/assets/<one folder each>"
    for folder in folders:
        line = next((ln for ln in credits.splitlines() if f"`{folder.name}/`" in ln), "")
        assert "https://" in line and "CC0" in line, f"CREDITS.md needs a line for `{folder.name}/` with its URL and CC0 license"
    size = sum(f.stat().st_size for f in ASSETS.rglob("*") if f.is_file())
    assert size < 20_000_000, f"assets are {size / 1e6:.1f} MB, keep them under 20 MB (1k textures)"


def test_the_look_pass_stays_in_the_scene():
    main = (GODOT / "main.gd").read_text(encoding="utf-8")
    scene = (GODOT / "main.tscn").read_text(encoding="utf-8")
    assert "_frame_room(s)" in main.split("func _build_room()", 1)[1].split("\nfunc ", 1)[0], "_build_room must frame the camera with _frame_room so any room size fits (HB-104)"
    assert "_shadow_under_belfy()" in main.split("func _process(", 1)[1].split("\nfunc ", 1)[0], "keep her shadow under her every frame in _process, after she has moved (HB-104)"
    assert "fov = 40.0" in scene.split('[node name="Camera" type="Camera3D"', 1)[1].split("\n[node", 1)[0], "the Camera needs fov = 40.0 in main.tscn (HB-104)"
    assert '[node name="Shadow" type="MeshInstance3D" parent="."' in scene, "Belfy's soft shadow node is gone from main.tscn (HB-104)"
    assert '[node name="DockLight" type="OmniLight3D" parent="Goal"' in scene, "the dock's light is gone from main.tscn (HB-104)"
    assert "#" not in (GODOT / "tests/test_camera.gd").read_text(encoding="utf-8"), "tests/test_camera.gd: no code comments (John 2026-12-14)"
