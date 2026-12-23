import copy
import functools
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


@functools.cache
def _built(seed, level):
    return homes.make_home(seed, level)


@functools.cache
def _problems(seed, level, radius):
    home = _built(seed, level)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(E, "RADIUS", radius)
        return homes.problems(home)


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


def _two_rooms(lo=1.0, hi=1.45):
    return {"seed": 0, "level": 0, "size": [6.0, 4.0], "rooms": [[0.0, 0.0, 3.0, 4.0], [3.0, 0.0, 6.0, 4.0]],
            "walls": [[2.95, 0.0, 3.05, lo], [2.95, hi, 3.05, 4.0]], "doors": [[2.95, lo, 3.05, hi]],
            "furniture": [], "decor": [], "start": [1.0, 2.0], "nest": [5.0, 2.0]}


def test_each_level_keeps_every_piece_of_the_level_before():
    for seed in range(20):
        rooms = [_built(seed, level) for level in BEDROOM_LEVELS]
        for before, after in itertools.pairwise(rooms):
            added = len(after["furniture"]) - len(before["furniture"])
            assert after["furniture"][:len(before["furniture"])] == before["furniture"], seed
            assert 1 <= added <= 2, (seed, after["level"])
            assert all(after[k] == before[k] for k in ("size", "start", "nest")), seed


def test_every_level_has_a_clear_path_to_the_nest():
    for seed in SEEDS:
        for level in LEVELS:
            assert _problems(seed, level, E.RADIUS) == [], (seed, level)


def test_pieces_use_real_sizes_and_sit_against_walls():
    for seed in SEEDS:
        home = _built(seed, 5)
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
        empty, full = _built(seed, 0), _built(seed, 5)
        assert empty["furniture"] == [] and empty["decor"] == []
        assert homes.boxes(empty).shape == (0, 4)
        assert {p["type"] for p in full["furniture"]} == set(SIZES)
        assert {d["type"] for d in full["decor"]} == {"books", "figures", "monitor", "keyboard", "lamp", "poster", "rug"}
        assert homes.boxes(full).shape == (len(full["furniture"]) - 2, 4)
        assert not any(np.allclose(row, d["rect"]) for row in homes.boxes(full) for d in full["decor"] if "rect" in d)


@pytest.mark.usefixtures("old_body")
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
    exam = [homes.boxes(_built(s, 5)) for s in [*list(homes.EXAM)[:25], *list(homes.VALID)[:25]]]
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
        home = _built(seed, 5)
        seen = {d["type"] for d in home["decor"] if "on" in d}
        assert seen == set(on), seed
        for d in home["decor"]:
            if "on" in d:
                assert home["furniture"][d["on"]]["type"] == on[d["type"]], (seed, d["type"])
        tall = {p["wall"] for p in home["furniture"] if p["type"] in ("bookshelf", "figure_shelf")}
        posters = [d["wall"] for d in home["decor"] if d["type"] == "poster"]
        assert len(posters) == 2 and not tall & set(posters), seed


def test_unknown_level_is_refused():
    for level in (-1, 12):
        with pytest.raises(ValueError, match="0 to 11"):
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
        assert _has_a_clear_door_spot(_built(seed, level)), (seed, level)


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
    assert (homes.BEDROOM, homes.GUEST, homes.HALL, homes.BOTH, homes.THIRD, homes.WING, homes.LEVELS) == (5, 6, 7, 8, 9, 10, 10)
    assert homes.MIN_DETOUR == 1.05
    committed = json.loads(homes.OUT.read_text(encoding="utf-8"))
    assert committed["hold_height"] == 1.25
    assert committed["solid_top"] == homes.SOLID_TOP


def test_the_committed_fixture_says_which_pieces_are_solid_the_way_boxes_does():
    for home in json.loads(homes.OUT.read_text(encoding="utf-8"))["homes"]:
        flags = [p["solid"] for p in home["furniture"]]
        assert all(isinstance(f, bool) for f in flags), (home["seed"], home["level"])
        rects = [p["rect"] for p in home["furniture"] if p["solid"]]
        built = homes.boxes(homes.make_home(home["seed"], home["level"]))[len(home["walls"]):]
        assert _same(rects, built.tolist()), (home["seed"], home["level"])


def test_solid_means_strictly_above_the_cut_off_with_the_tallest_item_on_top():
    top = homes.SOLID_TOP
    assert homes.solid({"furniture": [{"height": top}], "decor": []}) == [False]
    assert homes.solid({"furniture": [{"height": top}], "decor": [{"on": 0, "height": 0.01}]}) == [True]
    assert homes.solid({"furniture": [{"height": top - 0.15}], "decor": [{"on": 0, "height": 0.1}, {"on": 0, "height": 0.1}]}) == [False]


def test_every_piece_and_every_item_on_a_piece_has_its_height():
    for seed in SEEDS:
        home = _built(seed, 5)
        assert {p["type"]: p["height"] for p in home["furniture"]} == PIECE_HEIGHTS, seed
        assert {d["type"]: d["height"] for d in home["decor"] if "on" in d} == ITEM_HEIGHTS, seed
        assert not any("height" in d for d in home["decor"] if "on" not in d), seed


def test_only_solid_pieces_are_boxes():
    for seed in SEEDS:
        low, full = _built(seed, 4), _built(seed, 5)
        in_low, in_full = ({p["type"] for p in h["furniture"] if _boxed(h, p)} for h in (low, full))
        assert in_low == {"bed", "chair", "bookshelf"}, seed
        assert in_full == {"bed", "chair", "bookshelf", "figure_shelf", "desk", "nightstand"}, seed
        for level in BEDROOM_LEVELS[1:]:
            before, after = (homes.boxes(_built(seed, n)).tolist() for n in (level - 1, level))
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
        home = _built(seed, level)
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


def test_every_bedroom_is_clear_for_her_real_0_30_body():
    bad = [(seed, level) for seed in DOOR_SEEDS for level in LEVELS if _problems(seed, level, 0.30)]
    assert bad == [], (len(bad), bad[:10])


def test_homes_do_not_change_when_her_body_grows(monkeypatch):
    seeds = [*homes.FIXTURE_SEEDS, *range(10000, 10100)]
    small = [_built(seed, level) for seed in seeds for level in LEVELS]
    monkeypatch.setattr(E, "RADIUS", 0.30)
    homes._room.cache_clear()
    try:
        big = [homes.make_home(seed, level) for seed in seeds for level in LEVELS]
    finally:
        homes._room.cache_clear()
    monkeypatch.undo()
    assert big == small
    assert [seed for seed in seeds for level in LEVELS if _problems(seed, level, 0.30)] == []


def test_pieces_keep_a_30_inch_walkway_or_touch():
    tucked = ({"chair", "desk"}, {"chair", "pc_tower"})
    for seed, level in itertools.product(DOOR_SEEDS, TOP_LEVELS):
        home = _built(seed, level)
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
        for level in (*TOP_LEVELS, homes.HALL, homes.BOTH, homes.THIRD, homes.WING):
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
        home = _built(seed, 6)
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
        assert _built(seed, 5)["furniture"] != home["furniture"], seed


def test_the_hallway_stub_meets_irc_r311_widths_and_hangs_off_the_bedroom_door():
    for seed in SEEDS:
        bedroom, hall = _built(seed, 5), _built(seed, homes.HALL)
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
                _built(seed, level)
        except RuntimeError:
            stuck.append(seed)
    assert stuck == [], (len(stuck), stuck[:20])


def _across(seed):
    hall, both = _built(seed, homes.HALL), _built(seed, homes.BOTH)
    stub, door, room = hall["rooms"][1], both["doors"][-1], both["rooms"][-1]
    i = 0 if homes._flat(door) else 1
    return hall, both, stub, door, room, i


def test_the_guest_room_across_the_hallway_keeps_all_of_level_7():
    for seed in SEEDS:
        hall, both = _built(seed, homes.HALL), _built(seed, homes.BOTH)
        assert both["level"] == 8 and both["nest"] == hall["nest"], seed
        for k in ("furniture", "decor", "rooms", "walls", "doors"):
            assert both[k][:len(hall[k])] == hall[k] and len(both[k]) > len(hall[k]), (seed, k)
        old = [0.0, 0.0, *hall["size"]]
        assert all(b >= a for a, b in zip(hall["size"], both["size"])), seed
        added = [*both["rooms"][2:], *both["walls"][len(hall["walls"]):], *both["doors"][1:], *(p["rect"] for p in both["furniture"][len(hall["furniture"]):])]
        assert not any(homes._overlap(r, old) for r in added), seed


def _only_mastered_pieces(seed, before, after, level):
    room = after["rooms"][-1]
    mine = after["furniture"][len(before["furniture"]):]
    assert {p["type"] for p in mine} == GUEST and len(mine) == len(GUEST), seed
    for p in mine:
        x0, y0, x1, y1 = p["rect"]
        assert np.allclose(sorted((x1 - x0, y1 - y0)), sorted(SIZES[p["type"]]), atol=1e-9), (seed, p["type"])
        assert p["height"] == PIECE_HEIGHTS[p["type"]] and p["level"] == level, (seed, p["type"])
        edge = {"S": y0 - room[1], "N": room[3] - y1, "W": x0 - room[0], "E": room[2] - x1}[p["wall"]]
        assert abs(edge) < 1e-9 and room[0] - 1e-9 <= x0 and x1 <= room[2] + 1e-9 and room[1] - 1e-9 <= y0 and y1 <= room[3] + 1e-9, (seed, p["type"])
    decor = after["decor"][len(before["decor"]):]
    assert {d["type"] for d in decor} == {"rug", "poster", "books", "lamp"} and all(d["level"] == level for d in decor), seed
    for d in decor:
        if "on" in d:
            assert d["height"] == ITEM_HEIGHTS[d["type"]] and after["furniture"][d["on"]] in mine, seed
            assert after["furniture"][d["on"]]["type"] == {"books": "bookshelf", "lamp": "nightstand"}[d["type"]], seed
        if d["type"] == "poster":
            x, y = d["at"]
            edge = {"S": y - room[1], "N": room[3] - y, "W": x - room[0], "E": room[2] - x}[d["wall"]]
            assert abs(edge) < 1e-9 and homes._inside(room, d["at"]), seed


def test_the_guest_across_the_hallway_has_only_mastered_pieces_turned_with_it():
    for seed in SEEDS:
        _only_mastered_pieces(seed, _built(seed, homes.HALL), _built(seed, homes.BOTH), homes.BOTH)


def test_the_third_bedroom_has_only_mastered_pieces_against_its_walls():
    for seed in SEEDS:
        _only_mastered_pieces(seed, _built(seed, homes.BOTH), _built(seed, homes.THIRD), homes.THIRD)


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
        home = _built(seed, homes.BOTH)
        bed, guest, stub = home["doors"][0], home["doors"][-1], home["rooms"][1]
        g, b, k = ((round((r[0] + r[2]) * 50), round((r[1] + r[3]) * 50)) for r in (guest, bed, stub))
        flat = homes._flat(stub)
        face = (0, 1 if k[1] > g[1] else -1) if flat else (1 if k[0] > g[0] else -1, 0)
        off = (b[0] - g[0], 0) if flat else (0, b[1] - g[1])
        cross = face[0] * off[1] - face[1] * off[0]
        assert homes.template(home) == ("R" if cross < 0 else "L" if cross > 0 else "S"), seed


def test_the_exam_always_gets_the_right_side_and_everyone_else_the_left_or_straight():
    assert {homes.template(_built(seed, homes.BOTH)) for seed in homes.EXAM} == {"R"}
    assert {homes.template(_built(seed, homes.BOTH)) for seed in [*range(200), *homes.VALID, *range(10000, 10200)]} <= {"L", "S"}


def _different_clear_and_turned_both_ways(level):
    seeds = range(10000, 10200)
    made = [_built(seed, level) for seed in seeds]
    assert len({json.dumps(h, sort_keys=True) for h in made}) == 200
    assert [seed for seed in seeds if _problems(seed, level, E.RADIUS)] == []
    assert {"north" if homes._flat(homes._room(seed, level)[1]) else "east" for seed in seeds} == {"north", "east"}


def test_every_training_guest_across_the_hallway_is_different_clear_and_turned_both_ways():
    _different_clear_and_turned_both_ways(homes.BOTH)


def test_every_training_third_bedroom_is_different_clear_and_turned_both_ways():
    _different_clear_and_turned_both_ways(homes.THIRD)


def _walks_around(level):
    for seed in range(10000, 10030):
        home = _built(seed, level)
        walk, spots = E.path_distance_map(home["nest"], homes.boxes(home), tuple(home["size"]))
        near = np.unravel_index(np.argmin(np.hypot(*(spots - home["start"]).transpose(2, 0, 1))), walk.shape)
        assert walk[near] >= 1.05 * math.dist(home["start"], home["nest"]), seed


def test_the_door_matters_habitat_walking_is_at_least_1_05_times_the_straight_line():
    _walks_around(homes.BOTH)


def test_the_third_bedroom_door_matters_habitat_walking_is_at_least_1_05_times_the_straight_line():
    _walks_around(homes.THIRD)


def _levels_8_and_9(seed):
    both, nine = _built(seed, homes.BOTH), _built(seed, homes.THIRD)
    return both, nine, nine["rooms"][0][0] - both["rooms"][0][0], nine["rooms"][0][1] - both["rooms"][0][1]


def _moved(rect, dx, dy):
    return [rect[0] + dx, rect[1] + dy, rect[2] + dx, rect[3] + dy]


def _hits(rects, gx, gy):
    hit = np.zeros(gx.shape, dtype=bool)
    for r in rects:
        hit |= (gx >= r[0] - 1e-9) & (gx <= r[2] + 1e-9) & (gy >= r[1] - 1e-9) & (gy <= r[3] + 1e-9)
    return hit


def test_the_third_bedroom_keeps_all_of_level_8_moved_by_one_shift():
    shifted = set()
    for seed in SEEDS:
        both, nine, dx, dy = _levels_8_and_9(seed)
        assert nine["level"] == 9 and dx > -1e-9 and dy > -1e-9 and (abs(dx) < 1e-9 or abs(dy) < 1e-9), seed
        shifted.add(dx + dy > 1e-9)
        assert len(nine["rooms"]) == 5 and _same(nine["rooms"][:3], [_moved(r, dx, dy) for r in both["rooms"]]), seed
        assert len(nine["doors"]) == 3 and _same(nine["doors"][:2], [_moved(r, dx, dy) for r in both["doors"]]), seed
        assert _same(nine["nest"], [both["nest"][0] + dx, both["nest"][1] + dy]), seed
        n = len(both["furniture"])
        assert _same(nine["furniture"][:n], [{**p, "rect": _moved(p["rect"], dx, dy)} for p in both["furniture"]]), seed
        old = [{**d, **({"rect": _moved(d["rect"], dx, dy)} if "rect" in d else {}), **({"at": [d["at"][0] + dx, d["at"][1] + dy]} if "at" in d else {})}
               for d in both["decor"]]
        assert _same(nine["decor"][:len(old)], old), seed
        for w in both["walls"]:
            gx, gy = np.meshgrid(np.arange(w[0] + dx + 0.025, w[2] + dx, 0.05), np.arange(w[1] + dy + 0.025, w[3] + dy, 0.05), indexing="ij")
            assert (_hits(nine["walls"], gx, gy) | _hits([nine["rooms"][3]], gx, gy)).all(), seed
    assert shifted == {True, False}


def test_the_third_door_ends_a_longer_hallway_and_every_gap_is_closed():
    for seed in [*SEEDS, *range(30), 16007, 19699]:
        both, nine, dx, dy = _levels_8_and_9(seed)
        stub, hallway, room = nine["rooms"][1], nine["rooms"][3], nine["rooms"][-1]
        door = nine["doors"][-1]
        i = 0 if homes._flat(hallway) else 1
        j = 1 - i
        assert max(door[2] - door[0], door[3] - door[1]) >= 0.813 and abs(min(door[2] - door[0], door[3] - door[1]) - 0.1) < 1e-9, seed
        assert all(max(d[2] - d[0], d[3] - d[1]) >= 0.813 for d in nine["doors"]), seed
        assert not any(homes._overlap(door, wall) for door in nine["doors"] for wall in nine["walls"]), seed
        assert not any(homes._overlap(wall, r) for wall in nine["walls"] for r in nine["rooms"]), seed
        assert abs(hallway[j + 2] - hallway[j] - 0.95) < 1e-9 and hallway[j] == stub[j] and hallway[j + 2] == stub[j + 2], seed
        assert abs(hallway[i] - stub[i + 2]) < 1e-9 or abs(hallway[i + 2] - stub[i]) < 1e-9, seed
        assert hallway[j] - 1e-9 <= nine["doors"][-1][j] and nine["doors"][-1][j + 2] <= hallway[j + 2] + 1e-9, seed
        up = abs(hallway[i + 2] - door[i]) < 1e-9
        assert up or abs(hallway[i] - door[i + 2]) < 1e-9, seed
        assert abs(room[i] - door[i + 2]) < 1e-9 if up else abs(room[i + 2] - door[i]) < 1e-9, seed
        old = [dx, dy, dx + both["size"][0], dy + both["size"][1]]
        past = hallway[i + 2] - old[i + 2] if up else old[i] - hallway[i]
        assert 1.0 - 1e-9 <= past <= 3.0 + 1e-9 and abs(past * 20 - round(past * 20)) < 1e-6, (seed, past)
        assert homes._inside(room, nine["start"]) and homes._inside(nine["rooms"][0], nine["nest"]), seed
        gx, gy = np.meshgrid(*E._axes(tuple(nine["size"])), indexing="ij")
        assert _hits([*nine["rooms"], *nine["doors"], *nine["walls"]], gx, gy).all(), seed
        assert all(min(r) > -1e-9 for r in (*nine["rooms"], *nine["doors"], *nine["walls"], *(p["rect"] for p in nine["furniture"]))), seed


def _third_home(bedroom_door, third_door, third, left, east):
    ext = [3.0, 3.1, 5.5, 4.05] if left else [2.5, 3.1, 8.0, 4.05]
    stub = [5.5, 3.1, 7.5, 4.05] if left else [0.5, 3.1, 2.5, 4.05]
    home = {"rooms": [[0.0, 0.0, 3.0, 3.0], stub, [0.0, 4.15, 3.0, 7.0], ext, third], "doors": [bedroom_door, [1.0, 4.05, 1.9, 4.15], third_door]}
    if not east:
        return home
    flip = lambda r: [r[1], r[0], r[3], r[2]]
    return {k: [flip(r) for r in v] for k, v in home.items()}


def test_the_third_bedroom_template_is_the_side_the_bedroom_door_is_on_as_she_leaves_the_third_door():
    right = ([1.0, 3.0, 1.9, 3.1], [8.0, 3.15, 8.1, 4.05], [8.1, 3.0, 11.0, 6.0], False)
    left = ([6.0, 3.0, 6.9, 3.1], [2.9, 3.15, 3.0, 4.05], [0.0, 3.0, 2.9, 6.0], True)
    for east in (False, True):
        assert homes.template(_third_home(*right[:3], right[3], east)) == ("R" if east else "L")
        assert homes.template(_third_home(*left[:3], left[3], east)) == ("L" if east else "R")


def test_the_third_bedroom_template_matches_the_side_the_bedroom_door_is_on():
    for seed in [*range(10000, 10040), *list(homes.EXAM)[:20]]:
        home = _built(seed, homes.THIRD)
        bed, third, hallway, room = home["doors"][0], home["doors"][-1], home["rooms"][3], home["rooms"][-1]
        g, b, h, r = ((round((r[0] + r[2]) * 50), round((r[1] + r[3]) * 50)) for r in (third, bed, hallway, room))
        face = (-1 if r[0] > h[0] else 1, 0) if homes._flat(hallway) else (0, -1 if r[1] > h[1] else 1)
        cross = face[0] * (b[1] - g[1]) - face[1] * (b[0] - g[0])
        assert cross != 0 and homes.template(home) == ("R" if cross < 0 else "L"), seed


def test_the_exam_always_gets_the_right_side_at_the_third_bedroom_and_everyone_else_the_left():
    assert {homes.template(_built(seed, homes.THIRD)) for seed in homes.EXAM} == {"R"}
    assert {homes.template(_built(seed, homes.THIRD)) for seed in [*range(200), *homes.VALID, *range(10000, 10200)]} == {"L"}


def test_problems_builds_the_floor_grid_once_per_different_home(monkeypatch):
    homes._problems.cache_clear()
    builds = []
    real = E.free_grid
    monkeypatch.setattr(E, "free_grid", lambda *a, **k: builds.append(1) or real(*a, **k))
    home = homes.make_home(10007, homes.LEVELS)
    margin = 0.2137
    first = homes.problems(home, margin)
    mark = len(builds)
    second = homes.problems(home, margin)
    assert len(builds) == mark and first == second == []
    moved = copy.deepcopy(home)
    solid = next(p for p in moved["furniture"] if p["height"] > homes.SOLID_TOP)
    x, y = moved["start"]
    solid["rect"] = [x - 0.3, y - 0.3, x + 0.3, y + 0.3]
    assert any("start is not free floor" in f for f in homes.problems(moved, margin))
    assert len(builds) == mark + 1
    assert homes.problems(home, margin) == []
    first.append("scribble")
    assert homes.problems(home, margin) == []
    monkeypatch.setattr(E, "RADIUS", 0.151)
    homes.problems(home, margin)
    assert len(builds) == mark + 2


def test_problems_accepts_numpy_values_like_plain_ones():
    homes._room.cache_clear()
    homes._problems.cache_clear()
    np_home = homes.make_home(np.int64(10001), 5)
    homes._room.cache_clear()
    plain = homes.make_home(10001, 5)
    assert type(plain["seed"]) is int
    assert np_home == plain
    assert homes.problems(np_home) == homes.problems(plain)
    arr = copy.deepcopy(plain)
    arr["start"] = np.array(plain["start"])
    arr["size"] = [np.float64(v) for v in plain["size"]]
    assert homes.problems(arr) == homes.problems(plain)


def test_level_10_is_a_bigger_house_than_level_9_and_every_room_is_reachable_at_her_width():
    for seed in [*list(homes.VALID)[:10], *list(homes.EXAM)[:5], 10000, 10001]:
        nine, ten = _built(seed, homes.THIRD), _built(seed, homes.WING)
        assert ten["level"] == homes.WING == homes.LEVELS == 10, seed
        assert len(ten["rooms"]) > len(nine["rooms"]) and len(ten["doors"]) > len(nine["doors"]), seed
        assert len(ten["furniture"]) > len(nine["furniture"]), seed
        assert math.prod(ten["size"]) > math.prod(nine["size"]), seed
        assert homes._long_side(ten["rooms"][1]) > homes._long_side(nine["rooms"][1]) + homes._long_side(nine["rooms"][3]), seed
        assert _problems(seed, homes.WING, E.RADIUS) == [] and _problems(seed, homes.WING, 0.30) == [], seed
    assert max(math.prod(_built(seed, homes.WING)["size"]) for seed in list(homes.VALID)[:40]) >= 200
