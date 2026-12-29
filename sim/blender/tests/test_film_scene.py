import copy
import itertools
import json
import math
import subprocess

import numpy as np
import pytest
from film_check import (
    FPS,
    HIGH,
    ROOT,
    STEP,
    either_way,
    frames_of,
    mistakes,
    owed,
    run,
    saved,
    scene,
)
from plan_house import as_home, floor_plan_credit

RUNS = ROOT / "sim" / "runs" / "house1"
WALKERS = RUNS / "walk2_pictures" / "L10_seed2000_replay.json", RUNS / "walk2_valid_L10.txt"
SEATED = RUNS / "people_pictures" / "L10_seed2000_replay.json", RUNS / "people_valid_L10.txt"
REAL_HOME = ROOT / "sim" / "runs" / "film" / "real_homes" / "site85_10aa8e7b.json"
SMALL, TRUE = 0.30, 0.3487
SERVO = {"front_left": (1, 0, 0), "front_right": (-1, 1, 0), "back_left": (1, 0, 0.25), "back_right": (-1, 1, 0.25)}
SPOIL = """
import math
import subprocess
import bpy
from mathutils import Matrix


def spoil(scene, _):
    if "Caption" not in bpy.data.objects:
        return
    bpy.app.handlers.frame_change_post.remove(spoil)
    things = bpy.data.objects
    for part in things["Person0"].children_recursive:
        part.visible_camera = False
    things["Person1"].scale = (0.5,) * 3
    bpy.data.batch_remove([*things["Person2"].children_recursive, things["Person2"]])
    things["Wall40"].visible_camera = False
    things["Piece0_bed"].rotation_euler.z += math.pi
    for part in things["Belfy"].children:
        part.matrix_basis = Matrix.Rotation(math.pi, 4, "Z") @ part.matrix_basis
    things["Decor5_lamp"].location.z += 0.1
    things["Caption"].data.size *= 3


bpy.app.handlers.frame_change_post.append(spoil)
"""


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
    assert mistakes(walk_film, load(WALKERS[0]), words=owed(*WALKERS)) == []


def test_the_picture_has_one_line_and_its_card_says_what_the_simulator_told_her(walk_film):
    assert walk_film["frames"]["0"]["caption"] == ["Simulator, one saved flight", "0:00 of 4:47, simulator time"]
    for words in ("Brain: house_safe_seed0", "The simulator also tells her exactly where she is", "which way she faces", "where the nest is once it is in view within 6 m", "which rays hit a person",
                  "Hand-written code picks her next stop", "saves no height, so her 1.25 m height is made up for the film"):
        assert words in walk_film["card"]


def test_a_flight_changed_by_hand_is_not_called_a_real_one(tmp_path):
    trip = handmade(SMALL)
    kept = write(tmp_path, trip)
    who = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    for ask in (["init", "-q"], ["add", "trip.json"], [*who, "commit", "-qm", "test"]):
        subprocess.run(["git", "-C", tmp_path, *ask], check=True, capture_output=True)
    assert scene(kept, frames=[0])["frames"]["0"]["caption"][0].startswith("Simulator, one saved flight")
    trip["nest"] = [3.0, 1.2]
    write(tmp_path, trip)
    assert scene(kept, frames=[0])["frames"]["0"]["caption"][0].startswith("Simulator, not a committed flight")


def test_the_check_catches_a_scene_that_was_broken_on_purpose(tmp_path):
    (tmp_path / "spoil.py").write_text(SPOIL, encoding="utf-8")
    got = scene(WALKERS[0], "--results", WALKERS[1], frames=[0], spoil=tmp_path / "spoil.py")
    assert sorted(mistakes(got, load(WALKERS[0]), words=owed(*WALKERS))) == [
        "Decor5_lamp is 50.0 cm tall and 10.0 cm off the top it stands on, the trip says 50.0 cm tall",
        "Person0 is hidden from the camera",
        "Person2 is in the trip but not in the scene",
        "Piece0_bed faces the wrong way",
        "Wall40 is hidden from the camera",
        "frame 0: 'Simulator, one saved flight' runs off its plate",
        "frame 0: Belfy's eyes don't point the way she flew",
        "frame 0: Person1 is 0.86 m tall"]


def test_a_trip_with_seated_people_has_everything_where_it_was_saved():
    assert any(p["pose"] == "sit" for p in load(SEATED[0])["people"])
    got = scene(SEATED[0], "--results", SEATED[1])
    assert mistakes(got, load(SEATED[0]), words=owed(*SEATED)) == []
    assert "hit a person" not in got["card"]


def test_only_an_exact_half_turn_may_go_round_either_way():
    rng = np.random.default_rng(10000)
    for before in rng.uniform(-math.pi, math.pi, 200):
        way = rng.uniform(-3.1, 3.1)
        for step, ways in ((math.pi, 2), (-math.pi, 2), (way, 1)):
            assert len(either_way([before, before + step], before + step / 3, 1, 1)) == ways
        left, right = either_way([before, before + math.pi], before + math.pi / 3, 1, 1)
        assert left - before == pytest.approx(before - right)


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
    saved_as = write(tmp_path, trip)
    assert mistakes(scene(saved_as), trip, words=owed(saved_as)) == []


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
    house = {"name": "site1_test", "credits": "Floor plan: Test Homes v1 by Nobody, CC BY 4.0 (https://example.com/by/), https://example.com/plan", "ceiling": 2.6, "size": [4.6, 6.4], "windows": [{"sill": 0.5, "top": 2.4, "rects": [[1.0, 6.0, 2.0, 6.2]]}],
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
    assert mistakes(flat_film, trip) == ["Decor0_lamp is 89.3 cm tall and 0.0 cm off the top it stands on, the trip says 65.4 cm tall"]
    low = copy.deepcopy(flat_film)
    for now in low["frames"].values():
        now["objects"]["Piece3_art"]["hidden"] = False
        now["objects"]["Piece4_art"]["hidden"] = True
    assert mistakes(low, apartment()) == ["Piece4_art is hidden from the camera", "Piece3_art is shown with no wall behind it"]


def test_a_speed_up_is_written_on_the_picture_and_still_shows_the_saved_steps(tmp_path):
    trip = handmade(SMALL)
    fast = scene(write(tmp_path, trip), speed=4)
    assert mistakes(fast, trip, speed=4) == []
    assert "simulator time at 4x" in " ".join(fast["frames"]["0"]["caption"])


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
    got = scene(REAL_HOME, "--view", "inside", frames=range(0, len(trip["path"]) * 3 + 60, 15))
    assert mistakes(got, trip) == []
    eyes = [tuple(round(v, 3) for v in now["camera"]) for now in got["frames"].values()]
    assert {z for *_, z in eyes} == {HIGH}
    assert all(any(x0 < x < x1 and y0 < y < y1 for part in trip["real"]["rooms"] + trip["real"]["doors"] for x0, y0, x1, y1 in part["rects"]) for x, y, _ in eyes)
    aims = [round(now["aim"], 3) for now in got["frames"].values()]
    assert all(2 <= len(list(shot)) * 0.5 <= 12.5 for _, shot in itertools.groupby(zip(eyes, aims, strict=True)))


def test_every_window_of_a_real_home_lets_the_day_in():
    house = as_home(load(REAL_HOME), "inside")
    for x0, y0, x1, y1, *_ in house["glass"]:
        x, y, wide = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 > y1 - y0
        for far in (-0.4, -0.2, 0.2, 0.4):
            at = (x, y + far) if wide else (x + far, y)
            assert not [w for w in house["shell"] if w[0] < at[0] < w[2] and w[1] < at[1] < w[3] and w[4] > HIGH > (w[5] if len(w) > 5 else 0)]


def day(folder):
    """A made up home day in the words home_day.py saves, only for tests: the tiny apartment with a 5 cm strip of floor, a hanging lamp and a fish tank, someone who walks, and a wait at the dock that is cut out."""
    trip = apartment()
    trip["real"]["rooms"][1]["rects"] = [[0.2, 0.2, 4.35, 3.0], [4.35, 0.2, 4.4, 3.0]]
    piece = {"model": "", "room": 0}
    trip["real"]["furniture"] += [{**piece, "type": "hanging_lamp", "rect": [2.0, 3.5, 2.45, 3.95], "wall": "S", "height": 0.3, "lift": 1.49}, {**piece, "type": "fish_tank", "rect": [0.2, 3.4, 0.66, 4.62], "wall": "W", "height": 1.28, "lift": 0.0}]
    trip["boxes"].append([0.2, 3.4, 0.66, 4.62])
    crowd = [{"pose": "stand", "at": at, "turn": turn, "lift": 0} for at, turn in (([1.2, 4.9], math.pi / 2), ([3.5, 2.4], 0.0))]
    trip["real"]["people"] = crowd
    trip["boxes"] += [[x - 0.2, y - 0.2, x + 0.2, y + 0.2] for x, y in (p["at"] for p in crowd)]
    trip["path"] = [[*at, 0.3] for at in trip["path"]]
    trip["people"] = [{**p, "rect": box, "look": look, "mood": mood} for p, box, look, mood in zip(crowd, trip["boxes"][-2:], "ba", ("sad", "plain"), strict=True)]
    trip["walks"] = [[[1.2 + 0.04 * k, 4.9, math.pi / 2], [3.5, 2.4, 0.0]] for k in range(len(trip["path"]))]
    eyes = {"feeling": "sad", "from": "NOT REAL: pretend eyes"}
    trip["events"] = [{"step": 5, "what": "look", "data": {"person": 0, "eyes": eyes}}, {"step": 20, "what": "charging", "data": {"minutes": 83.7}}, {"step": 40, "what": "charging", "data": {"battery": 1.0}}]
    trip |= {"power": [[0.6, 0.6]] * len(trip["path"]), "brain": "pilot.zip with {'PLANNER': 'map'}, visits by table.json", "senses": "36 distance rays to 6 m, and it tells her where a person stands. Her real body has one.",
             "rules": "Turning to face someone is a rule. We gave each person their mood: person 0 is sad, person 1 is plain. She touched a person 0 times.", "left_out": "her height", "guesses": ["CHARGE_MA is a GUESS"]}
    return write(folder, trip), trip


@pytest.fixture(scope="module")
def day_film(tmp_path_factory):
    saved_as, trip = day(tmp_path_factory.mktemp("day"))
    return scene(saved_as, "--view", "inside", "--look", "home", frames=[0, 15, 30, 45, 59, 60, 90, 119, 120, 150, 177]), trip, owed(saved_as)


def test_a_home_day_is_a_trip_with_the_faces_and_the_looks_people_had(day_film):
    got, trip, words = day_film
    assert mistakes(got, trip, words=words) == []


def test_the_bottom_line_says_what_is_pretend_and_never_real_speed(day_film):
    line = "Simulator, not a committed day, pretend eyes"
    said = {frame: day_film[0]["frames"][frame]["caption"] for frame in ("59", "60", "119", "120", "177")}
    assert said == {"59": [line, "0:01 of 0:05, simulator time"], "60": [line, "0:02 of 0:05, simulator time"], "119": [line, "0:03 of 0:05, simulator time"],
                    "120": [line, "0:04 of 0:05, simulator time"], "177": [line, "0:05 of 0:05. She made it to her nest"]}


def test_the_card_owns_up_to_the_help_the_cut_the_pretend_eyes_and_the_plan(day_film):
    card, trip, _ = day_film[0]["card"], *day_film[1:]
    for words in ("visits by table.json", "Her real body has one.", "Turning to face someone is a rule. We gave each person their mood: person 1 is sad, person 2 is plain. She touched a person 0 times.", "CHARGE_MA is a GUESS.", "which way she faces", "Her face reading is NOT REAL: pretend eyes",
                  "The wait for a full battery is left out at 0:04 on the clock, and no charging dock is built yet", "Home: site1_test, a real floor plan", trip["real"]["credits"], "a fin tip can go a few centimeters into a wall",
                  "Only for the film, not in the simulator: ", "the soft light in the rooms", "the cord on a hanging lamp", "the sway of the fish"):
        assert words in card
    assert "House 1" not in card and "house 1," not in card and "84 minutes" not in card


def test_pictures_for_the_film_are_drawn_without_words_and_their_note_ends_where_they_do(tmp_path):
    saved_as, _ = day(tmp_path)
    got = scene(saved_as, "--view", "inside", "--look", "home", "--bare", "--frames", "0-59", frames=[0, 30])
    assert [now["caption"] for now in got["frames"].values()] == [[], []]
    assert "wait for a full battery" not in got["card"] and got["card"].count("Simulator, not a committed day.") == 1
    done = run(saved_as, "--view", "inside", "--bare", "--frames", "0-59", "--save", tmp_path / "home.blend")
    assert done.returncode == 0, done.stderr
    assert json.loads((tmp_path / "who.json").read_text(encoding="utf-8"))["kept"] is False


def test_the_floor_plan_credit_is_short_enough_for_an_end_card():
    assert floor_plan_credit(load(REAL_HOME)) == "Floor plan: Swiss Dwellings v3.0.0 by Matthias Standfest and others, Archilyse AG, CC BY 4.0, doi.org/10.5281/zenodo.7788422, changed by us"
    assert floor_plan_credit(handmade(SMALL)) == ""


def test_no_room_light_sits_in_a_strip_against_a_wall(day_film):
    seen = day_film[0]["frames"]["0"]["objects"]
    walls = [o["box"] for n, o in seen.items() if n.startswith("Wall")]
    glows = {n: o["at"] for n, o in seen.items() if n.startswith("RoomGlow")}
    gaps = {n: min(math.hypot(max(b[0] - x, x - b[3], 0), max(b[1] - y, y - b[4], 0)) for b in walls if b[5] > z) for n, (x, y, z) in glows.items()}
    assert glows and {n: round(gap, 3) for n, gap in gaps.items() if gap < 0.15} == {}


def test_the_fish_sway_a_little_and_stay_in_their_tank(day_film):
    spots = np.array([now["fish"] for now in day_film[0]["frames"].values()])
    assert 0.004 < np.ptp(spots, axis=0).max() < 0.04


@pytest.mark.parametrize("what", ["brain", "speed", "ending", "legs", "nest", "light", "look"])
def test_the_check_catches_the_lies_it_once_missed(day_film, what):
    got, trip, words = copy.deepcopy(day_film)
    assert mistakes(got, trip, words=words) == []
    for now in got["frames"].values():
        if what == "speed":
            now["caption"][1] = now["caption"][1].replace("simulator time", "real speed")
        elif what == "ending":
            now["caption"][1] = now["caption"][1].replace("She made it to her nest", "She did not reach her nest")
        elif what == "legs":
            at = now["objects"]["Person0"]["at"]
            now["objects"]["Person0"]["feet"] = [[at[0], at[1] + side, 0.1] for side in (-0.1, 0.1)]
        elif what == "nest":
            now["objects"]["Nest"]["box"][3] += 0.8
        elif what == "look":
            now["objects"]["Person0"]["sweater"], now["objects"]["Person1"]["sweater"] = now["objects"]["Person1"]["sweater"], now["objects"]["Person0"]["sweater"]
    if what == "brain":
        got["card"] = got["card"].replace("Brain: pilot", "Brain: genius_v9")
    if what == "light":
        got["card"] = got["card"].replace("the soft light in the rooms", "nothing")
    found = " ".join(mistakes(got, trip, words=words))
    assert {"brain": "the proof card doesn't say 'pilot.zip", "speed": "the caption says real speed", "ending": "the caption says She did not reach her nest", "legs": "Person0 slides along with stiff legs", "nest": "something hangs on the Nest",
            "light": "the proof card doesn't say 'the soft light in the rooms'", "look": "Person0 doesn't look like person b"}[what] in found


def test_the_camera_plans_its_shots_inside_the_asked_frames():
    asked = [range(300, 600, 15), range(1200, 1500, 15)]
    got = scene(REAL_HOME, "--view", "inside", "--frames", "300-599,1200-1499", frames=[f for part in asked for f in part])
    for part in asked:
        eyes = [(got["frames"][str(f)]["camera"], got["frames"][str(f)]["aim"]) for f in part]
        assert all(len(list(shot)) * 0.5 >= 2 for _, shot in itertools.groupby(eyes))
        assert sum(got["frames"][str(f)]["sees_her"] for f in part) >= 0.9 * len(part)


def test_a_room_where_nothing_moves_looks_the_same_in_two_pictures_in_a_row(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    trip = handmade(SMALL) | {"radius": SMALL}
    trip["path"] = [[1.5, 1.5, 0.3]] * 60
    done = run(write(tmp_path, trip), "--frames", "3-4", "--samples", "4", "--percent", "25", "--out", tmp_path / "film")
    assert done.returncode == 0, done.stderr
    one, two = (np.asarray(Image.open(tmp_path / "film" / f"000{k}.png").convert("RGB"), int) for k in (3, 4))
    assert np.abs(one - two).mean() < 0.02


def test_the_card_lands_next_to_the_pictures_and_the_saved_home(tmp_path):
    done = run(write(tmp_path, handmade(SMALL)), "--frames", "0", "--samples", "1", "--percent", "5", "--out", tmp_path / "film", "--save", tmp_path / "home.blend")
    assert done.returncode == 0, done.stderr
    cards = [(tmp_path / name).read_text(encoding="utf-8") for name in ("film/film.proof.txt", "home.blend.proof.txt")]
    assert cards[0] == cards[1] and all(word in cards[0] for word in ("made by: ", "from: ", "shows: Simulator, not a committed flight. Practice house 1, level 0. Brain: test_brain. Senses: 2 distance sensors. "))
