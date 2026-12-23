import math

import numpy as np
import pytest

import belfy_env as E
import homes
import people

HOUSES = [(2000, 9), (2001, 9), (2000, 10), (2003, 10)]
WALK = {key: people.walkers(homes.make_home(*key), 4) for key in HOUSES}
FAR = np.array([-50.0, -50.0])
STEPS = 1500


def run(home, her=FAR, steps=STEPS):
    crowd = people.Crowd(home["people"], E.DT)
    rects, spots = [crowd.rects.copy()], [crowd.where()]
    for _ in range(steps):
        crowd.step(her)
        rects.append(crowd.rects.copy())
        spots.append(crowd.where())
    return np.array(rects), np.array(spots)


MOTION = {key: run(home) for key, home in WALK.items()}


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 1e-9 and min(a[3], b[3]) - max(a[1], b[1]) > 1e-9


def test_level_9_gets_3_walkers_and_level_10_gets_4():
    for (seed, level), home in WALK.items():
        assert len(home["people"]) == {9: 3, 10: 4}[level], (seed, level)
        assert all(p["pose"] == "stand" for p in home["people"])


def test_no_walkers_changes_nothing():
    home = homes.make_home(2000, 9)
    assert people.walkers(home, 0) == home


def test_a_walker_moves_between_steps_no_faster_than_their_speed():
    for key, home in WALK.items():
        _, spots = MOTION[key]
        for j, p in enumerate(home["people"]):
            moved = np.hypot(*np.diff(spots[:, j, :2], axis=0).T)
            assert (moved > 0).sum() > STEPS / 4, f"{key} walker {j} walks"
            assert moved.max() <= p["speed"] * E.DT + 1e-9, f"{key} walker {j} never jumps"
            still = np.flatnonzero(moved == 0)
            assert len(still) >= round(people.WAIT[0] / E.DT), f"{key} walker {j} pauses at stops"


def test_walkers_never_pass_through_walls_or_furniture():
    for key, home in WALK.items():
        rects, _ = MOTION[key]
        solid = home["walls"] + [f["rect"] for f in home["furniture"]]
        w, h = home["size"]
        for step in rects:
            for r in step:
                assert 0 <= r[0] and 0 <= r[1] and r[2] <= w and r[3] <= h, f"{key}: a walker left the house"
                assert not any(overlap(r, s) for s in solid), f"{key}: a walker is inside a wall or furniture"


def test_each_walker_reaches_every_stop_of_its_loop_through_the_doorways():
    for key, home in WALK.items():
        _, spots = MOTION[key]
        for j, p in enumerate(home["people"]):
            loop = [p["route"][s] for s in p["stops"]]
            assert len(loop) == people.LOOP
            rooms = [next(k for k, r in enumerate(home["rooms"]) if r[0] <= x <= r[2] and r[1] <= y <= r[3]) for x, y in loop]
            assert len(set(rooms)) == len(rooms), f"{key} walker {j} stops in {len(loop)} different rooms"
            assert rooms[0] == p["room"]
            for x, y in loop:
                assert np.hypot(spots[:, j, 0] - x, spots[:, j, 1] - y).min() < 1e-9, f"{key} walker {j} gets to its stop at {x}, {y}"


def test_a_room_walkers_cannot_reach_is_left_out_instead_of_crashing():
    for key, cut_off, count in (((2051, 9), 0, 2), ((2011, 10), 11, 4)):
        home = homes.make_home(*key)
        made = people.walkers(home, 4)["people"]
        assert len(made) == count and all(p["room"] != cut_off for p in made)
        room = home["rooms"][cut_off]
        assert not any(room[0] <= x <= room[2] and room[1] <= y <= room[3] for p in made for x, y in p["route"])


def test_stops_keep_clear_of_her_start_and_nest():
    for key, home in WALK.items():
        for p in home["people"]:
            for s in p["stops"]:
                at = p["route"][s]
                for spot in (home["start"], home["nest"]):
                    assert math.dist(at, spot) >= people.CLEAR, key


def test_speeds_and_pauses_are_drawn_from_the_stated_ranges():
    speeds = [p["speed"] for home in WALK.values() for p in home["people"]]
    waits = [w for home in WALK.values() for p in home["people"] for w in p["waits"]]
    assert people.SPEED == (0.5, 1.4) and people.WAIT == (2.0, 10.0)
    assert all(0.5 <= s <= 1.4 for s in speeds) and len(set(speeds)) > 1
    assert all(2.0 <= w <= 10.0 for w in waits) and len(set(waits)) > 1


def test_the_same_house_seed_gives_the_same_walk():
    key = (2003, 10)
    again = people.walkers(homes.make_home(*key), 4)
    assert again == WALK[key]
    rects, spots = run(again)
    assert np.array_equal(rects, MOTION[key][0]) and np.array_equal(spots, MOTION[key][1])
    other = people.walkers(homes.make_home(2004, 10), 4)
    assert [p["speed"] for p in other["people"]] != [p["speed"] for p in WALK[key]["people"]]


def test_her_world_sees_each_walker_where_they_start():
    for home in WALK.values():
        rects = [p["rect"] for p in home["people"]]
        assert np.array_equal(homes.boxes(home)[-len(rects):], np.array(rects))
        for p in home["people"]:
            x0, z0, x1, z1 = people.FOOT["stand"]
            assert p["at"] == p["route"][0] and p["turn"] in people.FACING.values()
            assert p["rect"][2] - p["rect"][0] in (pytest.approx(x1 - x0), pytest.approx(z1 - z0))


def along(route, meters):
    for a, b in zip(route, route[1:]):
        a, b = np.array(a), np.array(b)
        if meters < np.linalg.norm(b - a):
            return a + (b - a) * meters / np.linalg.norm(b - a)
        meters -= np.linalg.norm(b - a)


def test_a_walker_blocked_by_her_waits_a_moment_then_turns_back():
    home = WALK[(2000, 10)]
    p = home["people"][0]
    her = along(p["route"], 2.0)
    rects, _ = run({**home, "people": [p]}, her=her, steps=400)
    gaps = np.array([people._to_point(r[0], her) for r in rects])
    close = E.RADIUS + people.SPACE + p["speed"] * E.DT + 1e-9
    assert gaps.min() >= E.RADIUS + people.SPACE, "the walker keeps out of her personal space"
    assert people.SPACE == 0.45
    first = int(np.argmax(gaps < close))
    held = int(np.argmax(gaps[first:] > close))
    patience = round(people.PATIENCE / E.DT)
    assert first > 0 and patience <= held <= patience + 2, f"they came right up to her and waited about {people.PATIENCE} s ({held} steps)"
    assert gaps[first + held:].max() > 1.0, "then they turned back and walked away"
    assert people.PATIENCE == 3.0


def test_a_walker_who_turns_back_at_a_stop_walks_off_instead_of_pausing_there_again():
    route = [[0.0, 2.0], [4.0, 2.0], [4.0, 4.0], [-2.0, 4.0], [-2.0, 2.0]]
    turn = people._facing(route[0], route[1])
    p = {"pose": "stand", "at": route[0], "turn": turn, "lift": 0.0, "rect": people._box("stand", route[0], turn),
         "route": route, "stops": [0], "waits": [5.0], "speed": 1.0}
    her = np.array([p["rect"][2] + E.RADIUS + people.SPACE - 0.05, 2.0])
    rects, spots = run({"people": [p]}, her=her, steps=200)
    moved = np.hypot(*(spots[:, 0, :2] - route[0]).T)
    pause, patience = round(5.0 / E.DT), round(people.PATIENCE / E.DT)
    left = int(np.argmax(moved > 0.3))
    assert left > pause + patience, "they finish the pause, then wait for her a moment"
    assert left <= pause + patience + 10, f"after turning back they walk off within a second, not after another pause (step {left})"
    assert np.all(np.diff(np.hypot(*(spots[pause + patience:pause + patience + 20, 0, :2] - her).T)) >= -1e-9), "and they walk away from her"


def test_a_walker_pausing_right_next_to_her_still_finishes_the_pause_and_walks_off():
    home = WALK[(2000, 10)]
    p = home["people"][0]
    start, toward = np.array(p["route"][0]), np.subtract(p["route"][1], p["route"][0])
    behind = [start - toward / np.linalg.norm(toward) * t for t in np.arange(0.0, 1.0, 0.001)]
    her = next(b for b in behind if people._to_point(p["rect"], b) > E.RADIUS - 0.002)
    rects, _ = run({**home, "people": [p]}, her=her, steps=400)
    gaps = np.array([people._to_point(r[0], her) for r in rects])
    assert gaps[0] <= E.RADIUS + E.TOUCH
    assert gaps.max() > 1.0, "a pause is not a step, so being next to her does not stretch it forever"


def test_a_walker_turning_a_corner_next_to_her_sidesteps_rather_than_swing_into_her():
    route = [[0.0, 2.0], [2.0, 2.0], [2.0, 0.0]]
    turn = people._facing(route[0], route[1])
    p = {"pose": "stand", "at": route[0], "turn": turn, "lift": 0.0, "rect": people._box("stand", route[0], turn),
         "route": route, "stops": [0], "waits": [0.1], "speed": 1.0}
    crowd = people.Crowd([p], E.DT)
    while crowd.state[0][0] != 1 or crowd.state[0][1] == 0.0:
        crowd.step(FAR)
    her = np.array([crowd.poses[0][0], crowd.rects[0][1] - E.RADIUS])
    gaps = []
    for _ in range(600):
        crowd.step(her)
        gaps.append(people._to_point(crowd.rects[0], her))
    assert min(gaps) >= E.RADIUS - 1e-9, "they never step into her"
    assert max(gaps) > 1.0, "they get away from her"


def nose_to_a_box_moving(box_vel):
    env = E.BlankRoomEnv(senses="v2")
    env.reset(seed=0)
    env.boxes = np.array([[2.0, 1.8, 2.4, 2.2]])
    env.box_vel = np.array([box_vel], float)
    env.pos, env.heading, env.vel = np.array([2.0 - E.RADIUS - 0.005, 2.0]), 0.0, np.array([0.08, 0.0])
    env.goal = np.array([3.5, 3.5])
    env.step(E.IDLE)
    return env


def test_a_hit_on_a_moving_person_counts_with_her_speed_relative_to_them():
    still, coming, going = (nose_to_a_box_moving(v) for v in ([0.0, 0.0], [-0.5, 0.0], [0.5, 0.0]))
    assert still.bump and coming.bump
    assert still.hit_speed == pytest.approx(0.08) and still.hit_speed <= E.GENTLE_SPEED
    assert coming.hit_speed == pytest.approx(0.58) and coming.hit_speed > E.GENTLE_SPEED, "a person walking into her makes the same touch a hard hit"
    assert not going.bump, "a person walking away from her is not bumped"


def test_a_still_box_hit_reads_her_own_speed_exactly():
    env = nose_to_a_box_moving([0.0, 0.0])
    plain = E.BlankRoomEnv(senses="v2")
    plain.reset(seed=0)
    plain.boxes = np.array([[2.0, 1.8, 2.4, 2.2]])
    plain.pos, plain.heading, plain.vel = np.array([2.0 - E.RADIUS - 0.005, 2.0]), 0.0, np.array([0.08, 0.0])
    plain.goal = np.array([3.5, 3.5])
    plain.step(E.IDLE)
    assert plain.hit_speed == env.hit_speed == 0.08 and plain.bump == env.bump
