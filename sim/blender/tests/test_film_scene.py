import copy
import itertools
import json
import math

import pytest
from film_check import FPS, HIGH, ROOT, STEP, frames_of, mistakes, run, saved, scene
from plan_house import as_home

RUNS = ROOT / "sim" / "runs" / "house1"
WALKERS = RUNS / "walk2_pictures" / "L10_seed2000_replay.json", RUNS / "walk2_valid_L10.txt"
SEATED = RUNS / "people_pictures" / "L10_seed2000_replay.json", RUNS / "people_valid_L10.txt"
REAL_HOME = ROOT / "sim" / "runs" / "film" / "real_homes" / "site85_10aa8e7b.json"
SMALL, TRUE = 0.30, 0.3487
SERVO = {"front_left": (1, 0, 0), "front_right": (-1, 1, 0), "back_left": (1, 0, 0.25), "back_right": (-1, 1, 0.25)}


def load(trip):
    return json.loads(trip.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def walk_film():
    return scene(WALKERS[0], "--results", WALKERS[1])


def handmade(radius, **extra):
    """A tiny made up trip, only for tests: one empty room, one bookshelf, and a body that slides along the west wall."""
    path = [[max(radius, 1.5 - 0.03 * k), 1.0 + 0.02 * k, 0.1 * k] for k in range(60)]
    return {"seed": 1, "level": 0, "landed": True, "room": [4.0, 4.0], "boxes": [[2.0, 3.0, 3.0, 4.0]], "walls": [], "rooms": [[0, 0, 4.0, 4.0]], "doors": [],
            "shell": [[-0.1, -0.1, 4.1, 0, 0.45], [-0.1, 0, 0, 4.0, 2.5], [-0.1, 4.0, 4.1, 4.1, 2.5], [4.0, 0, 4.1, 4.0, 2.5]],
            "furniture": [{"type": "bookshelf", "rect": [2.0, 3.0, 3.0, 4.0], "wall": "N", "height": 1.4}], "decor": [], "nest": [3.0, 1.0],
            "path": path, "brain": "test_brain", "senses": "2 distance sensors", **extra}


def write(folder, trip):
    out = folder / "trip.json"
    out.write_text(json.dumps(trip), encoding="utf-8")
    return out


def test_a_walker_trip_has_everything_where_it_was_saved(walk_film):
    assert mistakes(walk_film, load(WALKERS[0])) == []


def test_a_trip_with_seated_people_has_everything_where_it_was_saved():
    assert any(p["pose"] == "sit" for p in load(SEATED[0])["people"])
    assert mistakes(scene(SEATED[0], "--results", SEATED[1]), load(SEATED[0])) == []


@pytest.mark.parametrize("what", ["furniture", "path", "walks", "doors"])
def test_the_check_catches_a_trip_that_was_changed_by_hand(walk_film, what):
    trip = copy.deepcopy(load(WALKERS[0]))
    if what == "furniture":
        trip["furniture"][0]["rect"] = [v + 0.02 for v in trip["furniture"][0]["rect"]]
        assert mistakes(walk_film, trip) == ["Piece0_bed is 2.0 cm off its box in the trip"]
    elif what == "path":
        trip["path"] = [[x + 0.02, y, turn] for x, y, turn in trip["path"]]
        assert len(mistakes(walk_film, trip)) == len(walk_film["frames"])
    elif what == "walks":
        trip["walks"] = [[[x, y + 0.02, turn] for x, y, turn in now] for now in trip["walks"]]
        assert len(mistakes(walk_film, trip)) == len(walk_film["frames"]) * len(trip["people"])
    else:
        trip["doors"][0] = trip["walls"][0]
        assert "blocks door 0" in " ".join(mistakes(walk_film, trip))


def test_a_piece_is_stretched_to_its_true_size(tmp_path):
    trip = handmade(SMALL)
    assert mistakes(scene(write(tmp_path, trip)), trip) == []


def test_a_piece_with_no_model_stops_the_film(tmp_path):
    trip = handmade(SMALL)
    trip["furniture"][0]["type"] = "piano"
    done = run(write(tmp_path, trip), "--check", "0")
    assert done.returncode != 0 and "there is no model for the piano" in done.stderr + done.stdout


def test_a_hanging_piece_is_drawn_as_high_as_it_hangs(tmp_path):
    trip = handmade(SMALL)
    trip["furniture"].append({"type": "wardrobe", "rect": [1.0, 3.67, 1.8, 4.0], "wall": "N", "height": 2.13, "underside": 1.37})
    assert mistakes(scene(write(tmp_path, trip)), trip) == []


def apartment():
    """A tiny made up apartment in the words film_trip.py --plan saves, only for tests: two rooms with a door between them, a window, a hanging cabinet and a lamp on a nightstand."""
    flat = handmade(SMALL)
    piece = {"model": "", "wall": "N", "lift": 0.0, "room": 0}
    house = {"ceiling": 2.6, "size": [4.6, 6.4], "windows": [{"sill": 0.5, "top": 2.4, "rects": [[1.0, 6.0, 2.0, 6.2]]}],
             "rooms": [{"type": "BEDROOM", "rects": [[0.2, 3.2, 4.4, 6.0]]}, {"type": "LIVING_ROOM", "rects": [[0.2, 0.2, 4.4, 3.0]]}], "doors": [{"height": 2.0, "rects": [[2.0, 3.0, 2.9, 3.2]]}],
             "walls": [[0, 0, 4.6, 0.2, 2.6], [0, 0.2, 0.2, 6.2, 2.6], [4.4, 0.2, 4.6, 6.2, 2.6], [0.2, 3.0, 2.0, 3.2, 2.6], [2.9, 3.0, 4.4, 3.2, 2.6], [0.2, 6.0, 1.0, 6.2, 2.6], [2.0, 6.0, 4.4, 6.2, 2.6]],
             "furniture": [{**piece, "type": "nightstand", "rect": [3.9, 5.5, 4.4, 6.0], "height": 0.55}, {**piece, "type": "wardrobe", "rect": [2.4, 5.6, 3.2, 6.0], "height": 0.76, "lift": 1.1},
                           {**piece, "type": "sofa", "model": "res://models/cc0/sofa_02.glb", "rect": [0.2, 0.7, 1.05, 2.5], "height": 0.709, "wall": "W"}],
             "decor": [{"type": "lamp", "model": "res://models/cc0/desk_lamp_arm_01.glb", "on": 0, "wall": "N", "height": 0.893}], "people": []}
    boxes = [[0, 0, 4.6, 0.2], [0, 0.2, 0.2, 6.4], [4.4, 0.2, 4.6, 6.4], [0.2, 3.0, 2.0, 3.2], [2.9, 3.0, 4.4, 3.2], [0.2, 6.0, 4.4, 6.4], [3.9, 5.5, 4.4, 6.0], [2.4, 5.6, 3.2, 6.0]]
    return {"seed": 1, "level": 0, "landed": True, "room": house["size"], "boxes": boxes, "nest": [3.0, 1.0], "real": house, "radius": SMALL,
            "path": [[x + 1.0, y, t] for x, y, t in flat["path"]], "brain": "test_brain", "senses": "2 distance sensors"}


@pytest.fixture(scope="module")
def flat_film(tmp_path_factory):
    return scene(write(tmp_path_factory.mktemp("flat"), apartment()))


def test_a_real_apartment_is_drawn_as_the_same_boxes_she_flew_around(flat_film):
    assert mistakes(flat_film, apartment()) == []


def test_the_check_catches_a_box_she_felt_that_is_not_drawn_true(flat_film):
    trip = apartment()
    trip["boxes"][-1] = [2.42, 5.6, 3.22, 6.0]
    assert mistakes(flat_film, trip) == ["she bumped a box at [2.42, 5.6, 3.22, 6.0] that is not in the picture", "Piece1_wardrobe is drawn where she flies, but she could not feel it"]
    trip = apartment()
    trip["real"]["windows"][0]["sill"] = 0.4
    assert "the window at [1.0, 6.0, 2.0, 6.2] is walled up" in mistakes(flat_film, trip)


def test_a_speed_up_is_written_on_the_picture_and_still_shows_the_saved_steps(tmp_path):
    trip = handmade(SMALL)
    fast = scene(write(tmp_path, trip), speed=4)
    assert mistakes(fast, trip, speed=4) == []
    assert "4x real speed" in " ".join(fast["frames"]["0"]["caption"])


@pytest.mark.parametrize(("body", "flew"), [("parts", SMALL), ("seal", TRUE)])
def test_a_body_that_is_not_the_size_that_flew_is_refused(tmp_path, body, flew):
    done = run(write(tmp_path, handmade(flew, power=[[0.6, 0.6]] * 60)), "--body", body, "--check", "0")
    assert done.returncode != 0
    assert f"this trip flew a body {200 * flew:.1f} cm across" in done.stderr + done.stdout


def test_a_trip_that_never_says_how_big_she_was_is_refused(tmp_path):
    trip = handmade(SMALL)
    trip["path"] = [[2.0, 1.5, 0.0]] * 5
    done = run(write(tmp_path, trip), "--check", "0")
    assert done.returncode != 0 and "doesn't say how big she was" in done.stderr + done.stdout


def test_the_real_parts_flap_with_the_saved_power(tmp_path):
    power = [[0.6 * min(k / 10, 1), -0.3] for k in range(60)]
    trip = handmade(TRUE, power=power)
    got = scene(write(tmp_path, trip), "--body", "parts")
    assert mistakes(got, trip, radius=TRUE) == []
    for frame in frames_of(trip):
        for corner, (way, side, late) in SERVO.items():
            beat = (1.2 * frame / FPS - late) % 1
            swing = 1 - 2 * beat / 0.35 if beat < 0.35 else -1 + 2 * (beat - 0.35) / 0.65
            want = -way * saved(power, frame, 1)[side] * math.radians(40) * swing
            assert got["frames"][str(frame)]["flaps"][f"flap_{corner}"] == pytest.approx(want, abs=0.01)


def test_the_real_parts_need_the_saved_flap_power(tmp_path):
    done = run(write(tmp_path, handmade(TRUE)), "--body", "parts", "--check", "0")
    assert done.returncode != 0 and "no saved flap power" in done.stderr + done.stdout


def test_a_trip_that_is_not_in_the_scored_results_is_refused():
    done = run(SEATED[0], "--results", WALKERS[1], "--check", "0")
    assert done.returncode != 0 and "is not in" in done.stderr + done.stdout


def test_the_camera_glides_and_the_caption_says_how_the_trip_ended():
    trip = load(WALKERS[0])
    last = round((len(trip["path"]) - 1) * STEP * FPS)
    got = scene(WALKERS[0], "--results", WALKERS[1], frames=[600, 601, 602, last - 1, last])
    eyes = [got["frames"][str(f)]["camera"] for f in (600, 601, 602)]
    assert max(math.dist(a, b) for a, b in itertools.pairwise(eyes)) <= 0.3 / FPS + 0.001
    assert "She did not reach her nest" not in " ".join(got["frames"][str(last - 1)]["caption"])
    assert "She did not reach her nest" in " ".join(got["frames"][str(last)]["caption"])


def test_from_inside_she_is_filmed_at_her_own_height_in_still_shots_with_whole_walls_and_a_ceiling():
    trip = load(REAL_HOME)
    got = scene(REAL_HOME, "--view", "inside", frames=range(0, len(trip["path"]) * 3, 15))
    assert mistakes(got, trip) == []
    eyes = [tuple(round(v, 3) for v in now["camera"]) for now in got["frames"].values()]
    assert {z for *_, z in eyes} == {HIGH}
    assert all(any(x0 < x < x1 and y0 < y < y1 for part in trip["real"]["rooms"] + trip["real"]["doors"] for x0, y0, x1, y1 in part["rects"]) for x, y, _ in eyes)
    assert all(3 <= len(list(shot)) * 0.5 <= 6 for _, shot in itertools.groupby(eyes))


def test_every_window_of_a_real_home_lets_the_day_in():
    house = as_home(load(REAL_HOME), "inside")
    for x0, y0, x1, y1, *_ in house["glass"]:
        x, y, wide = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 > y1 - y0
        for far in (-0.4, -0.2, 0.2, 0.4):
            at = (x, y + far) if wide else (x + far, y)
            assert not [w for w in house["shell"] if w[0] < at[0] < w[2] and w[1] < at[1] < w[3] and w[4] > HIGH > (w[5] if len(w) > 5 else 0)]
