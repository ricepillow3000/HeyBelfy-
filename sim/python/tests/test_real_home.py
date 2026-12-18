import json
import pathlib

import numpy as np
import pytest

import real_home as R

PLANS = R.plans()


@pytest.fixture(scope="module", params=PLANS, ids=[p.stem for p in PLANS])
def built(request):
    return R.build(request.param)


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
        w, d, _ = R.model_size(p["type"]) if p["model"] else (0, 0, 0)
        got = (p["rect"][2] - p["rect"][0], p["rect"][3] - p["rect"][1])
        if p["model"]:
            want = (w, d) if p["wall"] in "SN" else (d, w)
            assert all(-1e-3 <= g - s * p["scale"] < R.STEP + 1e-3 for g, s in zip(got, want)), f"{p['type']} is {got}, its model is {want} at scale {p['scale']}"
        assert p["scale"] == 1.0 or p.get("plan"), f"only the plan's own fixtures may shrink to fit, not {p['type']}"
        if p["type"] != "coffee_table" and not p.get("plan"):
            assert R._strip_wall(wall, [R._cells(v) for v in p["rect"]], p["wall"]), f"{p['type']} has no wall behind it"


def test_each_room_gets_its_pieces(built):
    house = built[0]
    by_room = {}
    for p in house["furniture"]:
        by_room.setdefault(house["rooms"][p["room"]]["type"], []).append(p["type"])
    living = by_room.get("LIVING_ROOM", [])
    assert {"sofa", "coffee_table", "side_table", "shelf", "plant"} <= set(living), living
    assert any(d["type"] == "rug" and house["rooms"][d["room"]]["type"] == "LIVING_ROOM" for d in house["decor"])
    assert any(d["type"] == "lamp" for d in house["decor"]), "a warm lamp sits on a side table"
    beds = [house["rooms"][p["room"]]["type"] for p in house["furniture"] if p["type"] == "bed"]
    assert beds and set(beds) <= set(R.BEDROOMS)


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


def test_the_cc0_pieces_stay_under_30_mb_with_their_license():
    folder = R.GODOT / "models" / "cc0"
    files = list(folder.glob("*.glb")) + [p for t in ("laminate_floor_02", "beige_wall_001") for p in (R.GODOT / "assets" / f"polyhaven_{t}").glob("*.jpg")]
    assert len(files) == 11
    assert sum(f.stat().st_size for f in files) < 30e6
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
