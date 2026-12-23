import math

import numpy as np
import pytest

import belfy_env as E
import homes
import people

SEEDS = list(homes.VALID)[:10]
PLAIN = {s: homes.make_home(s, 10) for s in SEEDS}
FULL = {s: people.add(PLAIN[s], 4) for s in SEEDS}


def _gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2])
    dy = max(b[1] - a[3], a[1] - b[3])
    return -1.0 if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))


def _inside(rect, room):
    return room[0] - 1e-9 <= rect[0] and room[1] - 1e-9 <= rect[1] and rect[2] <= room[2] + 1e-9 and rect[3] <= room[3] + 1e-9


def _to_point(rect, p):
    return math.hypot(max(rect[0] - p[0], 0, p[0] - rect[2]), max(rect[1] - p[1], 0, p[1] - rect[3]))


def test_no_people_changes_nothing():
    home = PLAIN[SEEDS[0]]
    assert people.add(home, 0) == home
    assert "people" not in home
    assert np.array_equal(homes.boxes(home), homes.boxes({**home, "people": []}))


def test_people_are_solid_boxes_she_feels_after_everything_else():
    for s in SEEDS:
        full, plain = FULL[s], PLAIN[s]
        rects = [p["rect"] for p in full["people"]]
        assert np.array_equal(homes.boxes(full), np.vstack([homes.boxes(plain), np.array(rects).reshape(-1, 4)]))
        assert homes.soft(full) == homes.soft(plain) + [False] * len(rects), "a person is not a soft bed"


def test_each_box_is_the_whole_person_turned_the_way_they_face():
    for s in SEEDS:
        for p in FULL[s]["people"]:
            x0, z0, x1, z1 = people.FOOT[p["pose"]]
            c, n = math.cos(p["turn"]), math.sin(p["turn"])
            xs, ys = zip(*[(x * c + z * n, x * n - z * c) for x in (x0, x1) for z in (z0, z1)])
            want = [p["at"][0] + min(xs), p["at"][1] + min(ys), p["at"][0] + max(xs), p["at"][1] + max(ys)]
            assert np.allclose(p["rect"], want, atol=1e-6)
            assert p["turn"] in people.FACING.values()


def test_people_stand_where_the_rules_say():
    for s in SEEDS:
        home = FULL[s]
        size = home["size"]
        edges = [[-1, -1, 0, size[1] + 1], [size[0], -1, size[0] + 1, size[1] + 1], [-1, -1, size[0] + 1, 0], [-1, size[1], size[0] + 1, size[1] + 1]]
        solid = home["walls"] + [f["rect"] for f, hard in zip(home["furniture"], homes.solid(home)) if hard] + edges
        for n, p in enumerate(home["people"]):
            rect = p["rect"]
            host = home["furniture"][p["on"]]["rect"] if p["pose"] == "sit" else None
            assert _inside(rect, home["rooms"][p["room"]]), f"seed {s}: person {n} is inside their room"
            assert all(_gap(rect, f["rect"]) >= 0 for f in home["furniture"] if f["rect"] != host), f"seed {s}: person {n} is in no furniture"
            assert all(_gap(rect, d) >= 0 for d in home["doors"]), f"seed {s}: person {n} is in no doorway"
            assert _to_point(rect, home["nest"]) >= people.CLEAR and _to_point(rect, home["start"]) >= people.CLEAR
            others = [q["rect"] for m, q in enumerate(home["people"]) if m != n]
            for b in solid + others:
                if b == host:
                    continue
                g = _gap(rect, b)
                assert g < people.FLUSH or g >= people.ROOMY - 1e-9, f"seed {s}: person {n} leaves a {g:.2f} m notch"


def test_the_house_still_works_with_people_in_it():
    for s in SEEDS:
        assert homes.problems(FULL[s]) == [], s


def test_people_go_where_she_flies_first_and_both_poses_show_up():
    starts = 0
    poses = set()
    for s in SEEDS:
        home = FULL[s]
        assert len(home["people"]) >= 3, f"seed {s} has {len(home['people'])} people"
        first = home["rooms"][home["people"][0]["room"]]
        starts += first[0] <= home["start"][0] <= first[2] and first[1] <= home["start"][1] <= first[3]
        poses |= {p["pose"] for p in home["people"]}
        assert len({p["room"] for p in home["people"]}) == len(home["people"]), "one person per room"
    assert starts >= len(SEEDS) * 0.8, "the first person is in the room she starts in"
    assert poses == {"stand", "sit"}


def test_a_seated_person_is_on_the_foot_of_a_bed_facing_the_room():
    seated = [(FULL[s], p) for s in SEEDS for p in FULL[s]["people"] if p["pose"] == "sit"]
    assert seated
    for home, p in seated:
        bed = home["furniture"][p["on"]]
        assert bed["type"] == "bed"
        assert p["turn"] == people.FACING[bed["wall"]] and p["lift"] == people.SEAT_LIFT
        mid = np.add(bed["rect"][:2], bed["rect"][2:]) / 2
        assert np.allclose(p["at"], mid + people.SEAT_IN * np.array(people.INWARD[bed["wall"]]))


def test_placing_people_is_the_same_every_time():
    s = SEEDS[3]
    assert people.add(PLAIN[s], 4) == FULL[s]
    assert len(people.add(PLAIN[s], 2)["people"]) == 2


def test_a_person_box_stops_her():
    home = FULL[SEEDS[0]]
    rect = home["people"][0]["rect"]
    env = E.BlankRoomEnv(n_boxes=0)
    env.reset(seed=0)
    env.room, env.boxes = np.array(home["size"], float), homes.boxes(home)
    env.pos = np.array([(rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2])
    assert env._overlaps_a_box()


@pytest.mark.parametrize("seed", range(10_000, 10_005))
def test_people_who_make_way_never_stand_inside_each_other_and_still_walk(seed):
    crowd = people.Crowd(people.walkers(homes.make_home(seed, 10), 4)["people"], E.DT, make_way=True)
    walked = np.zeros(len(crowd.people))
    for step in range(2000):
        for i, a in enumerate(crowd.rects):
            assert all(_gap(a, b) >= 0 for b in crowd.rects[:i]), f"step {step}: person {i} is inside someone"
        was = np.array(crowd.where())
        crowd.step(np.array([-50.0, -50.0]))
        walked += np.hypot(*(np.array(crowd.where()) - was)[:, :2].T)
    assert walked.min() > 3
