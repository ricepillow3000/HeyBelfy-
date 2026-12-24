import json
import math
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import beam_story as story
from beam_flights import made_up, sensors


def flown(folder, **changes):
    return story.load(made_up(folder, **changes))


def test_she_has_her_nose_sensor_now_and_the_left_one_is_coming(tmp_path):
    nose, left = flown(tmp_path).sensors
    assert (nose.left_deg, nose.reach_m, nose.works, nose.on) == (0, 3.0, True, True)
    assert (left.left_deg, left.reach_m, left.works, left.on) == (28, 3.0, False, True)
    assert not flown(tmp_path, sensors=sensors(left=False)).sensors[1].on


def test_only_a_number_is_a_hit(tmp_path):
    nose = flown(tmp_path, heard=[["lost", "off"], ["empty", 2.0], [0.0, 2.0], *[[1.5, 2.0]] * 57]).sensors[0]
    assert [story.hit(nose, k) for k in range(4)] == [None, None, 0.0, 1.5]


def test_a_flight_in_the_old_words_is_refused(tmp_path):
    file = made_up(tmp_path)
    old = json.loads(file.read_text())
    del old["heard"]
    file.write_text(json.dumps(old))
    with pytest.raises(SystemExit, match="heard"):
        story.load(file)


@pytest.mark.parametrize("speed,first,steps", [(3, 100, [100, 101, 102, 103]), (1, 100, [100, 100 + 1 / 3, 100 + 2 / 3, 101]), (4, 0, [0, 4 / 3, 8 / 3, 4])])
def test_every_picture_knows_its_moment_in_the_flight(speed, first, steps):
    assert story.pictures([(first, first + 40)], speed)[0][:4] == pytest.approx(steps)


def test_at_3x_every_picture_is_one_saved_step():
    assert story.pictures([(5, 8), (20, 22)], 3) == [[5, 6, 7], [20, 21]]


def test_moments_are_told_in_flight_seconds_and_only_go_forward(tmp_path):
    flew = flown(tmp_path, steps=2200)
    assert story.moments("97.5-142.5,200-210", flew) == [(975, 1425), (2000, 2100)]
    for wrong in ("200-210,97.5-142.5", "75-87,80-90", "75-87,75-87", "75-75", "87-75", "200-220"):
        with pytest.raises(SystemExit, match="go forward"):
            story.moments(wrong, flew)


@pytest.mark.parametrize("speed", [0.5, 13, math.nan])
def test_a_film_too_slow_or_too_fast_to_be_fair_is_refused(speed):
    with pytest.raises(SystemExit, match="1 to 12 times"):
        story.pictures([(0, 40)], speed)


SCENE = {"her": (1.1, 2.0, 1.0), "turn": 0.0, "size": 0.698, "room": 0.6, "gaps": [0.0, 0.03]}


def test_a_scene_that_shows_the_flight_is_drawn(tmp_path):
    assert story.misdrawn(flown(tmp_path), 10, **SCENE) == []


@pytest.mark.parametrize("wrong,said", [({"her": (1.11, 2.0, 1.0)}, "where"), ({"her": (math.nan, 2.0, 1.0)}, "where"), ({"turn": 0.02}, "where"), ({"size": 0.3}, "size"), ({"room": 0.3}, "cuts into"), ({"gaps": [0.0, 0.1]}, "empty air"), ({"gaps": [math.nan]}, "empty air")])
def test_a_scene_that_is_not_the_flight_is_never_drawn(tmp_path, wrong, said):
    [told] = story.misdrawn(flown(tmp_path), 10, **SCENE | wrong)
    assert said in told


def test_the_numbers_are_the_saved_ones_at_that_step(tmp_path):
    heard = [[1.52, 2.0]] * 30 + [["lost", 2.0], ["empty", 2.0]] + [[1.38, 2.0]] * 28
    flew = flown(tmp_path, heard=heard, speed=[0.1] * 31 + [0.136] * 29)
    assert [story.words(flew, at)["speed"] for at in (29.9, 30, 31, 33)] == ["10.0", "10.0", "13.6", "13.6"]
    assert [story.words(flew, at)["ahead"] for at in (29.9, 30, 31, 33)] == ["1.5 m", "lost", "3 m+", "1.4 m"]


def line(folder, at=45, **changes):
    return story.words(flown(folder, **changes), at)["doing"]


def test_the_line_says_what_she_does(tmp_path):
    near = {"heard": [[1.5, 2.0]] * 20 + [[0.7, 2.0]] * 40}
    assert line(tmp_path) == "Clear ahead"
    assert line(tmp_path, heard=[["empty", "empty"]] * 60) == "Clear ahead"
    assert line(tmp_path, heard=[["lost", 2.0]] * 60) == "No reading"
    assert line(tmp_path, **near) == "Something close"
    assert line(tmp_path, **near, modes=["forward"] * 45 + ["reflex"] * 15) == "Backing off"
    assert line(tmp_path, modes=["reflex"] * 60) == "Backing off"


def test_the_line_counts_her_left_sensor_only_when_it_is_on(tmp_path):
    assert line(tmp_path, heard=[[2.0, 0.5]] * 60) == "Something on her left"
    assert line(tmp_path, heard=[[2.0, "off"]] * 60, sensors=sensors(left=False)) == "Clear ahead"


def test_the_line_comes_from_one_saved_step_only(tmp_path):
    bursts = ["reflex"] * 40 + ["idle"] * 20
    assert [line(tmp_path, at, heard=[[0.5, 2.0]] * 60, modes=bursts) for at in (39, 40)] == ["Backing off", "Something close"]


def test_the_words_and_numbers_change_together_five_times_a_second():
    held = story.held([(0, 20), (50, 60)], 3)
    assert held == [0] * 6 + [6] * 6 + [12] * 6 + [18] * 2 + [50] * 6 + [56] * 4
    assert len(story.held([(0, 30)], 1)) == 90 and len(set(story.held([(0, 30)], 1))) == 15


def test_the_line_always_agrees_with_the_number_beside_it(tmp_path):
    heard = [[m, 2.0] for m in (0.6, 2.7, "lost", 0.94, 0.96, "empty", 0.6, 2.7, "lost", 0.3)] * 6
    flew = flown(tmp_path, heard=heard)
    said = {story.words(flew, k)["ahead"]: story.words(flew, k)["doing"] for k in range(60)}
    assert said == {"0.6 m": "Something close", "2.7 m": "Clear ahead", "lost": "No reading", "0.9 m": "Something close", "1.0 m": "Clear ahead", "3 m+": "Clear ahead", "0.3 m": "Something close"}


def test_the_glow_is_blue_when_far_and_orange_when_close():
    far, close = story.glow(2.5), story.glow(0.4)
    assert far[2] > 2 * far[0] and close[0] > 2 * close[2]
    assert story.glow(3.0) == far and story.glow(0.1) == close and story.glow(None) == story.PALE[0]
    warmth = [story.glow(m)[0] - story.glow(m)[2] for m in (0.4, 0.7, 1.0, 1.3, 1.6, 2.0)]
    assert warmth == sorted(warmth, reverse=True)


def test_the_steady_line_tells_the_speed_up():
    assert story.steady(3) == "Simulator, 3x speed"
    assert story.steady(1) == "Simulator, 1x speed"


def test_the_legend_says_what_she_has_and_what_is_coming(tmp_path):
    assert story.legend(flown(tmp_path)) == [(True, "Distance sensor", "She has it now"), (False, "Second sensor", "Coming next")]


def test_the_speed_up_is_the_lowest_one_where_she_is_seen_moving(tmp_path):
    def pace(meters_a_second, turn=0.0, stretches=((0, 300),)):
        return story.pace(flown(tmp_path, steps=600, path=[[0.1 * k * meters_a_second, 0, 0.1 * k * turn] for k in range(600)]), stretches)
    assert pace(0.14) == 1
    assert pace(0.03) == 3
    assert pace(0.03, turn=0.2) == 2
    assert pace(0.0) == 12


def test_every_stretch_counts_for_the_speed_up(tmp_path):
    path = [[0.02 * k, 0, 0] for k in range(300)] + [[6 + 0.003 * k, 0, 0] for k in range(300)]
    flew = flown(tmp_path, steps=600, path=path)
    assert story.pace(flew, [(0, 200)]) == 1
    assert story.pace(flew, [(0, 200), (300, 600)]) == 3


def table(folder, **rows):
    file = folder / "table.json"
    file.write_text(json.dumps({"home": "x", "hard_is_over_m_s": 0.06, **{name: {"flights": 99, "rows": [{"soft_touches": soft, "hard_hits": hard} for soft, hard in flown]} for name, flown in rows.items()}}))
    return file


def test_the_ending_is_counted_from_every_flight_in_the_table(tmp_path):
    assert story.ending(table(tmp_path, nose=[(1, 0), (3, 2), (2, 0)], both=[(1, 1), (9, 0)])) == [("5", "simulated flights"), ("All", "had soft bumps"), ("2", "had a hard hit"), ("", "The real Belfy hasn't flown yet.")]
    assert story.ending(table(tmp_path, nose=[(1, 0), (0, 0)]))[1] == ("1", "had soft bumps")
    assert story.ending(table(tmp_path, nose=[(1, 0)]))[0] == ("1", "simulated flight")
    with pytest.raises(SystemExit, match="no flights"):
        story.ending(table(tmp_path))
