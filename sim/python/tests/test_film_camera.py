import json
import math
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "blender"))
import film_camera

HIGH, SAMPLES = 1.25, 60


def home(path, people=(), furniture=(), nest=(0.7, 0.7), events=()):
    """One made up 7 by 6 m room, only for tests. path and each person are [x, y, turn] at every step."""
    walls = [[-0.2, -0.2, 7.2, 0, 2.6], [-0.2, 6, 7.2, 6.2, 2.6], [-0.2, 0, 0, 6, 2.6], [7, 0, 7.2, 6, 2.6]]
    return {"rooms": [[0, 0, 7, 6]], "doors": [], "shell": walls, "decor": [], "nest": list(nest), "path": path, "events": list(events),
            "furniture": [{"type": "shelf", "rect": rect, "height": tall} for *rect, tall in furniture],
            "people": [{"pose": "stand", "lift": 0} for _ in people], "walks": [[p[k] for p in people] for k in range(len(path))]}


def event(step, what, **data):
    return {"step": step, "what": what, "data": data}


def shots(day, first=0, last=None):
    steps = len(day["path"])
    return film_camera.plan(day, np.arange(steps) * 3.0, [(first, last or 3 * (steps - 1))])


def at(day, taken, step):
    return next(s for s in taken if s.first <= 3 * step <= s.last), np.array(day["path"][step], float)


def off_face(eye, spot, ahead):
    """How many degrees a face looks away from the camera."""
    return math.degrees(abs(math.remainder(math.atan2(eye[1] - spot[1], eye[0] - spot[0]) - ahead, math.tau)))


def in_the_way(eye, there, boxes):
    line = np.array(eye) + np.linspace(0, 1, SAMPLES)[:, None] * (np.array(there) - eye)
    return any(((line > low) & (line < high)).all(axis=1).any() for low, high in boxes)


def on_screen(shot, spot):
    x, y = film_camera.project(shot, np.array([spot], float))[0]
    return 0 < x < 1 and 0 < y < 1


def share(good):
    good = list(good)
    return sum(good) / len(good)


def turning_day():
    """She flies along a wall, turns and flies back, twice."""
    there = [[1.5 + 0.04 * k, 3.0, 0.0] for k in range(90)]
    back = [[5.1 - 0.04 * k, 3.0, math.pi] for k in range(90)]
    return home((there + back) * 2)


def test_her_face_or_side_is_toward_us_nearly_all_the_time():
    day = turning_day()
    taken = shots(day)
    assert share(off_face(s.eye, her, her[2]) <= 100 for k in range(len(day["path"]) - 1) for s, her in [at(day, taken, k)]) >= 0.95


def nudge_day(turn=0.0):
    """She meets someone who faces her and touches them at step 60. turn spins the whole meeting."""
    c, s = math.cos(turn), math.sin(turn)
    spin = lambda x, y, a: [3.5 + c * x - s * y, 3.0 + s * x + c * y, a + turn]
    path = [spin(-1.6 + 0.018 * min(k, 60), 0, 0.0) for k in range(120)]
    person = [spin(0, 0, -math.pi / 2)] * 120
    return home(path, [person], events=[event(20, "look", person=0), event(60, "nudge", person=0)])


@pytest.mark.parametrize("turn", [0.0, math.pi / 2, math.pi, -math.pi / 2])
def test_a_nudge_shows_both_faces(turn):
    day = nudge_day(turn)
    taken = shots(day)
    person = np.array(day["walks"][0][0])
    for k in range(50, 80):
        s, her = at(day, taken, k)
        assert off_face(s.eye, her, her[2]) <= 100 and off_face(s.eye, person, person[2] - math.pi / 2) <= 80
        assert on_screen(s, [*her[:2], HIGH]) and on_screen(s, [*person[:2], 1.6])


def test_the_dock_and_she_are_in_one_picture_when_she_lands():
    path = [[4.5 - 0.05 * min(k, 60), 3.0, math.pi] for k in range(130)]
    low = [0.7, 2.0, 0.95, 4.0, 0.9]
    day = home(path, furniture=[low], nest=(1.5, 3.0), events=[event(60, "dock", battery=0.2)])
    taken = shots(day)
    for k in range(60, 100):
        s, her = at(day, taken, k)
        rim = [[1.5 + dx, 3.0 + dy, 0.05] for dx, dy in ((-0.28, 0), (0.28, 0), (0, -0.28), (0, 0.28))]
        assert on_screen(s, [*her[:2], HIGH]) and all(on_screen(s, spot) for spot in rim)
        assert min(film_camera.project(s, rim)[:, 1]) > 0.1, "the small line at the bottom covers the dock"
        assert not any(in_the_way(s.eye, spot, [([*low[:2], 0], [*low[2:4], 0.9])]) for spot in rim)


def test_the_big_words_are_told_where_the_dock_and_the_lamps_are_all_the_time():
    day = home([[4.5 - 0.05 * min(k, 60), 3.0, math.pi] for k in range(130)], nest=(1.5, 3.0), events=[event(60, "dock", battery=0.2)])
    day["decor"] = [{"type": "floor_lamp", "rect": [2.0, 5.0, 2.3, 5.3], "height": 1.6}, {"type": "lamp", "on": 0, "height": 0.9}]
    day["furniture"] = [{"type": "hanging_lamp", "rect": [3.0, 4.0, 3.4, 4.4], "height": 0.3, "lift": 1.49}]
    taken = shots(day)
    now = film_camera.on_screen(day, np.arange(130) * 3.0, taken)["240"]
    for spot in ([1.5, 3.0, 0.02], [2.15, 5.15, 1.5], [3.2, 4.2, 1.6]):
        (x, y), = film_camera.project(at(day, taken, 80)[0], np.array([spot]))
        assert not (0 < x < 1 and 0 < y < 1) or any(x0 < x < x1 and y0 < 1 - y < y1 for x0, y0, x1, y1 in now["keep"])
    assert len(now["keep"]) >= 2


def test_the_words_are_told_where_the_dock_is_only_when_she_is_there():
    day = home([[4.5 - 0.05 * min(k, 60), 3.0, math.pi] for k in range(130)], nest=(1.5, 3.0), events=[event(60, "dock", battery=0.2)])
    spots = film_camera.on_screen(day, np.arange(130) * 3.0, shots(day))
    assert "dock" not in spots["0"] and spots["240"]["dock"] in spots["240"]["keep"]
    x0, y0, x1, y1 = spots["240"]["dock"]
    x, y = film_camera.project(at(day, shots(day), 80)[0], np.array([[1.5, 3.0, 0.05]]))[0]
    assert x0 < x < x1 and y0 < 1 - y < y1


def test_nobody_walks_between_the_camera_and_her():
    path = [[3.5, 3.0, 0.4 * math.sin(k / 30)] for k in range(150)]
    ring = [[3.5 + 1.1 * math.cos(k / 24), 3.0 + 1.1 * math.sin(k / 24), 0.0] for k in range(150)]
    day = home(path, [ring])
    taken = shots(day)
    seen = []
    for k in range(149):
        s, her = at(day, taken, k)
        x, y, _ = ring[k]
        seen.append(not in_the_way(s.eye, [*her[:2], HIGH], [([x - 0.28, y - 0.14, 0], [x + 0.28, y + 0.14, 1.72])]))
    assert share(seen) >= 0.95


def test_no_furniture_hides_her_and_the_camera_is_never_inside_any():
    shelf = [3.0, 2.0, 3.4, 4.2, 2.0]
    day = home([[4.2, 1.2 + 0.03 * k, math.pi] for k in range(120)], furniture=[shelf])
    taken = shots(day)
    box = ([*shelf[:2], 0], [*shelf[2:4], 2.0])
    assert share(not in_the_way(s.eye, [*her[:2], HIGH], [box]) for k in range(119) for s, her in [at(day, taken, k)]) >= 0.95
    assert all(not (2.6 < s.eye[0] < 3.8 and 1.6 < s.eye[1] < 4.6) for s in taken)


def test_nothing_hides_her_face_when_only_her_back_half_shows():
    screens = [[3.7, 3.3, 4.1, 3.34, 2.2], [3.7, 2.66, 4.1, 2.7, 2.2], [4.6, 2.0, 4.7, 4.0, 2.2]]
    boxes = [([a, b, 0], [x, y, high]) for a, b, x, y, high in screens]
    assert not any(in_the_way(s.eye, [3.8, 3.0, HIGH], boxes) for s in shots(home([[3.5, 3.0, 0.0]] * 90, furniture=screens)))


def test_losing_sight_of_her_costs_points_and_seeing_her_back_does_not():
    day = home([[3.5, 3.0, 0.0]], furniture=[[2.2, 2.0, 2.4, 2.9, 2.0]])
    spots, boxes = np.array([[1.2, 2.2, HIGH], [1.2, 3.6, HIGH]]), film_camera.solids(day)
    hers, *_ = film_camera.rate(day, spots, boxes, np.array([[3.5, 3.0, 0.0]]), np.zeros((0, 1, 4)), np.array([-1]), np.ones(1))
    assert hers[0, 0] < -1 < 0 < hers[0, 1]


@pytest.mark.parametrize("her", [[3.5, 3.0, 0.0], [2.0, 2.0, 1.0], [5.0, 4.0, 2.5]])
def test_she_never_fills_the_picture_when_there_is_room_to_step_back(her):
    for s in shots(home([her] * 60)):
        assert 0.33 / math.dist(s.eye[:2], her[:2]) * s.lens / 18 < 0.36


@pytest.mark.parametrize(("slow", "wide"), [(25, 0.4), (6, 0.75)])
def test_she_never_goes_behind_a_pillar_not_even_right_before_a_cut(slow, wide):
    pillar = [3.5 - wide, 3.0 - wide, 3.5 + wide, 3.0 + wide, 2.4]
    path = [[3.5 + 1.3 * math.cos(k / slow), 3.0 + 1.3 * math.sin(k / slow), k / slow + math.pi / 2] for k in range(200)]
    day = home(path, furniture=[pillar])
    taken = shots(day)
    box = ([*pillar[:2], 0], [*pillar[2:4], 2.4])
    assert not any(in_the_way(s.eye, [*her[:2], HIGH], [box]) for k in range(199) for s, her in [at(day, taken, k)])


def test_the_camera_keeps_an_arms_length_from_tall_things():
    shelves = [[x, y, x + 0.5, y + 0.5, 2.0] for x in (1.0, 3.2, 5.4) for y in (0.8, 2.6, 4.4)]
    day = home([[2.4, 2.4, 0.0]], furniture=shelves)
    for x, y, _ in film_camera.free_spots(day, film_camera.solids(day)):
        assert all(math.hypot(max(a - x, 0, x - c), max(b - y, 0, y - d)) > 0.2 for a, b, c, d, _ in shelves)


def test_she_stays_in_the_picture_when_the_person_is_too_far_away_to_fit():
    corridor = [[0, 0, 7, 2.4, 2.5], [0, 3.6, 7, 6, 2.5], [0, 2.4, 1.0, 3.6, 2.5], [6.0, 2.4, 7, 3.6, 2.5]]
    day = home([[1.5, 3.0, 0.0]] * 120, [[[5.5, 3.0, -math.pi / 2]] * 120], furniture=corridor, nest=(1.9, 3.0), events=[event(40, "look", person=0)])
    assert all(on_screen(s, [1.5 + dx, 3.0 + dy, HIGH]) for s in shots(day) for dx, dy in ((-0.25, 0), (0.25, 0), (0, -0.2), (0, 0.2)))


def test_nobodys_back_stands_in_front_of_the_camera():
    around = [(3.0 + 1.1 * math.cos(a), 3.0 + 1.1 * math.sin(a), a - math.pi / 2) for a in (-0.9, -0.3, 0.3, 0.9)]
    day = home([[3.0, 3.0, 0.0]] * 90, [[list(p)] * 90 for p in around])
    for s in shots(day):
        for x, y, turn in around:
            assert not (math.dist(s.eye[:2], (x, y)) < math.dist(s.eye[:2], (3.0, 3.0)) and off_face(s.eye, (x, y), turn - math.pi / 2) > 100 and on_screen(s, [x, y, 1.4]))


def test_every_shot_stays_up_long_enough_and_covers_the_asked_frames_once():
    day = nudge_day()
    asked = [(0, 119), (150, 356)]
    taken = film_camera.plan(day, np.arange(120) * 3.0, asked)
    assert [f for s in taken for f in range(s.first, s.last + 1)] == [f for a, b in asked for f in range(a, b + 1)]
    assert all(2 <= (s.last + 1 - s.first) / 30 <= 12 for s in taken)


def test_it_never_cuts_right_at_the_touch():
    for turn in np.linspace(0, math.tau, 7)[:-1]:
        assert all(not 165 <= s.first <= 210 for s in shots(nudge_day(turn)))


def test_it_never_cuts_at_a_chirp_even_when_she_spins_right_then():
    day = home([[3.5, 3.0, 0.0 if k < 60 else math.pi] for k in range(150)], events=[event(60, "chirp")])
    taken = shots(day)
    assert len(taken) > 1 and all(not 165 <= s.first <= 210 for s in taken)


@pytest.mark.parametrize("day", [turning_day(), home([[3.5, 3.0, 0.0]] * 300)])
def test_two_shots_in_a_row_look_different(day):
    taken = shots(day)
    assert len(taken) > 1
    for a, b in zip(taken, taken[1:]):
        her = np.array(day["path"][b.first // 3][:2])
        ways = [math.atan2(*(her - s.eye[:2])[::-1]) for s in (a, b)]
        sizes = [s.lens / math.dist(her, s.eye[:2]) for s in (a, b)]
        assert abs(math.remainder(ways[1] - ways[0], math.tau)) > math.radians(20) or max(sizes) > 1.4 * min(sizes)


def test_faces_stay_out_of_the_low_part_where_the_words_go():
    day = nudge_day()
    taken = shots(day)
    for k in range(20, 100):
        s, her = at(day, taken, k)
        assert film_camera.project(s, np.array([[*her[:2], HIGH - 0.2]]))[0][1] > 0.2


def test_a_walk_with_no_events_still_gets_a_camera():
    day = turning_day()
    del day["events"], day["walks"], day["people"]
    assert shots(day)


def test_it_says_where_everyone_is_on_the_screen():
    day = nudge_day()
    taken = shots(day)
    spots = film_camera.on_screen(day, np.arange(120) * 3.0, taken)
    assert json.loads(json.dumps(spots)) == spots
    her, (face,) = spots["180"]["her"], spots["180"]["faces"]
    s, there = at(day, taken, 60)
    x, y = film_camera.project(s, np.array([[*there[:2], HIGH]]))[0]
    assert her[0] < x < her[2] and her[1] < 1 - y < her[3]
    assert face[3] < her[3]
