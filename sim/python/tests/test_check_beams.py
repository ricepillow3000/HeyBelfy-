import copy
import json
import math
import pathlib
import sys

import pytest
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import beam_story as story
import beam_words
import check_beams
import make_beam_film
from beam_flights import made_up, scene_of, sensors


@pytest.fixture
def film(tmp_path):
    """A small honest film: 5 seconds of a made-up flight with a lost reading, an empty one, a turn, something close and a reflex."""
    steps = 200
    heard = [[round(2.5 - 0.012 * k, 4), round(1.4 - 0.004 * k, 4)] for k in range(steps)]
    heard[110], heard[115] = ["lost", 1.0], ["empty", 1.0]
    changes = {"path": [[1 + 0.005 * k, 2 + 0.002 * k, 0.4 + 0.006 * k] for k in range(steps)], "speed": [0.054] * steps, "heard": heard, "modes": ["forward"] * 180 + ["reflex"] * 20}
    file, table = made_up(tmp_path, steps=steps, **changes), tmp_path / "table.json"
    table.write_text(json.dumps({"nose": {"rows": [{"hard_hits": 0}] * 19 + [{"hard_hits": 1}]}}))
    flight, stretches = story.load(file), [(0, 100), (100, 195)]
    pictures = scene_of(flight, stretches, 3)
    for k, said in enumerate(pictures):
        said |= beam_words.write(Image.new("RGB", (192, 108)), flight, said["at"], k, 3)[1]
    ending = beam_words.close(Image.new("RGB", (192, 108)), story.ending(table))[1]["words"]
    return make_beam_film.record(file, table, stretches, 3, (192, 108), pictures, ending)


def lies(film):
    return check_beams.lies(json.loads(json.dumps(film)))


def test_an_honest_film_passes(film):
    assert lies(film) == []


def turned(beam, by):
    (x, y, _), long = beam["from"], math.dist(beam["from"], beam["to"])
    aim = math.atan2(beam["to"][1] - y, beam["to"][0] - x) + by
    beam["to"] = [x + long * math.cos(aim), y + long * math.sin(aim), beam["to"][2]]


def longer(beam, by):
    beam["to"] = [a + (b - a) * by for a, b in zip(beam["from"], beam["to"])]


def made_up_hit(p):
    p[110]["beams"][0] |= {"hit": True, "end_light": p[110]["beams"][0]["to"], "strength": 0.7}


LIES = {
    "a beam 5 cm too long": (lambda p: longer(p[120]["beams"][0], 1 + 0.05 / 1.06), "long"),
    "a beam 2 degrees off": (lambda p: turned(p[50]["beams"][0], math.radians(2)), "points"),
    "a wide cone of light": (lambda p: p[50]["beams"][1].update(thick_m=1.4), "thin line"),
    "a hit where the reading was lost": (lambda p: made_up_hit(p), "lost"),
    "an old number where the reading was lost": (lambda p: p[110]["words"].update(ahead="1.2 m"), "ahead"),
    "a nicer speed": (lambda p: p[120]["words"].update(speed="14.0"), "speed"),
    "a line that says the beam made her turn": (lambda p: p[170]["words"].update(doing="Something close, turning"), "line"),
    "a beam that stops in empty air": (lambda p: p[120]["beams"][0].update(gap_m=0.3), "empty air"),
    "her body in the wall": (lambda p: p[120].update(room_m=0.25), "cuts into"),
    "words that don't agree with the number": (lambda p: p[60]["words"].update(doing="Something close"), "disagree"),
    "clear next to something close": (lambda p: p[170]["words"].update(doing="Path is clear"), "disagree"),
    "a wrong number while the legend shows": (lambda p: p[5]["words"].update(ahead="3 m+"), "ahead"),
    "a legend that stays": (lambda p: p[150]["words"].update(legend=p[3]["words"]["legend"]), "legend"),
    "a kinder line": (lambda p: p[190]["words"].update(doing="Path is clear"), "line"),
    "no speed-up on one picture": (lambda p: p[150]["words"].pop("steady"), "speed-up"),
    "a slower speed-up than the true one": (lambda p: p[150]["words"].update(steady="Simulator, 1x speed"), "speed-up"),
    "a guess sold as real": (lambda p: p[150]["words"].update(steady="Simulator, 3x real speed"), "still a guess"),
    "the second sensor drawn like she has it": (lambda p: p[150]["beams"][1].update(dashed=False), "dashed"),
    "a beam missing": (lambda p: p[150]["beams"].pop(), "beams"),
    "a third beam": (lambda p: p[150]["beams"].append({**p[150]["beams"][0], "name": "right"}), "beams"),
    "blue light close by": (lambda p: p[180]["beams"][0].update(color=[0.07, 0.34, 1.0]), "color"),
    "the end light somewhere else": (lambda p: p[120]["beams"][0].update(end_light=[0, 0, 1.25]), "light"),
    "her a hand to the left": (lambda p: p[120]["her"].__setitem__(1, p[120]["her"][1] + 0.1), "she is"),
    "her drawn smaller": (lambda p: p[120].update(her_size_m=0.6), "size"),
    "a picture left out": (lambda p: p.pop(77), "pictures"),
    "two pictures swapped": (lambda p: p.__setitem__(slice(60, 62), p[60:62][::-1]), "moment"),
    "words over her": (lambda p: p[130].update(her_box=[0.4, 0.7, 0.6, 0.95]), "cover"),
    "a legend that says she has both": (lambda p: p[3]["words"]["legend"].__setitem__(1, ["Second sensor", "She has it now"]), "legend"),
}


@pytest.mark.parametrize("name", LIES)
def test_a_planted_lie_is_caught(film, name):
    plant, word = LIES[name]
    told = copy.deepcopy(film)
    plant(told["pictures"])
    found = lies(told)
    assert found and any(word in lie for lie in found), found


def test_a_prettier_ending_is_caught(film):
    told = copy.deepcopy(film)
    told["ending"]["ending"][1][0] = "0"
    assert any("end card" in lie for lie in lies(told))


def test_an_ending_that_hides_the_simulator_is_caught(film):
    told = copy.deepcopy(film)
    del told["ending"]["steady"]
    assert any("end card" in lie for lie in lies(told))


def test_sliding_along_a_wall_is_told_even_when_the_flight_says_no_touch(tmp_path):
    flight = story.load(made_up(tmp_path, steps=60, boxes=[[0, 2.36, 9, 2.5]]))
    assert make_beam_film.closest(flight, [(0, 60)]) == pytest.approx(0.011, abs=1e-6)
    assert make_beam_film.closest(flight._replace(path=[[1, 2.02, 0]] * 60), [(0, 60)]) < 0


def test_a_flight_changed_after_the_film_is_caught(film):
    file = pathlib.Path(film["flight"])
    file.write_text(file.read_text() + " ")
    assert any("changed" in lie for lie in lies(film))


def test_a_sensor_that_was_off_has_no_beam(film, tmp_path):
    trip = json.loads(pathlib.Path(film["flight"]).read_text())
    flight = made_up(tmp_path, steps=200, **{**trip, "sensors": sensors(left=False), "heard": [[a, "off"] for a, _ in trip["heard"]]})
    told = copy.deepcopy(film) | {"flight_sha256": make_beam_film.sha(flight)}
    assert any("beams" in lie for lie in lies(told))
