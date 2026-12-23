import copy
import itertools
import json
import math
import subprocess

import pytest
from film_check import FPS, ROOT, STEP, frames_of, mistakes, run, saved, scene

RUNS = ROOT / "sim" / "runs" / "house1"
WALKERS = RUNS / "walk2_pictures" / "L10_seed2000_replay.json", RUNS / "walk2_valid_L10.txt"
SEATED = RUNS / "people_pictures" / "L10_seed2000_replay.json", RUNS / "people_valid_L10.txt"
SMALL, TRUE = 0.30, 0.3487
PARTS = "origin/john/real-parts:sim/godot/models/belfy_parts.glb"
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


@pytest.fixture
def parts(tmp_path):
    git = subprocess.run(["git", "show", PARTS], check=False, cwd=ROOT, capture_output=True)
    assert git.returncode == 0, "run git fetch origin john/real-parts"
    (tmp_path / "belfy_parts.glb").write_bytes(git.stdout)
    return tmp_path / "belfy_parts.glb"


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
    """A tiny made up apartment in the words film_trip.py --plan saves, only for tests: two rooms with a door between them, a window, a hanging cabinet, a lamp on a nightstand and two pictures, one on a wall that is cut low."""
    flat = handmade(SMALL)
    piece = {"model": "", "wall": "N", "lift": 0.0, "room": 0}
    house = {"ceiling": 2.6, "size": [4.6, 6.4], "windows": [{"sill": 0.5, "top": 2.4, "rects": [[1.0, 6.0, 2.0, 6.2]]}],
             "rooms": [{"type": "BEDROOM", "rects": [[0.2, 3.2, 4.4, 6.0]]}, {"type": "LIVING_ROOM", "rects": [[0.2, 0.2, 4.4, 3.0]]}], "doors": [{"height": 2.0, "rects": [[2.0, 3.0, 2.9, 3.2]]}],
             "walls": [[0, 0, 4.6, 0.2, 2.6], [0, 0.2, 0.2, 6.2, 2.6], [4.4, 0.2, 4.6, 6.2, 2.6], [0.2, 3.0, 2.0, 3.2, 2.6], [2.9, 3.0, 4.4, 3.2, 2.6], [0.2, 6.0, 1.0, 6.2, 2.6], [2.0, 6.0, 4.4, 6.2, 2.6]],
             "furniture": [{**piece, "type": "nightstand", "rect": [3.9, 5.5, 4.4, 6.0], "height": 0.55}, {**piece, "type": "wardrobe", "rect": [2.4, 5.6, 3.2, 6.0], "height": 0.76, "lift": 1.1},
                           {**piece, "type": "sofa", "model": "res://models/cc0/sofa_02.glb", "rect": [0.2, 0.7, 1.05, 2.5], "height": 0.709, "wall": "W"},
                           *({**piece, "type": "art", "model": "res://models/cc0/hanging_picture_frame_02.glb", "rect": r, "height": 0.5, "lift": 1.6, "wall": w} for w, r in (("S", [0.6, 3.2, 1.4, 3.25]), ("N", [3.3, 5.95, 4.1, 6.0])))],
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
    trip = apartment()
    trip["real"]["decor"][0]["height"] = 0.654
    assert mistakes(flat_film, trip) == ["Decor0_lamp goes from 0.55 to 1.44 m, in the trip it goes from 0.55 to 1.20 m"]


def test_a_speed_up_is_written_on_the_picture_and_still_shows_the_saved_steps(tmp_path):
    trip = handmade(SMALL)
    fast = scene(write(tmp_path, trip), speed=4)
    assert mistakes(fast, trip, speed=4) == []
    assert "4x real speed" in " ".join(fast["frames"]["0"]["caption"])


@pytest.mark.parametrize(("body", "flew"), [("parts", SMALL), ("seal", TRUE)])
def test_a_body_that_is_not_the_size_that_flew_is_refused(tmp_path, parts, body, flew):
    done = run(write(tmp_path, handmade(flew, power=[[0.6, 0.6]] * 60)), "--body", body, "--parts", parts, "--check", "0")
    assert done.returncode != 0
    assert f"this trip flew a body {200 * flew:.1f} cm across" in done.stderr + done.stdout


def test_a_trip_that_never_says_how_big_she_was_is_refused(tmp_path):
    trip = handmade(SMALL)
    trip["path"] = [[2.0, 1.5, 0.0]] * 5
    done = run(write(tmp_path, trip), "--check", "0")
    assert done.returncode != 0 and "doesn't say how big she was" in done.stderr + done.stdout


def test_the_real_parts_flap_with_the_saved_power(tmp_path, parts):
    power = [[0.6 * min(k / 10, 1), -0.3] for k in range(60)]
    trip = handmade(TRUE, power=power)
    got = scene(write(tmp_path, trip), "--body", "parts", "--parts", parts)
    assert mistakes(got, trip, radius=TRUE) == []
    for frame in frames_of(trip):
        for corner, (way, side, late) in SERVO.items():
            beat = (1.2 * frame / FPS - late) % 1
            swing = 1 - 2 * beat / 0.35 if beat < 0.35 else -1 + 2 * (beat - 0.35) / 0.65
            want = -way * saved(power, frame, 1)[side] * math.radians(40) * swing
            assert got["frames"][str(frame)]["flaps"][f"flap_{corner}"] == pytest.approx(want, abs=0.01)


def test_the_real_parts_need_the_saved_flap_power(tmp_path, parts):
    done = run(write(tmp_path, handmade(TRUE)), "--body", "parts", "--parts", parts, "--check", "0")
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
