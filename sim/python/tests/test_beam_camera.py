import math
import pathlib
import sys

import numpy as np
import pytest

SIM = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SIM / "blender"))
import beam_camera as camera
import beam_story as story
from beam_flights import project, repo_flight
from plan_house import as_home

WIDE, TALL = 16 / 9, 9 / 16


@pytest.fixture(scope="module")
def flight(tmp_path_factory):
    return repo_flight(tmp_path_factory.mktemp("flight"))


@pytest.fixture(scope="module", params=[WIDE, TALL], ids=["wide", "tall"])
def shots(request, flight):
    [at] = story.pictures([(300, 540)], 3)
    return request.param, at, camera.plan(as_home(flight.home, "inside"), flight, [at], request.param)


def test_something_between_hides_her():
    wall = np.array([[1.0, -1, 0, 1.1, 1, 2.5]])
    assert not camera.clear(np.array([0.0, 0, 1]), np.array([2.0, 0, 1]), wall)
    assert camera.clear(np.array([0.0, 0, 1]), np.array([0.9, 0, 1]), wall)


def test_every_picture_has_a_camera(shots):
    _, at, planned = shots
    assert len(planned) == len(at)


def test_she_and_the_start_of_her_beam_stay_in_the_free_part_of_the_picture(shots, flight):
    aspect, at, planned = shots
    left, top, right, bottom = camera.FREE[aspect > 1]
    for k, view in zip(at, planned):
        her, end = camera.her_and_end(flight, k)
        across, down = project(view, her, aspect)
        assert left < across < right and top < down < bottom
        ahead = (end - her) / math.dist(end, her)
        across, down = project(view, her + ahead * min(math.dist(end, her), flight.radius + 0.75), aspect)
        assert 0 < across < 1 and 0 < down < 1


def test_nothing_stands_between_the_camera_and_her(shots, flight):
    _, at, planned = shots
    boxes = camera.solids(as_home(flight.home, "inside"))
    seen = [camera.clear(np.array(view.eye), camera.her_and_end(flight, k)[0], boxes) for k, view in zip(at, planned)]
    assert np.mean(seen) > 0.95


def test_the_camera_stands_still_inside_a_shot_so_only_she_moves(shots):
    _, _, planned = shots
    assert len(set(planned)) == len({view.shot for view in planned}) > 1


def test_she_is_big_enough_to_love_on_a_phone(shots, flight):
    aspect, _, planned = shots
    width = [2 * flight.radius / math.hypot(*view.aim) * view.lens / camera.SENSOR for view in planned]
    assert np.mean(width) > (0.16 if aspect > 1 else 0.3)


def test_the_wide_camera_keeps_people_off_her_beam(flight):
    [at], aspect = story.pictures([(300, 540)], 3), WIDE
    planned = camera.plan(as_home(flight.home, "inside"), flight, [at], aspect)
    home, view = as_home(flight.home, "inside"), planned[0]
    x, y = (0.7 * np.array(view.eye) + 0.3 * camera.her_and_end(flight, at[0])[1])[:2]
    home["people"] = [{"rect": [x - 0.25, y - 0.25, x + 0.25, y + 0.25]}]
    person, again = np.array([[x - 0.25, y - 0.25, 0, x + 0.25, y + 0.25, 1.8]]), camera.plan(home, flight, [at], aspect)
    assert not camera.clear(np.array(view.eye), camera.her_and_end(flight, at[0])[1], person)
    seen = [camera.clear(np.array(v.eye), her + share * (end - her), person) for k, v in zip(at, again) for her, end in [camera.her_and_end(flight, k)] for share in (0.3, 0.6, 0.9)]
    assert np.mean(seen) > 0.9


def test_we_mostly_see_her_face(shots, flight):
    _, at, planned = shots
    turned = []
    for k, view in zip(at, planned):
        (x, y, turn), eye = camera.spot_of(flight, k), view.eye
        turned.append(abs(math.remainder(math.atan2(eye[1] - y, eye[0] - x) - turn, math.tau)))
    assert np.mean(np.degrees(turned) < 105) > 0.7
