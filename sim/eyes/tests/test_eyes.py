import ast
import builtins
import math
import socket
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import eyes
import fetch

HERE = Path(__file__).resolve().parent
EYES_DIR = HERE.parent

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


def test_smiling_photo_is_happy(seeing):
    assert seeing.label(photo("happy.jpg")) == "happy"


def test_neutral_photo_is_neutral(seeing):
    assert seeing.label(photo("neutral.jpg")) == "neutral"


@pytest.mark.parametrize("name", OFFICIAL_SCORES)
def test_raw_scores_match_the_official_opencv_zoo_code(seeing, name):
    assert np.allclose(seeing.scores(photo(name)), OFFICIAL_SCORES[name], atol=1e-2)


def test_reading_never_saves_or_touches_the_network(seeing, monkeypatch):
    image = photo("happy.jpg")

    def refuse(*args, **kwargs):
        raise AssertionError("eyes must never save a photo or touch the network")

    with monkeypatch.context() as patch:
        for owner, name in (
            (socket.socket, "connect"),
            (builtins, "open"),
            (cv2, "imwrite"),
            (cv2, "FileStorage"),
            (cv2, "VideoWriter"),
            (np, "save"),
            (Path, "write_bytes"),
            (Path, "write_text"),
        ):
            patch.setattr(owner, name, refuse)
        label = seeing.label(image)
        pair = seeing.see(image)
        sensed = seeing.sense(image)
    assert label == "happy"
    assert pair == ("happy", "facing")
    assert sensed[:2] == ("happy", "facing")


def test_eyes_only_imports_math_pathlib_cv2_and_numpy():
    tree = ast.parse((EYES_DIR / "eyes.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module.split(".")[0])
    assert imported == {"math", "pathlib", "cv2", "numpy"}


def test_doings_are_the_agreed_four_in_order():
    assert eyes.DOINGS == ("facing", "looking_away", "waving", "gone")


def test_turn_limit_is_a_sane_number():
    assert 0 < eyes.TURN_LIMIT < 2


def test_see_a_smiling_face_looking_at_the_camera(seeing):
    assert seeing.see(photo("happy.jpg")) == ("happy", "facing")


def test_see_a_plain_image_is_gone(seeing):
    gray = np.full((480, 640, 3), 128, np.uint8)
    assert seeing.see(gray) == ("no_face", "gone")


def test_see_a_head_turned_a_quarter_way_is_looking_away(seeing):
    assert seeing.see(photo("away.jpg"))[1] == "looking_away"


def test_see_never_says_waving(seeing):
    for image in (photo("happy.jpg"), photo("neutral.jpg"), photo("away.jpg")):
        assert seeing.see(image)[1] != "waving"


def test_see_a_head_turned_the_other_way_is_looking_away_too(seeing):
    assert seeing.see(cv2.flip(photo("away.jpg"), 1))[1] == "looking_away"


def test_slots_keep_their_order():
    assert eyes.SLOT_FEELINGS == ("happy", "sad", "neutral", "no_face")
    assert eyes.slots("sad", "gone") == [0, 1, 0, 0, 0, 0, 0, 1]
    assert eyes.slots("happy", "facing") == [1, 0, 0, 0, 1, 0, 0, 0]
    assert eyes.slots("no_face", "waving") == [0, 0, 0, 1, 0, 0, 1, 0]


def test_a_missing_half_gives_zeros():
    assert eyes.slots(None, None) == [0.0] * 8
    assert eyes.slots("neutral", None) == [0, 0, 1, 0, 0, 0, 0, 0]
    assert eyes.slots(None, "looking_away") == [0, 0, 0, 0, 0, 1, 0, 0]


def test_every_pair_has_one_one_in_each_half():
    for label in eyes.SLOT_FEELINGS:
        for doing in eyes.DOINGS:
            result = eyes.slots(label, doing)
            assert len(result) == 8
            assert sum(result[:4]) == 1 and sum(result[4:]) == 1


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


def test_sense_of_a_plain_image_is_all_zeros(seeing):
    gray = np.full((480, 640, 3), 128, np.uint8)
    assert seeing.sense(gray) == ("no_face", "gone", 0.0, 0.0, 0.0)


def test_sense_of_a_face_in_the_middle_points_straight_ahead(seeing):
    label, doing, sin, cos, meters = seeing.sense(photo("happy.jpg"))
    assert (label, doing) == ("happy", "facing")
    assert abs(sin) < 0.2
    assert cos > 0.9
    assert meters > 0


def test_a_face_on_belfys_right_has_a_negative_bearing(seeing):
    assert seeing.sense(padded(photo("happy.jpg"), left=200))[2] < 0


def test_a_face_on_belfys_left_has_a_positive_bearing(seeing):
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


def test_a_face_looking_straight_at_her_keeps_its_feeling(seeing):
    assert seeing.see(photo("happy.jpg"))[0] == "happy"


def test_a_turn_exactly_at_the_feel_limit_is_already_neutral(seeing, monkeypatch):
    monkeypatch.setattr(eyes, "FEEL_LIMIT", seeing.turn(photo("side_smile.jpg")))
    assert seeing.see(photo("side_smile.jpg"))[0] == "neutral"
