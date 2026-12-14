import pathlib
import struct

import pytest

from test_blender_body import glb_json

ROOT = pathlib.Path(__file__).resolve().parents[3]
COMMITTED = ROOT / "sim" / "godot" / "models" / "furniture"
SIZE_TOL = 0.01
EDGE_TOL = 0.001

FOOTPRINTS = {
    "bed": (1.05, 2.09, 1.00), "nightstand": (0.40, 0.48, 0.55), "desk": (1.05, 0.50, 0.75), "chair": (0.62, 0.60, 1.29),
    "bookshelf": (0.80, 0.28, 2.02), "dresser": (1.60, 0.48, 0.78), "pc_tower": (0.23, 0.45, 0.466), "figure_shelf": (0.40, 0.28, 2.02),
    "daybed": (1.99, 1.05, 0.83), "guest_bed": (1.50, 1.99, 1.00), "small_dresser": (0.80, 0.48, 0.78), "side_table": (0.55, 0.55, 0.45),
    "luggage_rack": (0.756, 0.381, 0.489), "floor_mirror": (0.78, 0.06, 1.96), "reading_chair": (0.68, 0.82, 1.00),
    "twin_bed": (1.12, 1.99, 1.00), "wardrobe": (0.78, 0.50, 1.90), "toy_storage": (0.99, 0.44, 0.56),
    "king_bed": (2.089, 2.111, 1.00), "armchair": (0.819, 0.959, 1.010),
    "vanity": (0.635, 0.552, 0.886), "toilet": (0.447, 0.749, 0.781), "bathtub": (1.524, 0.768, 0.368), "shower": (1.524, 0.914, 1.956),
}
EXPECT = {
    name: ((w, h, d), (-w / 2, 0, -d / 2), (w / 2, h, d / 2)) for name, (w, d, h) in FOOTPRINTS.items()
}
EXPECT.update({
    "monitor": ((0.539, 0.364, 0.182), (-0.525, 0.75, -0.25), (0.525, 0.75 + 0.364, 0.0)),
    "keyboard": ((0.45, 0.024, 0.155), (-0.525, 0.75, 0.0), (0.525, 0.75 + 0.024, 0.25)),
    "lamp": ((0.127, 0.229, 0.127), (-0.20, 0.55, -0.24), (0.20, 0.55 + 0.229, 0.24)),
    "books": ((None, None, None), (-0.40, 0, -0.14), (0.40, 2.02, 0.14)),
    "figures": ((None, None, None), (-0.20, 0, -0.14), (0.20, 2.02, 0.14)),
    "poster": ((0.50, 0.70, 0.01), (-0.25, 0, 0), (0.25, 0.70, 0.01)),
    "wall_art": ((0.52, 0.72, 0.02), (-0.26, 0, 0), (0.26, 0.72, 0.02)),
    "coat_hooks": ((0.60, 0.08, 0.04), (-0.30, 0, 0), (0.30, 0.08, 0.04)),
    "towel_rail": ((0.654, 0.060, 0.076), (-0.327, 0, 0), (0.327, 0.060, 0.076)),
    "rug": ((1.0, None, 1.0), (-0.5, 0, -0.5), (0.5, 0.02, 0.5)),
})
MIN_SPAN = {"books": (0.6, 1.0, 0.1), "figures": (0.25, 1.0, 0.05)}
WHY = {"daybed": "its top is 0.83, 2 cm under the 0.85 cut-off, and a taller daybed would turn into a wall for Belfy"}
NAMES = sorted(EXPECT)
FACING = {
    "chair": (0.75, 1, "the backrest goes on +Z, its seat faces the desk"),
    "bed": (0.70, -1, "the headboard goes at the wall side, -Z"),
    "daybed": (0.76, -1, "the back panel goes at the wall side, -Z"),
    "guest_bed": (0.70, -1, "the headboard goes at the wall side, -Z"),
    "twin_bed": (0.70, -1, "the headboard goes at the wall side, -Z"),
    "king_bed": (0.70, -1, "the headboard goes at the wall side, -Z"),
    "reading_chair": (0.75, -1, "the backrest goes at the wall side, -Z, its seat faces +Z"),
    "armchair": (0.75, -1, "the tall wing back goes at the wall side, -Z, its seat faces +Z"),
    "toilet": (0.60, -1, "the tall tank goes at the wall side, -Z, its bowl reaches toward +Z"),
    "bathtub": (0.36, -1, "the higher back edge goes at the wall side, -Z, its apron faces +Z"),
    "shower": (1.50, -1, "the tall back wall goes at the wall side, -Z, its opening and curb face +Z"),
}


def bounds(path):
    doc = glb_json(path)
    lows, highs = [], []
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        assert set(node) <= {"mesh", "name"}, f"{path.name} has a node transform: apply transforms in make_furniture.py"
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            acc = doc["accessors"][prim["attributes"]["POSITION"]]
            lows.append(acc["min"])
            highs.append(acc["max"])
    return [min(c) for c in zip(*lows)], [max(c) for c in zip(*highs)]


def check(name):
    path = COMMITTED / f"{name}.glb"
    assert path.exists(), f"{path} is missing: run make_furniture.py in Blender to write it"
    size, floor, ceiling = EXPECT[name]
    low, high = bounds(path)
    for axis, want, lo_ok, hi_ok, got_lo, got_hi in zip("xyz", size, floor, ceiling, low, high):
        fix = f"fix the {name} builder in make_furniture.py" + (f" ({WHY[name]})" if name in WHY and axis == "y" else "")
        assert got_lo >= lo_ok - EDGE_TOL and got_hi <= hi_ok + EDGE_TOL, (
            f"{name} {axis} runs {got_lo:.3f} to {got_hi:.3f} but must stay inside {lo_ok:.3f} to {hi_ok:.3f}: {fix}")
        if want is not None:
            assert got_hi - got_lo == pytest.approx(want, abs=SIZE_TOL), f"{name} {axis} span is {got_hi - got_lo:.3f}, should be {want}: {fix}"
    for axis, need, got_lo, got_hi in zip("xyz", MIN_SPAN.get(name, (0, 0, 0)), low, high):
        assert got_hi - got_lo >= need, f"{name} {axis} span is only {got_hi - got_lo:.3f}, needs {need}: put more {name} on the shelf in make_furniture.py"


def points(path):
    data, doc = path.read_bytes(), glb_json(path)
    start = 20 + struct.unpack("<I", data[12:16])[0]
    blob = data[start + 8:]
    found = []
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            acc = doc["accessors"][prim["attributes"]["POSITION"]]
            view = doc["bufferViews"][acc["bufferView"]]
            first, step = view.get("byteOffset", 0) + acc.get("byteOffset", 0), view.get("byteStride", 12)
            found += [struct.unpack_from("<3f", blob, first + i * step) for i in range(acc["count"])]
    return found


def check_facing(name):
    above, side, help_text = FACING[name]
    high = [z for _, y, z in points(COMMITTED / f"{name}.glb") if y > above]
    assert sum(high) / len(high) * side > 0, f"the {name} faces the wrong way: turn it 180 degrees about the vertical in make_furniture.py ({help_text})"


@pytest.mark.parametrize("name", NAMES)
def test_committed_glb_matches_its_spec(name):
    check(name)


@pytest.mark.parametrize("name", FACING)
def test_committed_glb_faces_the_right_way(name):
    check_facing(name)


def test_floor_mirror_glass_is_on_the_room_side():
    doc = glb_json(COMMITTED / "floor_mirror.glb")
    glass = next(p for p in doc["meshes"][0]["primitives"] if doc["materials"][p["material"]]["name"] == "Mirror")
    assert doc["accessors"][glass["attributes"]["POSITION"]]["min"][2] > 0, "the mirror face goes on +Z, the room side: fix floor_mirror in make_furniture.py"


FRONT_PARTS = {"wardrobe": "metal_brushed", "toy_storage": "Dark", "vanity": "metal_brushed"}


@pytest.mark.parametrize("name", FRONT_PARTS)
def test_door_knobs_and_bin_handles_are_on_the_room_side(name):
    doc = glb_json(COMMITTED / f"{name}.glb")
    parts = [p for p in doc["meshes"][0]["primitives"] if doc["materials"][p["material"]]["name"] == FRONT_PARTS[name]]
    assert parts, f"{name} has no {FRONT_PARTS[name]} knobs or handles: add them in make_furniture.py"
    assert min(doc["accessors"][p["attributes"]["POSITION"]]["min"][2] for p in parts) > 0, (
        f"the {name} knobs or handles sit toward the wall: put them on +Z, the room side, in make_furniture.py")
    rest = [p for p in doc["meshes"][0]["primitives"] if p not in parts]
    front = max(doc["accessors"][p["attributes"]["POSITION"]]["max"][2] for p in parts)
    body = max(doc["accessors"][p["attributes"]["POSITION"]]["max"][2] for p in rest)
    assert front >= body + 0.004, (
        f"the {name} knobs or handles sit flush with the front, so Godot flickers them: move the handles or bins in make_furniture.py so the handles stick out")


def test_wall_art_picture_faces_the_room():
    art = [z for x, y, z in points(COMMITTED / "wall_art.glb") if abs(x) < 0.22 and 0.04 < y < 0.68]
    assert sum(art) / len(art) > 0.01, "the wall_art picture faces the wall: put the picture on +Z, the room side, in make_furniture.py"


def test_coat_hooks_rail_sits_on_the_wall():
    rail = [z for x, y, z in points(COMMITTED / "coat_hooks.glb") if abs(x) > 0.28]
    assert max(rail) < 0.02, "the coat_hooks rail sits away from the wall: put the rail on the wall side, -Z, in make_furniture.py"


def test_towel_rail_bar_is_out_in_the_room_and_its_posts_are_on_the_wall():
    pts = points(COMMITTED / "towel_rail.glb")
    depth = [z for x, y, z in pts]
    bar_ends = [z for x, y, z in pts if abs(x) > 0.325]
    assert min(bar_ends) > 0.04, "the towel_rail bar sits on the wall: put the bar out on +Z, with the posts flush on the wall, in make_furniture.py"
    assert max(depth) > 0.07, "the towel_rail bar does not stick out on +Z, the room side: put the bar out on +Z in make_furniture.py"
    assert min(depth) == pytest.approx(0, abs=EDGE_TOL), f"the towel_rail posts start at z {min(depth):.3f}, not on the wall plane at 0: put the posts flush on the wall, with the bar out on +Z, in make_furniture.py"


def test_the_folder_readme_names_every_glb_and_the_axes():
    readme = (COMMITTED / "README.md").read_text(encoding="utf-8") if (COMMITTED / "README.md").exists() else ""
    missing = [n for n in NAMES + ["-Z", "origin"] if f"`{n}`" not in readme]
    assert not missing, f"sim/godot/models/furniture/README.md must name {missing} in backticks: it is the loader contract Godot follows"
