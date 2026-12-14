import hashlib
import itertools
import json

import numpy as np
import pytest

import homes

SIZES = {"bed": (1.05, 2.09), "nightstand": (0.40, 0.48), "desk": (1.05, 0.50), "chair": (0.70, 0.70), "bookshelf": (0.80, 0.28),
         "dresser": (1.60, 0.48), "pc_tower": (0.23, 0.45), "figure_shelf": (0.40, 0.28)}
SEEDS = [*list(homes.EXAM)[:15], *list(homes.VALID)[:5]]
LEVELS = range(homes.LEVELS + 1)
BEDROOM_FIXTURE_HASH = "5341f3950970f328d7d8c6222b27a1746ea14a42aeb3067effb7e6c2a4468ec5"
DOOR_SEEDS = [*range(200), *list(homes.EXAM)[:25], *list(homes.VALID)[:25]]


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
        rooms = [homes.make_home(seed, level) for level in LEVELS]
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
        assert homes.boxes(full).shape == (len(full["furniture"]), 4)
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
    home["furniture"].append({"type": "box", "rect": [2.9, 1.3, 3.1, 1.5], "wall": "N", "level": 1})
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
    home["furniture"].append({"type": "box", "rect": [3.05, 0.0, 6.0, 4.0], "wall": "E", "level": 1})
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
    for level in (-1, 6):
        with pytest.raises(ValueError, match="0 to 5"):
            homes.make_home(1, level)


def _gap(a, b):
    return float(np.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0)))


def _has_a_clear_door_spot(home):
    w, h = home["size"]
    spots = [[w, s / 100, w + 0.1, s / 100 + 0.9] for s in range(25, round(h * 100) - 115 + 1, 5)]
    spots += [[s / 100, h, s / 100 + 0.9, h + 0.1] for s in range(25, round(w * 100) - 115 + 1, 5)]
    points = [[*d["at"], *d["at"]] for d in home["decor"] if d["type"] == "poster"]
    return any(all(_gap(r, spot) >= 0.3 - 1e-9 for r in [*(p["rect"] for p in home["furniture"]), *points]) for spot in spots)


def test_the_bedroom_keeps_a_door_spot_clear():
    for seed in DOOR_SEEDS:
        assert _has_a_clear_door_spot(homes.make_home(seed, 5)), seed


def test_levels_0_to_5_stay_as_they_are_now():
    bedrooms = [homes.make_home(s, level) for s in homes.FIXTURE_SEEDS for level in range(6)]
    assert hashlib.sha256(json.dumps(bedrooms, separators=(",", ":"), sort_keys=True).encode()).hexdigest() == BEDROOM_FIXTURE_HASH
