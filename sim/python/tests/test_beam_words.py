import json
import pathlib
import sys

import pytest
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import beam_camera
import beam_story as story
import beam_words
from beam_flights import made_up

SHAPES = {"wide": (960, 540), "tall": (540, 960)}


@pytest.fixture(params=SHAPES)
def blank(request):
    return Image.new("RGB", SHAPES[request.param], (150, 140, 130))


@pytest.fixture
def flight(tmp_path):
    return story.load(made_up(tmp_path, steps=600))


def test_the_numbers_always_show_and_the_opening_words_come_before_the_legend(blank, flight):
    opening, first, later = (beam_words.write(blank, flight, k, k, 3)[1]["words"] for k in (0, 60, 200))
    assert opening.pop("opening") == "Her nose sensor sees what's ahead."
    assert opening == later
    assert first.pop("legend") == [["Distance sensor", "She has it now"], ["Second sensor", "Coming next"]]
    assert first == later == {"steady": "Simulator, 3x speed", "speed": "10.0", "ahead": "1.5 m", "doing": "Clear ahead"}


def test_the_words_change_the_picture_and_stay_off_her_part_of_it(blank, flight):
    left, top, right, bottom = beam_camera.FREE[blank.width > blank.height]
    for at in (0, 60, 200):
        picture, said = beam_words.write(blank, flight, at, at, 3)
        assert picture.tobytes() != blank.tobytes()
        for x0, y0, x1, y1 in said["boxes"]:
            assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1
            assert y1 <= top or y0 >= bottom
        hers = tuple(round(edge * side) for edge, side in zip((left, top, right, bottom), blank.size * 2))
        assert picture.crop(hers).tobytes() == blank.crop(hers).tobytes()


def test_tall_words_stay_where_phone_apps_do_not_cover_them(flight):
    for at in (0, 60, 200):
        for x0, y0, x1, y1 in beam_words.write(Image.new("RGB", SHAPES["tall"]), flight, at, at, 3)[1]["boxes"]:
            assert x0 > 0.07 and x1 < 0.93 and y0 > 0.12 and y1 < 0.78


def test_the_card_never_moves_when_the_words_change(blank, tmp_path):
    lost = story.load(made_up(tmp_path, steps=600, heard=[["lost", 2.0]] * 300 + [["empty", 0.5]] * 300))
    boxes = [beam_words.write(blank, lost, at, at, 3)[1]["boxes"] for at in (250, 500)]
    assert boxes[0] == boxes[1]


def test_the_ending_shows_the_tables_numbers(blank, tmp_path):
    table = tmp_path / "table.json"
    table.write_text(json.dumps({"nose": {"rows": [{"soft_touches": 1, "hard_hits": 0}] * 39 + [{"soft_touches": 1, "hard_hits": 2}]}}))
    picture, said = beam_words.close(blank, story.ending(table), "Floor plan: Somebody, CC BY 4.0, changed by us")
    assert said["words"] == {"steady": "Simulator", "ending": [["40", "simulated flights"], ["All", "had soft bumps"], ["1", "had a hard hit"], ["", "The real Belfy hasn't flown yet."]], "credit": "Floor plan: Somebody, CC BY 4.0, changed by us"}
    assert picture.size == blank.size and picture.tobytes() != blank.tobytes()
