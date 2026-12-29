import json
import pathlib
import sys
from unittest import mock

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import beam_story as story
from beam_flights import made_up

with mock.patch.dict(sys.modules, {"PIL": mock.MagicMock()}):
    import beam_words

OPENING = {(1920, 1080): ["Her nose sensor sees what's ahead."], (1080, 1920): ["Her nose sensor", "sees what's ahead."]}


@pytest.fixture(params=OPENING)
def size(request):
    return request.param


def sheet(size):
    return mock.MagicMock(width=size[0], height=size[1], size=size)


def does(work):
    return mock.MagicMock(side_effect=work)


def written(size, draw):
    """What gets written on a picture of this size and where, from a Pillow that only takes notes."""
    pen, whole = mock.MagicMock(), sheet(size)
    image = mock.MagicMock(new=does(lambda *asked: sheet(asked[1])), fromarray=does(lambda _: whole), alpha_composite=does(lambda *_: mock.MagicMock(convert=does(lambda _: whole))))
    shade, face = mock.MagicMock(enhance=does(lambda _: whole)), mock.MagicMock(getlength=does(lambda words: 10 * len(words)))
    with mock.patch.multiple(beam_words, Image=image, ImageDraw=pen, ImageEnhance=mock.MagicMock(Brightness=does(lambda _: shade)), ImageFont=mock.MagicMock(truetype=does(lambda *_: face))):
        draw(np.zeros((size[1], size[0], 3), np.uint8))
    return [(words, round(x), round(y)) for (x, y), words, *_ in (call.args for call in pen.Draw.return_value.text.call_args_list)]


def test_the_card_shows_the_saved_numbers_each_above_its_own_caption(size, tmp_path):
    flight = story.load(made_up(tmp_path, steps=600, speed=[0.123] * 600, heard=[[0.71, 2.0]] * 600))
    said = written(size, lambda raw: beam_words.write(raw, flight, 200, 200, 3))
    assert [words for words, *_ in said] == ["Simulator, 3x speed", "12.3", "cm a second", "0.7 m", "ahead", "Something close"]
    assert said[1][1] == said[2][1] != said[3][1] == said[4][1] and said[1][2] < said[2][2] and said[3][2] < said[4][2]


def test_a_lost_reading_is_told_as_lost(size, tmp_path):
    flight = story.load(made_up(tmp_path, heard=[["lost", 2.0]] * 60))
    assert [words for words, *_ in written(size, lambda raw: beam_words.write(raw, flight, 30, 200, 2))] == ["Simulator, 2x speed", "10.0", "cm a second", "lost", "reading", "No reading"]


def test_a_stranger_first_reads_what_the_beam_is_and_then_which_sensor_is_coming(size, tmp_path):
    flight = story.load(made_up(tmp_path, steps=600))
    first, later, last = ([words for words, *_ in written(size, lambda raw, k=k: beam_words.write(raw, flight, k, k, 3))][6:] for k in (0, 60, 156))
    assert (first, later, last) == (OPENING[size], ["Distance sensor", "She has it now", "Second sensor", "Coming next"], [])


def test_the_end_card_shows_the_counts_from_the_table_and_thanks_for_the_floor_plan(size, tmp_path):
    table = tmp_path / "table.json"
    table.write_text(json.dumps({"nose": {"rows": [{"soft_touches": 1, "hard_hits": 0}] * 39 + [{"soft_touches": 1, "hard_hits": 2}]}}))
    said = written(size, lambda raw: beam_words.close(raw, story.ending(table), "Floor plan: Somebody, CC BY 4.0"))
    assert [words for words, *_ in said] == ["Simulator", "40", "simulated flights", "All", "had soft bumps", "1", "had a hard hit", "The real Belfy hasn't flown yet.", "Floor plan: Somebody, CC BY 4.0"]
    assert all(number[1] == words[1] and number[2] < words[2] for number, words in zip(said[1:7:2], said[2:7:2]))


def test_the_film_melts_into_the_end_card_and_stays_there(tmp_path):
    flight, card = story.load(made_up(tmp_path)), np.full((2, 2, 3), 240, np.uint8)
    with mock.patch.multiple(beam_words, write=lambda raw, *_: raw + 1, close=lambda *_: card), mock.patch.object(story, "ending"):
        raws, done = zip(*beam_words.film(iter([card // 2] * 4), flight, None, [(0, 4)], 3))
        with pytest.raises(SystemExit, match="every moment"):
            list(beam_words.film(iter([card] * 3), flight, None, [(0, 4)], 3))
    assert [raw is not None for raw in raws] == [True] * 4 + [False] * 90
    assert [int(picture.max()) for picture in done[:4]] == [121] * 4 and 121 < done[4].max() < done[8].max() < 240
    assert all((picture == card).all() for picture in done[15:])
