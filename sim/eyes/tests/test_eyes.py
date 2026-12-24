import ast
import math
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import eyes
import fetch

HERE = Path(__file__).resolve().parent

OFFICIAL_SCORES = {
    "happy.jpg": [-2.5585, -0.6752, -2.0877, 10.2562, -0.7569, 1.2988, -4.4912],
    "neutral.jpg": [-4.2049, -3.0765, -3.7312, 4.3356, 6.9917, -3.0371, 2.5103],
}


@pytest.fixture(scope="module")
def seeing():
    fetch.main()
    return eyes.Eyes()


def photo(name):
    return cv2.imread(str(HERE / name))


def test_every_feeling_maps_to_a_real_label():
    assert set(eyes.TO_LABEL) == set(eyes.FEELINGS)
    assert len(eyes.FEELINGS) == 7
    assert set(eyes.TO_LABEL.values()) <= set(eyes.LABELS) - {"no_face"}


def test_plain_gray_image_has_no_face(seeing):
    gray = np.full((480, 640, 3), 128, np.uint8)
    assert seeing.label(gray) == "no_face"
    assert seeing.feeling(gray) is None
    assert seeing.scores(gray) is None
    assert seeing.sense(gray) == ("no_face", "gone", 0.0, 0.0, 0.0)


@pytest.mark.parametrize("name", ["happy", "neutral"])
def test_a_clear_face_gets_its_label(seeing, name):
    assert seeing.label(photo(f"{name}.jpg")) == name


@pytest.mark.parametrize("name", OFFICIAL_SCORES)
def test_raw_scores_match_the_official_opencv_zoo_code(seeing, name):
    assert np.allclose(seeing.scores(photo(name)), OFFICIAL_SCORES[name], atol=1e-2)


def test_reading_never_saves_or_touches_the_network(seeing, leaves_no_trace):
    image = photo("happy.jpg")

    with leaves_no_trace():
        label = seeing.label(image)
        pair = seeing.see(image)
        sensed = seeing.sense(image)
    assert label == "happy"
    assert pair == ("happy", "facing")
    assert sensed[:2] == ("happy", "facing")


@pytest.mark.parametrize(("name", "allowed"), [
    ("eyes.py", {"math", "pathlib", "cv2", "numpy"}),
    ("live.py", {"argparse", "collections", "math", "pathlib", "statistics", "sys", "time", "cv2", "eyes"}),
])
def test_eyes_and_live_only_import_what_they_need(name, allowed):
    imported = set()
    for node in ast.walk(ast.parse((HERE.parent / name).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module.split(".")[0])
    assert imported == allowed


def test_see_a_head_turned_a_quarter_way_either_side_is_looking_away(seeing):
    away = photo("away.jpg")
    assert [seeing.see(image)[1] for image in (away, cv2.flip(away, 1))] == ["looking_away"] * 2


def test_slots_keep_their_order():
    assert eyes.SLOT_FEELINGS == ("happy", "sad", "neutral", "no_face")
    assert eyes.slots("sad", "gone") == [0, 1, 0, 0, 0, 0, 0, 1]
    assert eyes.slots("happy", "facing") == [1, 0, 0, 0, 1, 0, 0, 0]
    assert eyes.slots("no_face", "waving") == [0, 0, 0, 1, 0, 0, 1, 0]


def test_a_missing_half_gives_zeros():
    assert eyes.slots(None, None) == [0.0] * 8
    assert eyes.slots("neutral", None) == [0, 0, 1, 0, 0, 0, 0, 0]
    assert eyes.slots(None, "looking_away") == [0, 0, 0, 0, 0, 1, 0, 0]



def test_an_unknown_word_is_refused():
    with pytest.raises(ValueError):
        eyes.slots("angry", "facing")
    with pytest.raises(ValueError):
        eyes.slots("happy", "dancing")


def test_slot_feelings_are_the_same_words_as_labels():
    assert set(eyes.SLOT_FEELINGS) == set(eyes.LABELS)


def padded(image, left=0, right=0):
    return cv2.copyMakeBorder(image, 0, 0, left, right, cv2.BORDER_CONSTANT, value=(128, 128, 128))


def test_field_of_view_follows_from_the_diagonal_in_the_guide():
    across = 2 * math.degrees(math.atan(math.tan(math.radians(66.5 / 2)) * 0.8))
    assert abs(eyes.FOV_DEG - across) < 0.05



def test_sense_of_a_face_in_the_middle_points_straight_ahead(seeing):
    label, doing, sin, cos, meters = seeing.sense(photo("happy.jpg"))
    assert (label, doing) == ("happy", "facing")
    assert abs(sin) < 0.2
    assert cos > 0.9
    assert meters > 0



def test_the_bearing_is_positive_on_belfys_left_and_negative_on_her_right(seeing):
    assert seeing.sense(padded(photo("happy.jpg"), left=200))[2] < 0
    assert seeing.sense(padded(photo("happy.jpg"), right=200))[2] > 0


def test_half_the_size_is_about_twice_as_far(seeing):
    big = photo("happy.jpg")
    small = np.full_like(big, 128)
    small[120:360, 120:360] = cv2.resize(big, (240, 240), interpolation=cv2.INTER_AREA)
    assert 1.8 < seeing.sense(small)[4] / seeing.sense(big)[4] < 2.2


def test_distance_follows_the_box_height_not_the_width():
    narrow = np.array([100, 50, 80, 200], float)
    wide = np.array([100, 50, 160, 200], float)
    tall = np.array([100, 50, 80, 400], float)
    assert eyes.where_of(narrow, 640)[2] == pytest.approx(eyes.where_of(wide, 640)[2])
    assert eyes.where_of(narrow, 640)[2] == pytest.approx(2 * eyes.where_of(tall, 640)[2])


def test_see_a_head_turned_all_the_way_to_the_side_is_not_gone(seeing):
    assert seeing.see(photo("side.jpg")) != ("no_face", "gone")
    assert seeing.see(photo("side.jpg"))[1] == "looking_away"


def test_see_an_empty_room_is_still_gone(seeing):
    assert seeing.see(photo("room.jpg")) == ("no_face", "gone")


def test_a_smiling_face_turned_all_the_way_to_the_side_is_not_called_sad(seeing):
    assert seeing.see(photo("side_smile.jpg"))[0] == "neutral"



def test_a_turn_exactly_at_the_feel_limit_is_already_neutral(seeing, monkeypatch):
    monkeypatch.setattr(eyes, "FEEL_LIMIT", seeing.turn(photo("side_smile.jpg")))
    assert seeing.see(photo("side_smile.jpg"))[0] == "neutral"
