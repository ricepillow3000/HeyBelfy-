import functools
import json
import math
import pathlib

import numpy as np
import pytest

import lidar
import real_home as R

PLANS = R.plans()
GALLERY = "site85_10aa8e7b"
HOUSEHOLD = {"fridge": (0.91, 0.74, 1.78, 0), "stove": (0.76, 0.66, 0.91, 0), "range_hood": (0.76, 0.5, 0.6, 1.6), "wall_cabinet": (1.8, 0.33, 0.76, 1.37),
             "dining_table": (1.4, 0.8, 0.74, 0), "dining_chair": (0.45, 0.51, 0.95, 0), "hanging_lamp": (0.45, 0.45, 0.3, 1.49), "fish_tank": (1.22, 0.46, 1.28, 0),
             "house_plant": (0.5, 0.5, 1.5, 0), "washing_machine": (0.69, 0.8, 0.98, 0), "drying_rack": (1.73, 0.57, 1.03, 0), "coat_stand": (0.5, 0.5, 1.75, 0),
             "towel_rail": (0.654, 0.076, 0.06, 1.189)}
FREE_STANDING = ("coffee_table", "armchair", "chair", "dining_table", "dining_chair", "hanging_lamp")


@functools.cache
def _built(plan):
    return R.build(plan)


@pytest.fixture(scope="module", params=PLANS, ids=[p.stem for p in PLANS])
def built(request):
    return _built(request.param)


def test_there_are_two_real_homes_with_their_credit_line():
    assert len(PLANS) >= 2, "keep the gallery home and the reuse home in sim/data/real_homes"
    for p in PLANS:
        data = json.loads(p.read_text(encoding="utf-8"))
        assert "CC BY 4.0" in data["CREDITS"] and "https://zenodo.org/records/7788422" in data["CREDITS"]
        assert data["rows"] and all(r["geometry"].startswith(("POLYGON", "MULTIPOLYGON")) for r in data["rows"])


def test_every_automatic_check_passes(built):
    failed = [f"{name}: {got}" for name, got, ok in R.checks(*built) if not ok]
    assert not failed, failed


def test_the_godot_house_in_fixtures_is_what_the_tool_makes_now(built):
    house = built[0]
    on_disk = json.loads(R.godot_fixture(R.PLANS / f"{house['name']}.json").read_text(encoding="utf-8"))
    assert on_disk == json.loads(json.dumps(house)), "rerun python real_home.py"


def test_placed_pieces_are_real_size_and_back_onto_a_wall(built):
    house, _, grid = built
    wall = ~grid["walk"]
    for p in house["furniture"]:
        got = (p["rect"][2] - p["rect"][0], p["rect"][3] - p["rect"][1])
        if p["model"] or not p.get("plan"):
            w, d, _ = R.model_size(p["type"])
            want = (w, d) if p["wall"] in "SN" else (d, w)
            assert np.allclose(got, np.multiply(want, p["scale"]), atol=1e-3), f"{p['type']} is {got}, really {want} at scale {p['scale']}"
        assert p["scale"] == 1.0 or p.get("plan"), f"only the plan's own fixtures may shrink to fit, not {p['type']}"
        if p["type"] not in FREE_STANDING and not p.get("plan"):
            assert R._strip_wall(wall, [R._cells(v) for v in p["rect"]], p["wall"]), f"{p['type']} has no wall behind it"


def test_each_room_gets_its_pieces(built):
    house = built[0]
    by_room = {}
    for p in house["furniture"]:
        by_room.setdefault(house["rooms"][p["room"]]["type"], []).append(p["type"])
    living = by_room.get("LIVING_ROOM", [])
    assert {"sofa", "coffee_table", "side_table", "shelf"} <= set(living) and {"plant", "plant_small"} & set(living), living
    assert any(d["type"] == "rug" and house["rooms"][d["room"]]["type"] == "LIVING_ROOM" for d in house["decor"])
    assert any(d["type"] == "lamp" for d in house["decor"]), "a warm lamp sits on a side table"
    beds = [house["rooms"][p["room"]]["type"] for p in house["furniture"] if p["type"] == "bed"]
    assert beds and set(beds) <= set(R.BEDROOMS)


def test_the_kitchen_the_dining_corner_the_bathroom_and_the_hall_are_full(built):
    house = built[0]
    kinds = [p["type"] for p in house["furniture"]]
    for want in ("kitchen_counter", "stove", "range_hood", "fridge", "dining_table", "hanging_lamp", "toilet", "bathtub", "towel_rail", "drying_rack"):
        assert want in kinds, f"no {want} in {house['name']}"
    assert kinds.count("dining_chair") >= 2 and {"fish_tank", "house_plant"} & set(kinds), kinds
    placed = {(house["rooms"][p["room"]]["type"], p["type"]) for p in house["furniture"]}
    skipped = {(house["rooms"][p["room"]]["type"], p["type"]) for p in house["left_out"]}
    assert ("KITCHEN", "wall_cabinet") in placed | skipped and "washing_machine" in {k for _, k in placed | skipped}, "what does not fit is written down"


def test_household_pieces_are_the_size_of_the_real_thing(built):
    house, home, _ = built
    for p, b in zip(house["furniture"], home["furniture"]):
        if p["type"] in HOUSEHOLD:
            w, d, h, under = HOUSEHOLD[p["type"]]
            assert np.allclose(sorted((p["rect"][2] - p["rect"][0], p["rect"][3] - p["rect"][1])), sorted((w, d)), atol=0.002), p
            assert math.isclose(p["height"], h, abs_tol=0.002) and p["lift"] == under == b["underside"] and math.isclose(b["height"], under + h, abs_tol=0.002), (p, b)


def test_every_solid_piece_stops_a_distance_ray_and_belfy(built):
    house, home, _ = built
    size, boxes = tuple(home["size"]), R.homes.boxes(home)
    free, axes = R.E.free_grid(boxes, size), R.E._axes(size)
    seen = set()
    for p, b in zip(house["furniture"], home["furniture"]):
        if b["underside"] >= 1.65 or b["height"] <= R.homes.SOLID_TOP:
            continue
        x0, y0, x1, y1 = b["rect"]
        dx, dy = R.OUT_DIR[b["wall"]]
        spot = np.array([(x0 + x1) / 2 - dx * ((x1 - x0) / 2 + 0.4), (y0 + y1) / 2 - dy * ((y1 - y0) / 2 + 0.4)])
        heading = math.atan2(dy, dx)
        assert (np.abs(boxes - b["rect"]).max(1) < 1e-9).any(), f"the {b['type']} is not one of her boxes"
        assert math.isclose(lidar.lidar(spot, heading, size, [b["rect"]], 1, 6.0)[0] * 6, 0.4, abs_tol=1e-6), f"her distance ray misses the {b['type']}"
        assert lidar.lidar(spot, heading, size, boxes, 1, 6.0)[0] * 6 <= 0.4 + 1e-6
        i, j = (int(np.argmin(np.abs(a - c))) for a, c in zip(axes, ((x0 + x1) / 2, (y0 + y1) / 2)))
        assert not free[i, j], f"Belfy can fly through the {b['type']}"
        seen.add(p["type"])
    assert {"stove", "range_hood", "fridge", "dining_chair", "hanging_lamp", "towel_rail", "drying_rack"} <= seen, seen


def test_the_stove_sits_in_the_counter_under_its_hood_and_the_lamp_hangs_over_the_table(built):
    house = built[0]
    one = {p["type"]: p for p in house["furniture"]}
    for low, high in (("stove", "range_hood"), ("dining_table", "hanging_lamp")):
        a, b = one[low], one[high]
        assert a["rect"][0] - 0.01 <= b["rect"][0] and a["rect"][1] - 0.01 <= b["rect"][1] and b["rect"][2] <= a["rect"][2] + 0.01 and b["rect"][3] <= a["rect"][3] + 0.01
        assert b["lift"] > a["height"] + 0.5
    counters = [p["rect"] for p in house["furniture"] if p["type"] == "kitchen_counter"]
    assert min(R._gaps(one["stove"]["rect"], np.array(counters))) < R.STEP, "the stove stands away from the counter"


def test_someone_can_stand_in_front_of_what_they_use(built):
    house = built[0]
    floor = [p for p in house["furniture"] if not p.get("mounted")]
    for p in floor:
        if p["type"] in ("stove", "fridge", "washing_machine", "toilet"):
            dx, dy = R.OUT_DIR[p["wall"]]
            x0, y0, x1, y1 = p["rect"]
            stand = [min(x0, x0 - dx * 0.55), min(y0, y0 - dy * 0.55), max(x1, x1 - dx * 0.55), max(y1, y1 - dy * 0.55)]
            hits = [q["type"] for q in floor if q is not p and R.homes._overlap(stand, q["rect"])]
            assert not hits, f"{hits} in front of the {p['type']}"


def test_two_people_in_two_rooms_with_different_looks_and_moods(built):
    people = built[0]["people"]
    rooms = built[0]["rooms"]
    assert len(people) == 2
    assert len({p["room"] for p in people}) == 2 and len({p["look"] for p in people}) == 2 and len({p["mood"] for p in people}) == 2
    assert rooms[people[0]["room"]]["type"] == "LIVING_ROOM" and (people[0]["look"], people[0]["mood"]) == ("a", "happy")
    assert rooms[people[1]["room"]]["type"] in R.BEDROOMS and (people[1]["look"], people[1]["mood"]) == ("b", "sad")
    assert all(np.hypot(*(np.array(p["at"]) - built[0]["nest"])) >= R.BELFY_GAP for p in people)


def test_score_starts_are_spread_reachable_and_far_from_the_nest(built):
    home = built[1]
    spots = R.starts(home)
    assert len(spots) == R.SCORE_TRIPS and len({tuple(s) for s in spots}) == R.SCORE_TRIPS
    d, rep = R.flight_map(home)
    for s in spots:
        i, j = (int(round(v / (R.E.ROOM / 80))) for v in s)
        assert np.isfinite(d[i, j]) and d[i, j] >= R.E.APART


def test_the_gallery_living_room_looks_lived_in():
    house = _built(R.PLANS / f"{GALLERY}.json")[0]
    living = next(k for k, r in enumerate(house["rooms"]) if r["type"] == "LIVING_ROOM")
    kinds = [p["type"] for p in house["furniture"] if p["room"] == living]
    tops = [d["type"] for d in house["decor"] if "on" in d and house["furniture"][d["on"]]["room"] == living]
    loose = [d["type"] for d in house["decor"] if d.get("room") == living]
    assert {"armchair", "tv_stand", "bookshelf", "art"} <= set(kinds) and kinds.count("plant") + kinds.count("plant_small") >= 2, kinds
    assert {"tv", "books", "lamp"} <= set(tops) and "floor_lamp" in loose, (tops, loose)


def test_every_bed_has_a_picture_over_it_and_a_lamp_beside_it(built):
    house = built[0]
    for k in {p["room"] for p in house["furniture"] if p["type"] == "bed"}:
        kinds = [p["type"] for p in house["furniture"] if p["room"] == k]
        assert "art" in kinds and "side_table" in kinds, kinds
    assert sum(p["type"] == "side_table" for p in house["furniture"]) >= 4, "the bigger bedrooms get a lamp each side of the bed"


def test_pictures_hang_on_the_wall_above_what_they_crown(built):
    house = built[0]
    for p in house["furniture"]:
        if p["type"] in ("art", "art_tall"):
            host = house["furniture"][p["over"]]
            assert p["mounted"] and p["wall"] == host["wall"] and p["lift"] >= host["lift"] + host["height"] + 0.15
            assert p["lift"] + p["height"] <= R.CEILING - 0.2


def test_chairs_face_what_they_serve(built):
    house = built[0]
    for p in house["furniture"]:
        if p["type"] in ("chair", "armchair", "dining_chair"):
            host = house["furniture"][p["faces"]]
            dx, dy = R.OUT_DIR[p["wall"]]
            to = R._centre([R._cells(v) for v in host["rect"]]) - R._centre([R._cells(v) for v in p["rect"]])
            assert np.dot(to, (-dx, -dy)) > 0.5 * np.linalg.norm(to), f"the {p['type']} turns away from its {host['type']}"


def test_people_are_solid_for_belfy(built):
    house, home, _ = built
    free = R.E.free_grid(R.homes.boxes(home), tuple(home["size"]))
    axes = R.E._axes(tuple(home["size"]))
    for p in house["people"]:
        i, j = (int(np.argmin(np.abs(a - c))) for a, c in zip(axes, p["at"]))
        assert not free[i, j], f"Belfy can fly through the {p['mood']} person"


def _room_reach(home, grid):
    free = R.E.free_grid(R.homes.boxes(home), tuple(home["size"]))
    axes = R.E._axes(tuple(home["size"]))
    gx, gy = np.meshgrid(*axes, indexing="ij")
    reached = R.homes._flood(free, *np.unravel_index(np.argmin(np.where(free, np.hypot(gx - home["nest"][0], gy - home["nest"][1]), np.inf)), free.shape))
    out = {}
    for k, room in enumerate(grid["rooms"]):
        inside = room["mask"][np.clip((gx / R.STEP).astype(int), 0, room["mask"].shape[0] - 1), np.clip((gy / R.STEP).astype(int), 0, room["mask"].shape[1] - 1)]
        out[f"{k}:{room['type']}"] = (int((reached & inside).sum()), int((free & inside).sum()))
    return out


def test_belfy_can_fly_to_nearly_every_open_spot_of_every_room(built):
    _, home, grid = built
    low = {k: f"{r}/{f}" for k, (r, f) in _room_reach(home, grid).items() if r < 0.99 * f}
    assert not low, f"cut off from the nest: {low}"


def test_no_person_leaves_a_gap_narrower_than_belfy(built):
    _, home, _ = built
    solid = R.homes.boxes(home)
    pinches = []
    for p in (b for b in home["furniture"] if b["type"] == "person"):
        others = solid[~np.all(np.isclose(solid, p["rect"]), axis=1)]
        dx = np.maximum(0, np.maximum(others[:, 0] - p["rect"][2], p["rect"][0] - others[:, 2]))
        dy = np.maximum(0, np.maximum(others[:, 1] - p["rect"][3], p["rect"][1] - others[:, 3]))
        gap = np.hypot(dx, dy)
        pinches += [(p["rect"], [round(float(v), 3) for v in o], round(float(g), 3)) for o, g in zip(others, gap) if R.STEP <= g < 2 * R.E.RADIUS]
    assert not pinches, f"a person leaves a notch Belfy can poke into but not pass (flush is under one {R.STEP} m grid step): {pinches}"


def _pose_extent(p):
    lo, hi = R.glb_bounds(R.GODOT / "models" / f"person{'_b' if p['look'] == 'b' else ''}_{p['mood']}.glb")
    c, s = math.cos(p["turn"]), math.sin(p["turn"])
    xs, ys = zip(*[(x * c + z * s, x * s - z * c) for x in (lo[0], hi[0]) for z in (lo[2], hi[2])])
    return [p["at"][0] + min(xs), p["at"][1] + min(ys), p["at"][0] + max(xs), p["at"][1] + max(ys)], hi[1] - lo[1]


def test_each_persons_box_is_their_pose_turned_their_way(built):
    house, home, _ = built
    boxes = [b for b in home["furniture"] if b["type"] == "person"]
    assert len(boxes) == len(house["people"])
    free = R.E.free_grid(R.homes.boxes(home), tuple(home["size"]))
    axes = R.E._axes(tuple(home["size"]))
    for p, b in zip(house["people"], boxes):
        want, tall = _pose_extent(p)
        assert np.allclose(b["rect"], want, atol=0.01) and b["height"] >= tall - 1e-3, (p["mood"], b["rect"], want)
        for x, y in ((want[0], want[1]), (want[0], want[3]), (want[2], want[1]), (want[2], want[3])):
            i, j = (int(np.argmin(np.abs(a - c))) for a, c in zip(axes, (x, y)))
            assert not free[i, j], f"Belfy can fly through the {p['mood']} person's edge at {x:.2f}, {y:.2f}"


def test_people_face_their_rooms_furniture(built):
    house = built[0]
    for p in house["people"]:
        pieces = [x for x in house["furniture"] if x["room"] == p["room"] and not x.get("mounted")]
        to = np.mean([[(x["rect"][0] + x["rect"][2]) / 2, (x["rect"][1] + x["rect"][3]) / 2] for x in pieces], axis=0) - p["at"]
        face = np.array([math.sin(p["turn"]), -math.cos(p["turn"])])
        assert np.dot(face, to) > math.cos(math.radians(20)) * np.linalg.norm(to), f"the {p['mood']} person looks away from the room"


def test_no_window_is_a_sliver(built):
    slivers = [x for w in built[0]["windows"] for x in w["rects"] if max(x[2] - x[0], x[3] - x[1]) < R.WINDOW_MIN]
    assert not slivers


def test_the_plans_tub_and_toilet_are_real_height(built):
    short = [(p["type"], p["height"]) for p in built[0]["furniture"] if p["type"] in ("bathtub", "toilet") and p["height"] < 0.45]
    assert not short


def test_the_cc0_pieces_stay_under_25_mb_with_their_license():
    folder = R.GODOT / "models" / "cc0"
    assert len(list(folder.glob("*.glb"))) == 16
    assert sum(f.stat().st_size for f in folder.glob("*.glb")) < 25e6
    assert "CC0" in (folder / "LICENSE.txt").read_text(encoding="utf-8")
    assert all(pathlib.Path(R.GODOT / m.removeprefix("res://")).exists() for m in R.CATALOG.values())


def _toy_plan(rows):
    return {"name": "toy", "site": 1, "apartment": "toy", "credits": "", "ents": [
        {"kind": k, "sub": s, "rings": R._rings(g), "height": h, "elevation": 0.0} for k, s, g, h in rows]}


def test_the_shell_has_square_corners_not_stair_steps():
    grid = R.raster(_toy_plan([("area", "LIVING_ROOM", "POLYGON ((0 0, 4 0, 4 3, 0 3, 0 0))", 2.6)]))
    walk = np.argwhere(grid["walk"])
    (i0, j0), (i1, j1) = walk.min(0), walk.max(0)
    n = R._cells(R.SHELL)
    ring = np.zeros_like(grid["walk"])
    ring[i0 - n:i1 + n + 1, j0 - n:j1 + n + 1] = True
    assert (grid["shell"] == (ring & ~grid["walk"])).all(), "the wall around a square room is a square ring, corners filled"


def test_a_railing_is_low_through_the_whole_wall_thickness():
    grid = R.raster(_toy_plan([("area", "BALCONY", "POLYGON ((0 0, 4 0, 4 2, 0 2, 0 0))", 2.6),
                               ("separator", "RAILING", "POLYGON ((0 -0.05, 4 -0.05, 4 0, 0 0, 0 -0.05))", 1.0)]))
    walk = np.argwhere(grid["walk"])
    (i0, j0), (i1, _) = walk.min(0), walk.max(0)
    below = grid["shell"][i0:i1 + 1, :j0]
    assert below.any() and (grid["railing"][i0:i1 + 1, :j0] == below).all(), "every wall cell on the railing side is railing"
