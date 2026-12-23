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
    "charging_dock": (0.60, 0.60, 0.045),
}
TAP = 0.27
HOUSEHOLD = {
    "sofa": (2.18, 0.88, 0.88), "coffee_table": (0.90, 0.55, 0.45), "tv_stand": (1.80, 0.42, 0.39), "tv": (1.23, 0.08, 0.72),
    "floor_lamp": (0.35, 0.35, 1.60), "house_plant": (0.50, 0.50, 1.50), "fish_tank": (1.22, 0.46, 1.28), "sideboard": (1.60, 0.40, 0.90),
    "kitchen_counter": (1.80, 0.64, 0.91 + TAP), "wall_cabinet": (1.80, 0.33, 0.76), "fridge": (0.91, 0.74, 1.78), "stove": (0.76, 0.66, 0.91),
    "range_hood": (0.76, 0.50, 0.60), "kitchen_island": (1.20, 0.75, 0.91), "bar_stool": (0.40, 0.40, 0.65), "dining_table": (1.40, 0.80, 0.74),
    "dining_chair": (0.45, 0.51, 0.95), "hanging_lamp": (0.45, 0.45, 0.30), "washing_machine": (0.69, 0.80, 0.98), "drying_rack": (1.73, 0.57, 1.03),
    "coat_stand": (0.50, 0.50, 1.75), "standing_mirror": (0.78, 0.06, 1.96),
}
FOOTPRINTS.update(HOUSEHOLD)
HANGS = {"tv": 0.39, "wall_cabinet": 1.37, "range_hood": 1.60, "hanging_lamp": 1.49}
PARTS = {
    "sofa": {"fabric"}, "tv": {"screen"}, "floor_lamp": {"Shade", "bulb", "metal_brushed"}, "house_plant": {"leaf", "soil", "ceramic_white"},
    "fish_tank": {"glass", "water", "gravel", "stone", "leaf", "fish"}, "kitchen_counter": {"stone_marble", "metal_brushed", "painted_white"},
    "wall_cabinet": {"painted_white", "metal_brushed", "glass"}, "fridge": {"metal_brushed"}, "stove": {"metal_brushed", "black_gloss"},
    "range_hood": {"metal_brushed", "bulb"}, "hanging_lamp": {"Shade", "bulb"}, "washing_machine": {"painted_white", "glass"},
    "coat_stand": {"wood_walnut", "fabric"}, "standing_mirror": {"mirror", "metal_brushed"}, "dining_table": {"wood_oak"},
}
MAX_TRIANGLES, MAX_BYTES = 40_000, 3_000_000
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
    "sofa": (0.70, -1, "the back cushions go at the wall side, -Z, its seat faces +Z"),
    "dining_chair": (0.60, -1, "the slatted backrest goes at the wall side, -Z, its seat faces +Z"),
    "range_hood": (0.40, -1, "the chimney goes at the wall side, -Z"),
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


def read(doc, blob, index, fmt):
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    size = struct.calcsize(fmt)
    first, step = view.get("byteOffset", 0) + acc.get("byteOffset", 0), view.get("byteStride", size)
    return [struct.unpack_from(fmt, blob, first + i * step) for i in range(acc["count"])]


def points(path):
    data, doc = path.read_bytes(), glb_json(path)
    blob = data[28 + struct.unpack("<I", data[12:16])[0]:]
    return [v for mesh in doc["meshes"] for prim in mesh["primitives"] for v in read(doc, blob, prim["attributes"]["POSITION"], "<3f")]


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


@pytest.mark.parametrize("name", HOUSEHOLD)
def test_household_piece_has_its_real_parts_and_stays_light(name):
    path = COMMITTED / f"{name}.glb"
    assert path.exists(), f"{path} is missing: run make_furniture.py in Blender to write it"
    doc = glb_json(path)
    missing = PARTS.get(name, set()) - {m["name"] for m in doc["materials"]}
    assert not missing, f"the {name} has no {sorted(missing)}: build those parts in make_furniture.py"
    triangles = sum(doc["accessors"][p["indices"]]["count"] // 3 for mesh in doc["meshes"] for p in mesh["primitives"])
    assert triangles < MAX_TRIANGLES and path.stat().st_size < MAX_BYTES, f"the {name} has {triangles} triangles and {path.stat().st_size} bytes: make its parts simpler"


@pytest.mark.parametrize("name", NAMES)
def test_only_see_through_parts_are_called_glass(name):
    solid = [m["name"] for m in glb_json(COMMITTED / f"{name}.glb")["materials"] if "glass" in m["name"] and m.get("alphaMode") != "BLEND"]
    assert not solid, f"real_house.gd makes everything called glass see-through, and {solid} on the {name} is solid: rename it in make_furniture.py"


def part_top(name, material):
    doc = glb_json(COMMITTED / f"{name}.glb")
    return max(doc["accessors"][p["attributes"]["POSITION"]]["max"][1] for p in doc["meshes"][0]["primitives"] if doc["materials"][p["material"]]["name"] == material)


def test_kitchen_counter_top_is_at_its_real_height_and_only_the_tap_stands_above_it():
    assert part_top("kitchen_counter", "stone_marble") == pytest.approx(0.91, abs=SIZE_TOL), "the worktop is not at 0.91 m: fix kitchen_counter in make_furniture.py"
    assert part_top("kitchen_counter", "painted_white") < 0.91 < part_top("kitchen_counter", "metal_brushed"), "only the metal tap goes above the worktop"


def test_the_readme_says_how_high_each_hanging_piece_hangs():
    rows = {line.split("`")[1]: line for line in (COMMITTED / "README.md").read_text(encoding="utf-8").splitlines() if line.startswith("| `")}
    wrong = [n for n, z in HANGS.items() if f"underside at {z:.2f} m" not in rows.get(n, "")]
    assert not wrong, f"the README row of {wrong} must say 'underside at' and its height, so the loader lifts it"
    assert HANGS["tv"] == HOUSEHOLD["tv_stand"][2], "the tv stands on its tv_stand"


FRONT_PARTS = {"wardrobe": "metal_brushed", "toy_storage": "Dark", "vanity": "metal_brushed", "sideboard": "metal_brushed", "wall_cabinet": "metal_brushed"}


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


FLUSH_TOL = 0.0005
FLUSH_AREA = 1e-6


def faces(path):
    data, doc = path.read_bytes(), glb_json(path)
    blob = data[28 + struct.unpack("<I", data[12:16])[0]:]
    found = []
    for prim in (p for mesh in doc["meshes"] for p in mesh["primitives"]):
        mat = doc["materials"][prim["material"]]["name"]
        verts = read(doc, blob, prim["attributes"]["POSITION"], "<3f")
        normals = read(doc, blob, prim["attributes"]["NORMAL"], "<3f")
        wide = doc["accessors"][prim["indices"]]["componentType"] == 5125
        ids = [i for (i,) in read(doc, blob, prim["indices"], "<I" if wide else "<H")]
        for pair in zip(*[iter(ids)] * 6):
            quad = {tuple(round(c, 5) for c in verts[i]) for i in pair}
            lows, highs = [min(v[a] for v in quad) for a in range(3)], [max(v[a] for v in quad) for a in range(3)]
            flat = [a for a in range(3) if lows[a] == highs[a]]
            mid = [sum(v[a] for v in quad) / 4 for a in range(3)]
            if len(quad) == 4 and len(flat) == 1 and all(any(max(abs(w[a] + v[a] - 2 * mid[a]) for a in range(3)) < 2e-5 for w in quad) for v in quad):
                axis = flat[0]
                one, two = (axis + 1) % 3, (axis + 2) % 3
                found.append((axis, normals[pair[0]][axis] > 0, lows[axis], [lows[one], lows[two]], [highs[one], highs[two]], mat))
    return found


def flush_faces(path):
    parts = faces(path)
    return [(a, b) for n, a in enumerate(parts) for b in parts[n + 1:]
            if a[:2] == b[:2] and abs(a[2] - b[2]) < FLUSH_TOL
            and all(min(a[4][k], b[4][k]) - max(a[3][k], b[3][k]) > 0 for k in range(2))
            and (min(a[4][0], b[4][0]) - max(a[3][0], b[3][0])) * (min(a[4][1], b[4][1]) - max(a[3][1], b[3][1])) > FLUSH_AREA]


def test_no_two_boxes_share_an_outer_face():
    flush = {p.stem: flush_faces(p) for p in sorted(COMMITTED.glob("*.glb"))}
    flush = {name: pairs for name, pairs in flush.items() if pairs}
    assert not flush, "boxes share an outer face and z-fight (black patches, flicker): inset the smaller part a few mm in make_furniture.py so no outer face is shared: " + ", ".join(
        f"{name} ({len(pairs)} shared faces)" for name, pairs in flush.items())


@pytest.mark.parametrize("name, material, height, want", [("king_bed", "White", 0.55, (1.93, 2.02)), ("armchair", "fabric", 0.451, (0.489, 0.540))])
def test_mattress_and_seat_cushion_tops_keep_their_real_size(name, material, height, want):
    tops = [(f[4][1] - f[3][1], f[4][0] - f[3][0]) for f in faces(COMMITTED / f"{name}.glb") if f[:2] == (1, True) and f[5] == material and abs(f[2] - height) < 0.005]
    assert any(got == pytest.approx(want, abs=0.005) for got in tops), f"the {name} top at y {height} is {tops}, should be {want} wide by deep: fix {name} in make_furniture.py"


def back_pokes(path):
    parts = [f for f in faces(path) if f[0] == 2 and not f[1]]
    panel = max(parts, key=lambda f: (f[4][0] - f[3][0]) * (f[4][1] - f[3][1]), default=None)
    low, high = bounds(path)
    if panel is None or (panel[4][0] - panel[3][0]) * (panel[4][1] - panel[3][1]) < 0.9 * (high[0] - low[0]) * (high[1] - low[1]) or panel[2] - low[2] > 0.01:
        return []
    return [f for f in parts if f[2] < panel[2] - 1e-4]


def test_no_part_pokes_past_a_back_panel():
    pokes = {p.stem: back_pokes(p) for p in sorted(COMMITTED.glob("*.glb"))}
    pokes = {name: found for name, found in pokes.items() if found}
    assert not pokes, "a part reaches past the back panel and shows as bright lines: keep the back panel full size and inset the parts in front of it in make_furniture.py: " + ", ".join(
        f"{name} ({len(found)} faces)" for name, found in pokes.items())
