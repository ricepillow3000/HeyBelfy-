import functools
import itertools

import numpy as np

import belfy_env as E
import homes
from lidar import lidar

SEEDS = range(10000, 10030)
TRUE = {
    "sofa": (2.18, 0.88, 0.88, 0), "coffee_table": (0.9, 0.55, 0.45, 0), "tv_stand": (1.8, 0.42, 0.39, 0), "tv": (1.23, 0.08, 0.72, 0.39),
    "floor_lamp": (0.35, 0.35, 1.6, 0), "house_plant": (0.5, 0.5, 1.5, 0), "fish_tank": (1.22, 0.46, 1.28, 0), "sideboard": (1.6, 0.4, 0.9, 0),
    "kitchen_counter": (1.8, 0.64, 0.91, 0), "wall_cabinet": (1.8, 0.33, 0.76, 1.37), "fridge": (0.91, 0.74, 1.78, 0), "stove": (0.76, 0.66, 0.91, 0),
    "range_hood": (0.76, 0.5, 0.6, 1.6), "kitchen_island": (1.2, 0.75, 0.91, 0), "bar_stool": (0.4, 0.4, 0.65, 0), "dining_table": (1.4, 0.8, 0.74, 0),
    "dining_chair": (0.45, 0.51, 0.95, 0), "hanging_lamp": (0.45, 0.45, 0.3, 1.49), "washing_machine": (0.69, 0.8, 0.98, 0),
    "drying_rack": (1.73, 0.57, 1.03, 0), "coat_stand": (0.5, 0.5, 1.75, 0), "standing_mirror": (0.78, 0.06, 1.96, 0),
    "side_table": (0.55, 0.55, 0.45, 0), "armchair": (0.819, 0.959, 1.010, 0), "bookshelf": (0.80, 0.28, 2.02, 0), "toilet": (0.447, 0.749, 0.781, 0),
    "vanity": (0.635, 0.552, 0.886, 0), "shower": (1.524, 0.914, 1.956, 0), "bathtub": (1.524, 0.768, 0.368, 0), "towel_rail": (0.654, 0.076, 0.060, 1.189),
    "desk": (1.05, 0.50, 0.75, 0), "chair": (0.62, 0.60, 1.29, 0), "twin_bed": (1.12, 1.99, 1.00, 0), "nightstand": (0.40, 0.48, 0.55, 0),
    "wardrobe": (0.78, 0.50, 1.90, 0), "toy_storage": (0.99, 0.44, 0.56, 0),
}
LOW = {"coffee_table", "tv_stand", "bar_stool", "dining_table", "side_table", "toilet", "bathtub", "toy_storage"}
SOFT = {"bed", "twin_bed", "sofa", "armchair", "house_plant", "coat_stand"}


@functools.cache
def _house(seed):
    return homes.make_home(seed, homes.HOUSEHOLD)


def _new(home):
    return [p for p in home["furniture"] if p["level"] == homes.HOUSEHOLD]


def _every_piece():
    return [(seed, p) for seed in SEEDS for p in _new(_house(seed))]


def _room_of(home, piece):
    return next(k for k, r in enumerate(home["rooms"]) if all(r[i] - 1e-9 <= piece["rect"][i] and piece["rect"][i + 2] <= r[i + 2] + 1e-9 for i in (0, 1)))


def _in_room(home, piece, kind):
    k = _room_of(home, piece)
    return [p for p in _new(home) if p["type"] == kind and _room_of(home, p) == k]


def _middle(rect):
    return np.add(rect[:2], rect[2:]) / 2


def _covers(big, small):
    return all(big[i] - 1e-9 <= small[i] and small[i + 2] <= big[i + 2] + 1e-9 for i in (0, 1))


def test_every_house_names_its_rooms_and_has_the_four_every_home_needs():
    assert (homes.LEVELS, homes.HOUSEHOLD) == (10, 11)
    for seed in SEEDS:
        home = _house(seed)
        assert home["level"] == 11 and len(home["kinds"]) == len(home["rooms"]) == len(home["doors"]) + 1, seed
        assert home["kinds"][:2] == ["bedroom", "hallway"], seed
        assert {"living_room", "kitchen", "dining_room", "bathroom"} <= set(home["kinds"][2:]) <= set(homes.ROOMS), seed
    assert {k for seed in SEEDS for k in _house(seed)["kinds"][2:]} == set(homes.ROOMS)


def test_every_piece_is_its_true_size_and_every_kind_of_piece_shows_up():
    for seed, p in _every_piece():
        width, depth, height, under = TRUE[p["type"]]
        x0, y0, x1, y1 = p["rect"]
        got = (x1 - x0, y1 - y0) if p["wall"] in "NS" else (y1 - y0, x1 - x0)
        assert np.allclose(got, (width, depth), atol=0.0051), (seed, p["type"], got)
        assert p.get("underside", 0) == under and abs(p["height"] - under - height) < 1e-9, (seed, p["type"])
    assert {p["type"] for _, p in _every_piece()} == set(TRUE)


def test_nothing_overlaps_and_everything_stays_in_its_room():
    for seed in SEEDS:
        home = _house(seed)
        for p in home["furniture"]:
            _room_of(home, p)
        for a, b in itertools.combinations(home["furniture"], 2):
            if a.get("underside", 0) < b["height"] and b.get("underside", 0) < a["height"]:
                assert not homes._overlap(a["rect"], b["rect"]), (seed, a["type"], b["type"])


def test_the_chairs_are_at_the_table_and_the_lamp_hangs_over_it():
    for seed, table in _every_piece():
        if table["type"] == "dining_table":
            home = _house(seed)
            chairs = _in_room(home, table, "dining_chair")
            assert len(chairs) == 4 and all(homes._apart(c["rect"], table["rect"]) < 1e-9 for c in chairs), seed
            lamp, = _in_room(home, table, "hanging_lamp")
            assert np.allclose(_middle(lamp["rect"]), _middle(table["rect"]), atol=0.0051) and lamp["underside"] > table["height"], seed


def test_each_piece_that_belongs_to_another_is_where_it_belongs():
    for seed, p in _every_piece():
        home = _house(seed)
        for name, host in (("tv", "tv_stand"), ("wall_cabinet", "kitchen_counter"), ("range_hood", "stove")):
            if p["type"] == name:
                below, = _in_room(home, p, host)
                assert _covers(below["rect"], p["rect"]) and below["height"] <= p["underside"] and below["wall"] == p["wall"], (seed, name)
        if p["type"] == "tv_stand":
            sofa, = _in_room(home, p, "sofa")
            assert {sofa["wall"], p["wall"]} in ({"N", "S"}, {"E", "W"}), seed
        if p["type"] == "chair":
            desk, = _in_room(home, p, "desk")
            assert homes._apart(p["rect"], desk["rect"]) < 1e-9, seed
        if p["type"] == "armchair":
            across = 0 if _in_room(home, p, "sofa")[0]["wall"] in "NS" else 1
            assert abs(_middle(p["rect"])[across] - _middle(_in_room(home, p, "coffee_table")[0]["rect"])[across]) > 0.45, (seed, "the armchair blocks the TV")
        if p["type"] == "bar_stool":
            island, = _in_room(home, p, "kitchen_island")
            assert homes._apart(p["rect"], island["rect"]) < 1e-9, seed


def test_every_solid_piece_is_a_box_and_every_low_one_is_not():
    for seed in SEEDS:
        home = _house(seed)
        rects = homes.boxes(home)[len(home["walls"]):].tolist()
        assert rects == [p["rect"] for p, s in zip(home["furniture"], homes.solid(home)) if s], seed
        for p, s in zip(home["furniture"], homes.solid(home)):
            assert p["level"] != homes.HOUSEHOLD or s == (p["type"] not in LOW), (seed, p["type"])


def _stops(home, piece):
    """True if a ray from some spot 0.3 m off one of its faces, fired straight at it, reads 0.3 m. Whatever it hangs over is taken out first."""
    near = [p["rect"] for p, s in zip(home["furniture"], homes.solid(home)) if s and (p is piece or not homes._overlap(p["rect"], piece["rect"]))]
    boxes, room = np.array(home["walls"] + near), np.array(home["size"])
    (cx, cy), (x0, y0, x1, y1) = _middle(piece["rect"]), piece["rect"]
    for at, heading in (((x0 - 0.3, cy), 0.0), ((x1 + 0.3, cy), np.pi), ((cx, y0 - 0.3), np.pi / 2), ((cx, y1 + 0.3), -np.pi / 2)):
        if not (E._gaps(boxes, np.array(at)) <= 0).any() and abs(lidar(np.array(at), heading, room, boxes, 8, 1.0)[0] - 0.3) < 1e-6:
            return True
    return False


def test_a_distance_ray_stops_at_every_solid_piece():
    for seed in SEEDS:
        home = _house(seed)
        for p, s in zip(home["furniture"], homes.solid(home)):
            assert not s or _stops(home, p), (seed, p["type"])


def test_a_hanging_piece_is_solid_only_when_it_hangs_into_her_band():
    def one(underside, height):
        return homes.solid({"furniture": [{"height": height, "underside": underside}], "decor": []})
    assert homes.SOLID_UNDER == 1.65
    assert one(1.64, 2.4) == [True] and one(1.65, 2.4) == [False] and one(0.39, 0.85) == [False]


def test_soft_things_feel_soft_and_the_rest_feel_hard():
    for seed in SEEDS:
        home = _house(seed)
        kinds = ["wall"] * len(home["walls"]) + [p["type"] for p, s in zip(home["furniture"], homes.solid(home)) if s]
        assert homes.soft(home) == [k in SOFT for k in kinds], seed


def test_she_can_reach_every_room_and_every_open_spot():
    assert E.RADIUS == 0.30
    assert [(seed, homes.problems(_house(seed))) for seed in SEEDS if homes.problems(_house(seed))] == []


def test_the_same_seed_makes_the_same_house_and_the_old_levels_do_not_move():
    old = homes.make_home(10003, homes.WING)
    first = homes.make_home(10003, homes.HOUSEHOLD)
    homes._room.cache_clear()
    assert homes.make_home(10003, homes.HOUSEHOLD) == first
    assert homes.make_home(10003, homes.WING) == old and "kinds" not in old
