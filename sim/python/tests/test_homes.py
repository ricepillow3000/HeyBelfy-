import hashlib
import itertools
import json
import math

import numpy as np
import pytest

import belfy_env as E
import homes

SIZES = {"bed": (1.05, 2.09), "nightstand": (0.40, 0.48), "desk": (1.05, 0.50), "chair": (0.62, 0.60), "bookshelf": (0.80, 0.28),
         "dresser": (1.60, 0.48), "pc_tower": (0.23, 0.45), "figure_shelf": (0.40, 0.28)}
SEEDS = [*list(homes.EXAM)[:15], *list(homes.VALID)[:5]]
LEVELS = range(homes.LEVELS + 1)
BEDROOM_LEVELS = range(homes.BEDROOM + 1)
GUEST = {"bed", "nightstand", "dresser", "bookshelf"}
TOP_LEVELS = (homes.BEDROOM, homes.GUEST)
BEDROOM_FIXTURE_HASH = "ac6014994ca0cca7f94936731d88d4d02e41c9cb3e5c26357a6666a63e20e457"
DOOR_SEEDS = [*range(200), *list(homes.EXAM)[:25], *list(homes.VALID)[:25]]
PIECE_HEIGHTS = {"bed": 1.00, "nightstand": 0.55, "desk": 0.75, "chair": 1.29, "bookshelf": 2.02, "dresser": 0.78, "pc_tower": 0.466, "figure_shelf": 2.02}
ITEM_HEIGHTS = {"books": 0.229, "figures": 0.24, "monitor": 0.496, "keyboard": 0.0235, "lamp": 0.50}


def _same(a, b):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, str):
        return a == b
    return np.shape(a) == np.shape(b) and bool(np.allclose(a, b, rtol=0, atol=1e-9))


def _pieces(home):
    return {p["type"]: p for p in home["furniture"]}


def _on_wall(home, piece):
    w, h = home["size"]
    x0, y0, x1, y1 = piece["rect"]
    edge = {"S": y0, "N": h - y1, "W": x0, "E": w - x1}[piece["wall"]]
    return abs(edge) < 1e-9


def _touch(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    return (abs(dx) < 1e-9 and dy < -1e-9) or (abs(dy) < 1e-9 and dx < -1e-9)


def _two_rooms(lo=1.0, hi=1.75):
    return {"seed": 0, "level": 0, "size": [6.0, 4.0], "rooms": [[0.0, 0.0, 3.0, 4.0], [3.0, 0.0, 6.0, 4.0]],
            "walls": [[2.95, 0.0, 3.05, lo], [2.95, hi, 3.05, 4.0]], "doors": [[2.95, lo, 3.05, hi]],
            "furniture": [], "decor": [], "start": [1.0, 2.0], "nest": [5.0, 2.0]}


def test_each_level_keeps_every_piece_of_the_level_before():
    for seed in range(20):
        rooms = [homes.make_home(seed, level) for level in BEDROOM_LEVELS]
        for before, after in itertools.pairwise(rooms):
            added = len(after["furniture"]) - len(before["furniture"])
            assert after["furniture"][:len(before["furniture"])] == before["furniture"], seed
            assert 1 <= added <= 2, (seed, after["level"])
            assert all(after[k] == before[k] for k in ("size", "start", "nest")), seed


def test_every_level_has_a_clear_path_to_the_nest():
    for seed in SEEDS:
        for level in LEVELS:
            assert homes.problems(homes.make_home(seed, level)) == [], (seed, level)


def test_pieces_use_real_sizes_and_sit_against_walls():
    for seed in SEEDS:
        home = homes.make_home(seed, 5)
        pieces = _pieces(home)
        assert len(pieces) == len(SIZES)
        for name, piece in pieces.items():
            x0, y0, x1, y1 = piece["rect"]
            assert np.allclose(sorted((x1 - x0, y1 - y0)), sorted(SIZES[name]), atol=1e-9), (seed, name)
            if name != "chair":
                assert _on_wall(home, piece), (seed, name)
        bed, desk, chair = pieces["bed"], pieces["desk"], pieces["chair"]
        assert desk["wall"] != bed["wall"]
        assert pieces["nightstand"]["wall"] == bed["wall"] and _touch(pieces["nightstand"]["rect"], bed["rect"])
        assert pieces["pc_tower"]["wall"] == desk["wall"] and _touch(pieces["pc_tower"]["rect"], desk["rect"])
        assert chair["wall"] == desk["wall"] and _touch(chair["rect"], desk["rect"])
        along = 0 if desk["wall"] in "NS" else 1
        centers = [p["rect"][along] + p["rect"][along + 2] for p in (chair, desk)]
        assert abs(centers[0] - centers[1]) <= 0.01 + 1e-9, seed


def test_level_0_is_empty_and_level_5_is_fully_furnished():
    for seed in range(10):
        empty, full = homes.make_home(seed, 0), homes.make_home(seed, 5)
        assert empty["furniture"] == [] and empty["decor"] == []
        assert homes.boxes(empty).shape == (0, 4)
        assert {p["type"] for p in full["furniture"]} == set(SIZES)
        assert {d["type"] for d in full["decor"]} == {"books", "figures", "monitor", "keyboard", "lamp", "poster", "rug"}
        assert homes.boxes(full).shape == (len(full["furniture"]) - 2, 4)
        assert not any(np.allclose(row, d["rect"]) for row in homes.boxes(full) for d in full["decor"] if "rect" in d)


def test_a_narrow_door_is_a_problem_and_the_margin_matters():
    home = _two_rooms()
    assert any("door" in p for p in homes.problems(home, margin=0.2))
    assert homes.problems(home, margin=0.1) == []


def test_a_room_with_no_door_is_a_problem():
    home = _two_rooms(1.0, 1.9)
    home["walls"].append(home["doors"][0])
    assert any("unreachable" in p for p in homes.problems(home))


def test_a_box_in_a_doorway_is_a_problem():
    home = _two_rooms(1.0, 1.9)
    home["furniture"].append({"type": "box", "rect": [2.9, 1.3, 3.1, 1.5], "wall": "N", "level": 1, "height": 1.0})
    assert any("doorway" in p for p in homes.problems(home))


def test_a_piece_that_seals_off_floor_is_a_problem():
    home = homes.make_home(1000, 5)
    x, y = home["nest"]
    home["walls"] += [[x - 0.5, y - 0.5, x + 0.5, y - 0.4], [x - 0.5, y + 0.4, x + 0.5, y + 0.5],
                      [x - 0.5, y - 0.4, x - 0.4, y + 0.4], [x + 0.4, y - 0.4, x + 0.5, y + 0.4]]
    assert any("unreachable" in p for p in homes.problems(home))


def test_same_seed_same_home_on_every_pc():
    homes._room.cache_clear()
    committed = json.loads(homes.OUT.read_text(encoding="utf-8"))
    assert _same(homes.fixtures(), committed)
    assert [(h["seed"], h["level"]) for h in committed["homes"]] == list(itertools.product(homes.FIXTURE_SEEDS, LEVELS))
    first = homes.make_home(7, 5)
    homes._room.cache_clear()
    assert homes.make_home(7, 5) == first


def test_a_home_is_a_copy_nobody_else_can_change():
    fresh = [json.dumps(homes.make_home(1000, level)) for level in (0, 5)]
    mine = homes.make_home(1000, 5)
    mine["walls"].append([0.0, 0.0, 1.0, 1.0])
    mine["furniture"][0]["rect"][0] += 1
    assert [json.dumps(homes.make_home(1000, level)) for level in (0, 5)] == fresh


class _Edge:
    def __init__(self, pick):
        self.pick = pick

    def integers(self, lo, hi):
        return self.pick(lo, hi)


def test_train_seed_stays_clear_of_exam_and_validation_at_both_ends():
    held_out = {*homes.EXAM, *homes.VALID}
    for pick in (lambda lo, hi: lo, lambda lo, hi: hi - 1):
        seed = homes.train_seed(_Edge(pick))
        assert seed not in held_out and seed >= homes.FIRST_TRAIN_SEED


def test_training_rooms_never_equal_exam_or_validation_rooms():
    rng = np.random.default_rng(0)
    exam = [homes.boxes(homes.make_home(s, 5)) for s in [*list(homes.EXAM)[:25], *list(homes.VALID)[:25]]]
    for _ in range(20):
        mine = homes.boxes(homes.make_home(homes.train_seed(rng), 5))
        assert not any(b.shape == mine.shape and np.allclose(b, mine) for b in exam)


def test_a_sealed_pocket_is_a_problem_even_when_the_nest_is_reachable():
    home = _two_rooms(1.0, 1.9)
    home["rooms"], home["size"], home["doors"], home["walls"] = [[0.0, 0.0, 4.0, 4.0]], [4.0, 4.0], [], [[0.0, 0.8, 0.9, 0.9], [0.8, 0.0, 0.9, 0.9]]
    home["start"], home["nest"] = [2.0, 2.0], [3.0, 3.0]
    found = homes.problems(home)
    assert len(found) == 1 and "spots of floor are unreachable" in found[0]


def test_a_room_filled_by_one_box_is_a_problem():
    home = _two_rooms(1.0, 1.9)
    home["furniture"].append({"type": "box", "rect": [3.05, 0.0, 6.0, 4.0], "wall": "E", "level": 1, "height": 1.0})
    assert any("room 1 has no reachable floor" in p for p in homes.problems(home))


def test_decor_sits_on_the_right_piece_and_posters_miss_tall_walls():
    on = {"books": "bookshelf", "figures": "figure_shelf", "monitor": "desk", "keyboard": "desk", "lamp": "nightstand"}
    for seed in SEEDS:
        home = homes.make_home(seed, 5)
        seen = {d["type"] for d in home["decor"] if "on" in d}
        assert seen == set(on), seed
        for d in home["decor"]:
            if "on" in d:
                assert home["furniture"][d["on"]]["type"] == on[d["type"]], (seed, d["type"])
        tall = {p["wall"] for p in home["furniture"] if p["type"] in ("bookshelf", "figure_shelf")}
        posters = [d["wall"] for d in home["decor"] if d["type"] == "poster"]
        assert len(posters) == 2 and not tall & set(posters), seed


def test_unknown_level_is_refused():
    for level in (-1, 9):
        with pytest.raises(ValueError, match="0 to 8"):
            homes.make_home(1, level)


def _gap(a, b):
    return float(np.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0)))


def _has_a_clear_door_spot(home):
    w, h = home["size"]
    spots = [[w, s / 100, w + 0.1, s / 100 + 0.9] for s in range(25, round(h * 100) - 115 + 1, 5)]
    spots += [[s / 100, h, s / 100 + 0.9, h + 0.1] for s in range(25, round(w * 100) - 115 + 1, 5)]
    points = [[*d["at"], *d["at"]] for d in home["decor"] if d["type"] == "poster"] + [[*home["nest"], *home["nest"]]]
    return any(all(_gap(r, spot) >= 0.3 - 1e-9 for r in [*(p["rect"] for p in home["furniture"]), *points]) for spot in spots)


def test_the_bedroom_keeps_a_door_spot_clear():
    for seed, level in itertools.product(DOOR_SEEDS, TOP_LEVELS):
        assert _has_a_clear_door_spot(homes.make_home(seed, level)), (seed, level)


def test_levels_0_to_5_stay_as_they_are_now():
    bedrooms = [homes.make_home(s, level) for s in homes.FIXTURE_SEEDS for level in range(6)]
    assert hashlib.sha256(json.dumps(bedrooms, separators=(",", ":"), sort_keys=True).encode()).hexdigest() == BEDROOM_FIXTURE_HASH


def _boxed(home, piece):
    return any(np.allclose(row, piece["rect"]) for row in homes.boxes(home))


def _wall_and_along(home):
    w, h = home["size"]
    x, y = home["nest"]
    near = [(wall, along) for wall, dist, along in (("S", y, x), ("N", h - y, x), ("W", x, y), ("E", w - x, y)) if abs(dist - homes.DOCK_INSET / 100) < 1e-9]
    assert len(near) == 1
    return near[0]


def _dock_area(home, wall, along):
    w, h = home["size"]
    return {"S": [along - 0.5, 0, along + 0.5, 1.2], "N": [along - 0.5, h - 1.2, along + 0.5, h],
            "W": [0, along - 0.5, 1.2, along + 0.5], "E": [w - 1.2, along - 0.5, w, along + 0.5]}[wall]


def test_the_flight_band_is_defined_once():
    assert (homes.HOLD_HEIGHT, homes.MARGIN, homes.SOLID_TOP) == (1.25, 0.10, 0.85)
    assert (homes.BEDROOM, homes.GUEST, homes.HALL, homes.BOTH, homes.LEVELS) == (5, 6, 7, 8, 8)
    assert homes.MIN_DETOUR == 1.05
    assert json.loads(homes.OUT.read_text(encoding="utf-8"))["hold_height"] == 1.25


def test_every_piece_and_every_item_on_a_piece_has_its_height():
    for seed in SEEDS:
        home = homes.make_home(seed, 5)
        assert {p["type"]: p["height"] for p in home["furniture"]} == PIECE_HEIGHTS, seed
        assert {d["type"]: d["height"] for d in home["decor"] if "on" in d} == ITEM_HEIGHTS, seed
        assert not any("height" in d for d in home["decor"] if "on" not in d), seed


def test_only_solid_pieces_are_boxes():
    for seed in SEEDS:
        low, full = homes.make_home(seed, 4), homes.make_home(seed, 5)
        in_low, in_full = ({p["type"] for p in h["furniture"] if _boxed(h, p)} for h in (low, full))
        assert in_low == {"bed", "chair", "bookshelf"}, seed
        assert in_full == {"bed", "chair", "bookshelf", "figure_shelf", "desk", "nightstand"}, seed
        for level in BEDROOM_LEVELS[1:]:
            before, after = (homes.boxes(homes.make_home(seed, n)).tolist() for n in (level - 1, level))
            assert all(b in after for b in before), (seed, level)


def test_a_keyboard_alone_never_makes_the_desk_solid():
    desk = {"type": "desk", "rect": [0.0, 0.0, 1.0, 0.5], "wall": "S", "level": 2, "height": 0.75}
    keyboard = {"type": "keyboard", "level": 5, "on": 0, "height": 0.0235}
    monitor = {"type": "monitor", "level": 5, "on": 0, "height": 0.496}
    home = {"walls": [], "furniture": [desk], "decor": [keyboard]}
    assert homes.boxes(home).shape == (0, 4)
    assert homes.boxes({**home, "decor": [keyboard, monitor]}).shape == (1, 4)


def test_the_dock_sits_where_a_real_dock_goes():
    for seed, level in itertools.product(DOOR_SEEDS, TOP_LEVELS):
        home = homes.make_home(seed, level)
        wall, along = _wall_and_along(home)
        long = home["size"][0] if wall in "NS" else home["size"][1]
        assert abs(along * 20 - round(along * 20)) < 1e-9 and 0.5 - 1e-9 <= along <= long - 0.5 + 1e-9, seed
        x0, y0, x1, y1 = _dock_area(home, wall, along)
        for p in home["furniture"]:
            a = p["rect"]
            assert not (min(a[2], x1) - max(a[0], x0) > 1e-9 and min(a[3], y1) - max(a[1], y0) > 1e-9), (seed, p["type"])
            assert E.BlankRoomEnv._gap(a, home["start"]) >= E.BOX_CLEARANCE and E.BlankRoomEnv._gap(a, home["nest"]) >= E.BOX_CLEARANCE, seed
        assert np.hypot(*(np.array(home["start"]) - home["nest"])) >= 1.5 - 1e-9, seed


def test_the_dock_picks_the_spot_closest_to_furniture_and_skips_the_door():
    island = [{"rect": [1.7, 1.7, 2.3, 2.3]}]
    y = 3.7
    assert homes._dock(island, 400, 400, [9999, 9999, 9999, 9999]) == [1.7, y]
    assert homes._dock(island, 400, 400, [150, 350, 190, 450]) == [1.95, y]
    assert homes._dock([{"rect": [0.0, 0.0, 4.0, 4.0]}], 400, 400, [9999, 9999, 9999, 9999]) is None


def test_every_bedroom_is_clear_for_her_real_0_30_body(monkeypatch):
    made = [homes.make_home(seed, level) for seed in DOOR_SEEDS for level in LEVELS]
    monkeypatch.setattr(E, "RADIUS", 0.30)
    bad = [(h["seed"], h["level"]) for h in made if homes.problems(h)]
    assert bad == [], (len(bad), bad[:10])


def test_homes_do_not_change_when_her_body_grows(monkeypatch):
    seeds = [*homes.FIXTURE_SEEDS, *range(10000, 10100)]
    small = [homes.make_home(seed, level) for seed in seeds for level in LEVELS]
    monkeypatch.setattr(E, "RADIUS", 0.30)
    homes._room.cache_clear()
    try:
        big = [homes.make_home(seed, level) for seed in seeds for level in LEVELS]
    finally:
        homes._room.cache_clear()
    assert big == small
    assert [h["seed"] for h in big if homes.problems(h)] == []


def test_pieces_keep_a_30_inch_walkway_or_touch():
    tucked = ({"chair", "desk"}, {"chair", "pc_tower"})
    for seed, level in itertools.product(DOOR_SEEDS, TOP_LEVELS):
        home = homes.make_home(seed, level)
        w, h = home["size"]
        pieces = home["furniture"]
        for i, p in enumerate(pieces):
            x0, y0, x1, y1 = p["rect"]
            sides = {"W": x0, "E": w - x1, "S": y0, "N": h - y1}
            for wall, gap in sides.items():
                assert wall == p["wall"] or gap < 1e-9 or gap >= 0.76 - 1e-9, (seed, p["type"], wall, gap)
            for q in pieces[:i]:
                gap = _gap(p["rect"], q["rect"])
                assert {p["type"], q["type"]} in tucked or gap < 1e-9 or gap >= 0.76 - 1e-9, (seed, p["type"], q["type"], gap)


def test_a_home_that_always_has_problems_is_never_handed_out(monkeypatch):
    try:
        for level in (*TOP_LEVELS, homes.HALL, homes.BOTH):
            monkeypatch.setattr(homes, "problems", lambda home, level=level: ["sealed"] if home["level"] == level else [])
            homes._room.cache_clear()
            with pytest.raises(RuntimeError):
                homes.make_home(777_777, level)
    finally:
        homes._room.cache_clear()


def test_items_side_by_side_on_a_desk_do_not_add_up():
    desk = {"type": "desk", "rect": [0.0, 0.0, 1.0, 0.5], "wall": "S", "level": 2, "height": 0.75}
    items = [{"type": "a", "level": 5, "on": 0, "height": 0.05}, {"type": "b", "level": 5, "on": 0, "height": 0.09}]
    assert homes.boxes({"walls": [], "furniture": [desk], "decor": items}).shape == (0, 4)


def test_the_guest_room_has_only_mastered_pieces_at_level_6():
    for seed in SEEDS:
        home = homes.make_home(seed, 6)
        assert home["level"] == 6 and len(home["rooms"]) == 1
        assert {p["type"] for p in home["furniture"]} == GUEST, seed
        for p in home["furniture"]:
            x0, y0, x1, y1 = p["rect"]
            assert np.allclose(sorted((x1 - x0, y1 - y0)), sorted(SIZES[p["type"]]), atol=1e-9), (seed, p["type"])
            assert p["height"] == PIECE_HEIGHTS[p["type"]] and p["level"] == 6, (seed, p["type"])
        assert {d["type"] for d in home["decor"]} == {"rug", "poster", "books", "lamp"}, seed
        assert all(d["level"] == 6 for d in home["decor"]), seed
        for d in home["decor"]:
            if "on" in d:
                assert d["height"] == ITEM_HEIGHTS[d["type"]]
                assert home["furniture"][d["on"]]["type"] == {"books": "bookshelf", "lamp": "nightstand"}[d["type"]], seed
        assert homes.make_home(seed, 5)["furniture"] != home["furniture"], seed


def test_the_hallway_stub_meets_irc_r311_widths_and_hangs_off_the_bedroom_door():
    for seed in SEEDS:
        bedroom, hall = homes.make_home(seed, 5), homes.make_home(seed, homes.HALL)
        assert all(hall[k] == bedroom[k] for k in ("furniture", "decor", "nest")), seed
        door = [v / 100 for v in homes._room(seed, homes.BEDROOM)[1]]
        assert hall["doors"] == [door] and hall["walls"], seed
        assert not any(homes._overlap(door, wall) for wall in hall["walls"]), seed
        assert len(hall["rooms"]) == 2, seed
        room, stub = hall["rooms"]
        assert room == bedroom["rooms"][0] and min(stub[2] - stub[0], stub[3] - stub[1]) >= 0.914, seed
        assert max(door[2] - door[0], door[3] - door[1]) >= 0.813, seed
        assert homes._inside(stub, hall["start"]) and homes._inside(room, hall["nest"]), seed
        flat = door[2] - door[0] > door[3] - door[1]
        assert flat == (stub[2] - stub[0] > stub[3] - stub[1]), seed
        edge, span = ((stub[1] - door[3], stub[0] <= door[0] and door[2] <= stub[2]) if flat
                      else (stub[0] - door[2], stub[1] <= door[1] and door[3] <= stub[3]))
        assert abs(edge) < 1e-9 and span, seed
        i = 0 if flat else 1
        assert abs(max(stub[2] - stub[0], stub[3] - stub[1]) - 2.0) < 1e-9, seed
        middle = (stub[i] + stub[i + 2]) / 2 - (door[i] + door[i + 2]) / 2
        assert abs(middle) < 1e-9 or abs(stub[i]) < 1e-9 or abs(stub[i + 2] - room[i + 2]) < 1e-9, seed
        mid = (stub[1 - i] + stub[3 - i]) / 2
        ends = [(stub[i] + 0.5, mid), (stub[i + 2] - 0.5, mid)] if flat else [(mid, stub[i] + 0.5), (mid, stub[i + 2] - 0.5)]
        assert np.allclose(hall["start"], max(ends, key=lambda p: math.dist(p, hall["nest"])), atol=1e-9, rtol=0), seed
        covers = [[r[0] - 1e-9, r[1] - 1e-9, r[2] + 1e-9, r[3] + 1e-9] for r in (*hall["rooms"], *hall["doors"], *hall["walls"])]
        gx, gy = (list(axis) for axis in E._axes(tuple(hall["size"])))
        assert all(any(homes._inside(r, (x, y)) for r in covers) for x in gx for y in gy), seed


def test_every_seed_gets_a_bedroom_at_every_level():
    stuck = []
    for seed in [*range(200), *homes.EXAM, *homes.VALID]:
        try:
            for level in LEVELS:
                homes.make_home(seed, level)
        except RuntimeError:
            stuck.append(seed)
    assert stuck == [], (len(stuck), stuck[:20])


def _across(seed):
    hall, both = homes.make_home(seed, homes.HALL), homes.make_home(seed, homes.BOTH)
    stub, door, room = hall["rooms"][1], both["doors"][-1], both["rooms"][-1]
    i = 0 if homes._flat(door) else 1
    return hall, both, stub, door, room, i


def test_the_guest_room_across_the_hallway_keeps_all_of_level_7():
    for seed in SEEDS:
        hall, both = homes.make_home(seed, homes.HALL), homes.make_home(seed, homes.BOTH)
        assert both["level"] == 8 and both["nest"] == hall["nest"], seed
        for k in ("furniture", "decor", "rooms", "walls", "doors"):
            assert both[k][:len(hall[k])] == hall[k] and len(both[k]) > len(hall[k]), (seed, k)
        old = [0.0, 0.0, *hall["size"]]
        assert all(b >= a for a, b in zip(hall["size"], both["size"])), seed
        added = [*both["rooms"][2:], *both["walls"][len(hall["walls"]):], *both["doors"][1:], *(p["rect"] for p in both["furniture"][len(hall["furniture"]):])]
        assert not any(homes._overlap(r, old) for r in added), seed


def test_the_guest_across_the_hallway_has_only_mastered_pieces_turned_with_it():
    for seed in SEEDS:
        hall, both, _, _, room, _ = _across(seed)
        mine = both["furniture"][len(hall["furniture"]):]
        assert {p["type"] for p in mine} == GUEST and len(mine) == len(GUEST), seed
        for p in mine:
            x0, y0, x1, y1 = p["rect"]
            assert np.allclose(sorted((x1 - x0, y1 - y0)), sorted(SIZES[p["type"]]), atol=1e-9), (seed, p["type"])
            assert p["height"] == PIECE_HEIGHTS[p["type"]] and p["level"] == 8, (seed, p["type"])
            edge = {"S": y0 - room[1], "N": room[3] - y1, "W": x0 - room[0], "E": room[2] - x1}[p["wall"]]
            assert abs(edge) < 1e-9 and room[0] - 1e-9 <= x0 and x1 <= room[2] + 1e-9 and room[1] - 1e-9 <= y0 and y1 <= room[3] + 1e-9, (seed, p["type"])
        decor = both["decor"][len(hall["decor"]):]
        assert {d["type"] for d in decor} == {"rug", "poster", "books", "lamp"} and all(d["level"] == 8 for d in decor), seed
        for d in decor:
            if "on" in d:
                assert d["height"] == ITEM_HEIGHTS[d["type"]]
                assert both["furniture"][d["on"]] in mine
                assert both["furniture"][d["on"]]["type"] == {"books": "bookshelf", "lamp": "nightstand"}[d["type"]], seed
            if d["type"] == "poster":
                x, y = d["at"]
                edge = {"S": y - room[1], "N": room[3] - y, "W": x - room[0], "E": room[2] - x}[d["wall"]]
                assert abs(edge) < 1e-9 and homes._inside(room, d["at"]), seed


def test_the_guest_door_sits_in_a_new_band_that_closes_the_rest_of_the_space():
    for seed in [*SEEDS, *range(30)]:
        _, both, stub, door, room, i = _across(seed)
        j = 1 - i
        assert max(door[2] - door[0], door[3] - door[1]) >= 0.813 and abs(min(door[2] - door[0], door[3] - door[1]) - 0.1) < 1e-9, seed
        assert not any(homes._overlap(door, wall) for wall in both["walls"]), seed
        assert stub[i] - 1e-9 <= door[i] and door[i + 2] <= stub[i + 2] + 1e-9, seed
        assert abs(door[j] - stub[j + 2]) < 1e-9 and abs(room[j] - door[j + 2]) < 1e-9, seed
        assert homes._inside(room, both["start"]) and homes._inside(both["rooms"][0], both["nest"]), seed
        covers = [[r[0] - 1e-9, r[1] - 1e-9, r[2] + 1e-9, r[3] + 1e-9] for r in (*both["rooms"], *both["doors"], *both["walls"])]
        gx, gy = (list(axis) for axis in E._axes(tuple(both["size"])))
        assert all(any(homes._inside(r, (x, y)) for r in covers) for x in gx for y in gy), seed


def _hallway_home(bedroom_door, guest_door, east):
    if east:
        return {"rooms": [[0.0, 0.0, 3.0, 3.0], [3.1, 0.5, 4.05, 2.5], [4.15, 0.0, 7.0, 3.0]], "doors": [bedroom_door, guest_door]}
    return {"rooms": [[0.0, 0.0, 3.0, 3.0], [0.5, 3.1, 2.5, 4.05], [0.0, 4.15, 3.0, 7.0]], "doors": [bedroom_door, guest_door]}


def test_the_template_is_the_side_the_bedroom_door_is_on_as_she_leaves_the_guest_door():
    north_door = [1.0, 3.0, 1.9, 3.1]
    assert homes.template(_hallway_home(north_door, [0.6, 4.05, 1.5, 4.15], False)) == "L"
    assert homes.template(_hallway_home(north_door, [1.5, 4.05, 2.4, 4.15], False)) == "R"
    assert homes.template(_hallway_home(north_door, [1.0, 4.05, 1.9, 4.15], False)) == "S"
    east_door = [3.0, 1.0, 3.1, 1.9]
    assert homes.template(_hallway_home(east_door, [4.05, 0.6, 4.15, 1.5], True)) == "R"
    assert homes.template(_hallway_home(east_door, [4.05, 1.5, 4.15, 2.4], True)) == "L"
    assert homes.template(_hallway_home(east_door, [4.05, 1.0, 4.15, 1.9], True)) == "S"


def test_the_template_matches_the_side_the_bedroom_door_is_on():
    for seed in [*range(10000, 10040), *list(homes.EXAM)[:20]]:
        home = homes.make_home(seed, homes.BOTH)
        bed, guest, stub = home["doors"][0], home["doors"][-1], home["rooms"][1]
        g, b, k = ((round((r[0] + r[2]) * 50), round((r[1] + r[3]) * 50)) for r in (guest, bed, stub))
        flat = homes._flat(stub)
        face = (0, 1 if k[1] > g[1] else -1) if flat else (1 if k[0] > g[0] else -1, 0)
        off = (b[0] - g[0], 0) if flat else (0, b[1] - g[1])
        cross = face[0] * off[1] - face[1] * off[0]
        assert homes.template(home) == ("R" if cross < 0 else "L" if cross > 0 else "S"), seed


def test_the_exam_always_gets_the_right_side_and_everyone_else_the_left_or_straight():
    assert {homes.template(homes.make_home(seed, homes.BOTH)) for seed in homes.EXAM} == {"R"}
    assert {homes.template(homes.make_home(seed, homes.BOTH)) for seed in [*range(200), *homes.VALID, *range(10000, 10200)]} <= {"L", "S"}


def test_every_training_guest_across_the_hallway_is_different_clear_and_turned_both_ways():
    seeds = range(10000, 10200)
    made = [homes.make_home(seed, homes.BOTH) for seed in seeds]
    assert len({json.dumps(h, sort_keys=True) for h in made}) == 200
    assert [h["seed"] for h in made if homes.problems(h)] == []
    assert {"north" if homes._flat(homes._room(seed, homes.BOTH)[1]) else "east" for seed in seeds} == {"north", "east"}


def test_the_door_matters_habitat_walking_is_at_least_1_05_times_the_straight_line():
    for seed in range(10000, 10030):
        home = homes.make_home(seed, homes.BOTH)
        walk, spots = E.path_distance_map(home["nest"], homes.boxes(home), tuple(home["size"]))
        near = np.unravel_index(np.argmin(np.hypot(*(spots - home["start"]).transpose(2, 0, 1))), walk.shape)
        assert walk[near] >= 1.05 * math.dist(home["start"], home["nest"]), seed
