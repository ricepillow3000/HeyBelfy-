import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import belfy_env as E
import homes
import mapper
from lidar import lidar

ROOM = np.array([4.0, 4.0])
BOX = np.array([[3.0, 1.0, 3.5, 3.0]])


def feelers(pos, heading):
    env = E.BlankRoomEnv(n_boxes=0)
    env.reset(seed=0)
    env.room, env.boxes, env.pos, env.heading = ROOM, BOX, np.array(pos, float), heading
    return env._feelers() * E.FEELER_RANGE


def test_feelers_mark_open_and_wall_and_leave_the_rest_unknown():
    m = mapper.FeelerMap(ROOM / 2)
    m.see(np.array([1.2, 2.0]), 0.0, feelers([1.2, 2.0], 0.0))
    assert m.grid[m.cell([2.0, 2.0])] == mapper.OPEN
    assert m.grid[m.cell([3.02, 2.0])] == mapper.WALL
    assert m.grid[m.cell([3.7, 2.0])] == mapper.UNKNOWN


def test_with_the_nest_unseen_she_heads_somewhere_new_and_open():
    m = mapper.FeelerMap(ROOM / 2)
    pos = np.array([1.0, 2.0])
    m.see(pos, 0.0, feelers(pos, 0.0))
    stop = m.next_stop(pos, None)
    assert np.linalg.norm(stop - pos) > 0.9, "a stop right next to her looks like a nest, so her brain brakes"
    assert m.grid[m.cell(stop)] != mapper.WALL


def test_small_gaps_between_feelers_are_not_worth_a_trip():
    m = mapper.FeelerMap(ROOM / 2)
    m.grid[:, :] = mapper.OPEN
    m.grid[m.cell([1.0, 1.0])] = mapper.UNKNOWN
    m.grid[60:, :] = mapper.UNKNOWN
    stop = m.next_stop(np.array([0.5, 0.5]), None)
    assert stop[0] > 1.5, "chase the big unexplored side, not a one-square gap next to her"


def pocket_and_hall(right=2.4):
    m = mapper.FeelerMap(np.array([4.0, 2.0]))
    m._grow(np.array([1.0, 1.0]), np.array([7.0, 3.0]))
    m.grid[:, :] = mapper.OPEN
    m.grid[:, :m.cell([0.0, 0.9])[1]] = mapper.WALL
    m.grid[m.cell([1.0, 0.0])[0]:m.cell([right, 0.0])[0], :m.cell([0.0, 0.9])[1]] = mapper.UNKNOWN
    m.grid[m.cell([6.5, 0.0])[0]:, :] = mapper.UNKNOWN
    return m


def replan(m, pos, times):
    for _ in range(times):
        m.age = 99
        stop = m.next_stop(np.array(pos), None)
    return stop


def test_a_pocket_she_cannot_see_into_does_not_hold_her_all_day():
    m = pocket_and_hall()
    assert replan(m, [1.5, 2.2], 1)[1] < 1.2, "the pocket is the closest place she has not seen"
    replan(m, [1.5, 1.6], 40)
    assert replan(m, [1.5, 2.2], 1)[0] > 5.0, "20 seconds next to it is enough, now she looks at the big unseen side"


def test_with_nothing_else_left_she_tries_the_pocket_again():
    m = pocket_and_hall()
    m.grid[m.cell([6.5, 0.0])[0]:, :] = mapper.OPEN
    replan(m, [1.5, 1.6], 40)
    replan(m, [1.5, 2.2], 2)
    assert replan(m, [1.5, 2.2], 1)[1] < 1.2


def test_big_unseen_places_come_before_a_small_shadow():
    m = pocket_and_hall(right=1.9)
    assert replan(m, [1.5, 2.2], 1)[0] > 5.0, "a shadow behind a chair can wait"
    m.grid[m.cell([6.5, 0.0])[0]:, :] = mapper.OPEN
    assert replan(m, [1.5, 2.2], 1)[1] < 1.2, "with nothing bigger left she looks at the shadow"


def test_exploring_stops_are_held_far_enough_ahead_that_she_does_not_brake():
    m = mapper.FeelerMap(ROOM / 2, lead=1.5)
    m.grid[:, :] = mapper.OPEN
    m.grid[:, 50:] = mapper.UNKNOWN
    pos = np.array([2.0, 2.0])
    stop = m.next_stop(pos, None)
    assert np.linalg.norm(stop - pos) >= 1.5 - 1e-9


def test_a_seen_nest_in_clear_view_is_the_next_stop():
    m = mapper.FeelerMap(ROOM / 2)
    pos, nest = np.array([1.0, 2.0]), np.array([2.0, 3.5])
    m.see(pos, 0.0, feelers(pos, 0.0))
    assert np.allclose(m.next_stop(pos, nest), nest)


def test_a_wider_lidar_marks_every_ray_at_its_own_angle_and_range():
    pos = np.array([1.22, 2.0])
    m = mapper.FeelerMap(ROOM / 2)
    m.see(pos, 0.0, lidar(pos, 0.0, ROOM, BOX, 36, 4.0) * 4.0, 4.0)
    assert m.grid[m.cell([3.02, 2.0 + 1.78 * np.tan(np.radians(10))])] == mapper.WALL
    assert m.grid[m.cell([1.22, 4.01])] == mapper.WALL
    assert m.grid[m.cell([-0.01, 2.0])] == mapper.WALL


def test_the_map_grows_as_she_explores_and_never_needs_the_house_size():
    world, box = np.array([12.0, 12.0]), np.array([[9.0, 1.0, 9.5, 11.0]])
    m = mapper.FeelerMap([2.0, 6.0])
    for x in (2.0, 4.0, 6.0, 8.0):
        pos = np.array([x, 6.0])
        m.see(pos, 0.0, lidar(pos, 0.0, world, box, 36, 4.0) * 4.0, 4.0)
    assert m.cell([9.02, 6.0]) != m.cell([7.0, 6.0])
    assert m.grid[m.cell([7.0, 6.0])] == mapper.OPEN
    assert m.grid[m.cell([9.02, 6.0])] == mapper.WALL
    assert m.grid[m.cell([9.8, 6.0])] == mapper.UNKNOWN


def slow_field(n, src, ok):
    d = np.where(src & ok, 0.0, np.inf)
    while True:
        old = d.copy()
        for di, dj, c in mapper.STEPS:
            a, b = mapper.shift_pairs(n, di, dj)
            np.minimum(d[b], d[a] + c, out=d[b])
        d[~ok] = np.inf
        if np.array_equal(old, d):
            return d


def slow_clear(m, p, q, ok):
    steps = max(int(np.linalg.norm(q - p) / (mapper.CELL / 2)), 1)
    i, j = np.array([m.cell(p + (q - p) * t) for t in np.linspace(0, 1, steps + 1)]).T
    return bool(ok[i, j].all())


def same_answers(m, ok, src, rng):
    assert m._field(src, ok).tobytes() == slow_field(m.n, src, ok).tobytes()
    size = np.array(m.n) * mapper.CELL
    for _ in range(40):
        p, q = m.origin + rng.random(2) * size, m.origin + rng.random(2) * size
        assert m._clear(p, q, ok) == slow_clear(m, p, q, ok)


def test_the_planner_gives_the_same_answers_as_the_slow_one_on_random_maps():
    rng = np.random.default_rng(0)
    for k in range(16):
        m = mapper.FeelerMap([2.0, 2.0])
        shape = tuple(rng.integers(15, 90, 2))
        m.grid = rng.choice([mapper.UNKNOWN, mapper.OPEN, mapper.WALL], shape, p=[0.3, 0.69, 0.01]).astype(np.int8)
        m.n = m.grid.shape
        ok = m._ok() if k % 2 else rng.random(shape) > rng.uniform(0.05, 0.5)
        same_answers(m, ok, rng.random(shape) < rng.uniform(0.001, 0.05), rng)


def test_the_planner_gives_the_same_answers_as_the_slow_one_on_a_real_map():
    rng = np.random.default_rng(1)
    world = np.array([10.0, 8.0])
    boxes = np.array([[3.0, 0.0, 3.3, 5.0], [6.0, 3.0, 6.3, 8.0], [1.0, 6.0, 2.0, 6.5], [7.5, 1.0, 8.5, 1.5]])
    m = mapper.FeelerMap([1.5, 1.5])
    for pos in ([1.5, 1.5], [1.5, 6.0], [4.5, 6.5], [4.5, 2.0], [8.0, 4.0]):
        m.see(np.array(pos), 0.0, lidar(np.array(pos), 0.0, world, boxes, 36, 6.0) * 6.0, 6.0)
        ok = m._ok(np.array(pos))
        same_answers(m, ok, rng.random(m.n) < 0.002, rng)
        src = np.zeros(m.n, bool)
        src[m.cell([9.0, 7.0])] = True
        same_answers(m, ok, src, rng)


class WholeWindowFill(mapper.FeelerMap):
    def _fill(self, pos, heading, dists):
        n, step = len(dists), 2 * np.pi / len(dists)
        (i0, j0), (i1, j1) = self.cell(pos - dists.max()), self.cell(pos + dists.max())
        ii, jj = np.mgrid[i0:i1 + 1, j0:j1 + 1]
        rx, ry = self.origin[0] + (ii + 0.5) * mapper.CELL - pos[0], self.origin[1] + (jj + 0.5) * mapper.CELL - pos[1]
        k = np.floor((np.arctan2(ry, rx) - heading) / step).astype(int) % n
        free = np.minimum(dists[k], dists[(k + 1) % n]) * np.cos(step / 2) - mapper.CELL
        view = self.grid[i0:i1 + 1, j0:j1 + 1]
        view[(np.hypot(rx, ry) < free) & (view != mapper.WALL)] = mapper.OPEN


def test_the_map_and_planner_match_the_slow_ones_through_real_level_9_and_10_houses():
    rng = np.random.default_rng(2)
    for level, seed in ((9, 2000), (10, 2001)):
        home = homes.make_home(seed, level)
        world, boxes = np.array(home["size"], float), homes.boxes(home)
        pos = np.array(home["start"], float)
        m, slow = mapper.FeelerMap(pos), WholeWindowFill(pos)
        for look in range(8):
            heading = 0.37 * look
            for each in (m, slow):
                each.see(pos, heading, lidar(pos, heading, world, boxes, 36, 6.0) * 6.0, 6.0)
            assert m.grid.tobytes() == slow.grid.tobytes()
            same_answers(m, m._ok(pos), rng.random(m.n) < 0.002, rng)
            m.age = 99
            ahead = m.next_stop(pos, None) - pos
            pos = pos + ahead * min(1.0, 1.0 / max(np.linalg.norm(ahead), 1e-9))


def test_one_look_fills_the_open_floor_between_her_rays_but_not_behind_a_box():
    world, box = np.array([12.0, 12.0]), np.array([[8.0, 5.0, 8.5, 7.0]])
    pos = np.array([6.0, 6.0])
    m = mapper.FeelerMap(pos)
    m.see(pos, 0.0, lidar(pos, 0.0, world, box, 36, 6.0) * 6.0, 6.0)
    between = pos + 4.0 * np.array([np.cos(np.radians(-125)), np.sin(np.radians(-125))])
    assert m.grid[m.cell(between)] == mapper.OPEN, "floor between two long rays is floor she has seen"
    assert m.grid[m.cell([9.5, 6.0])] == mapper.UNKNOWN, "behind the box stays unknown"
    assert m.grid[m.cell([8.02, 6.0])] == mapper.WALL


def test_a_stray_short_reading_is_forgotten_but_a_real_wall_stays():
    pos = np.array([1.2, 2.0])
    clean = feelers(pos, 0.0)
    stray = clean.copy()
    stray[0] = 1.0
    m = mapper.FeelerMap(ROOM / 2)
    m.see(pos, 0.0, stray)
    assert m.grid[m.cell([2.225, 2.0])] == mapper.WALL
    for _ in range(5):
        m.see(pos, 0.0, clean)
    assert m.grid[m.cell([2.225, 2.0])] == mapper.OPEN, "clean looks passing through a stray wall clear it"
    long = clean.copy()
    long[0] += 0.1
    m.see(pos, 0.0, long)
    assert m.grid[m.cell([3.02, 2.0])] == mapper.WALL, "one long reading does not erase a wall seen many times"


def looks(world, boxes, people, pos, told=True):
    m = mapper.FeelerMap(pos)
    for k in range(12):
        heading = k * np.radians(10) / 12
        seen = lidar(pos, heading, world, np.vstack([boxes, people]), 36, 6.0) * 6.0
        m.see(pos, heading, seen, 6.0, people=seen < lidar(pos, heading, world, boxes, 36, 6.0) * 6.0 - 1e-9 if told else None)
    return m


def hallway(person_seen):
    pos = np.array([1.0, 1.5])
    walls = np.array([[0.0, 0.0, 10.0, 1.0], [0.0, 2.0, 10.0, 3.0]])
    return looks(np.array([10.0, 3.0]), walls, np.array([[3.9, 1.1, 4.4, 1.9]]), pos, person_seen), pos


def test_a_person_she_sees_in_a_hallway_never_becomes_a_wall_in_her_map():
    m, pos = hallway(person_seen=True)
    assert m.grid[m.cell([3.92, 1.5])] != mapper.WALL, "the person is not a wall"
    assert m.grid[m.cell([3.5, 1.5])] == mapper.OPEN, "the floor up to them is open"
    assert m.grid[m.cell([1.0, 2.02])] == mapper.WALL, "the real walls are walls"
    assert np.linalg.norm(m.next_stop(pos, None) - pos) > 0.9, "so she heads on down the hallway"


def test_a_box_that_seals_the_hallway_stays_in_her_map():
    m, pos = hallway(person_seen=False)
    assert m.grid[m.cell([3.92, 1.5])] == mapper.WALL
    m.next_stop(pos, None)
    assert m.grid[m.cell([3.92, 1.5])] == mapper.WALL and m.grid[m.cell([1.0, 2.02])] == mapper.WALL, "she keeps what she saw instead of wiping her map"


def test_she_goes_around_a_person_she_sees_when_the_way_around_is_short_and_forgets_them_once_they_go():
    world, pos, nest = np.array([8.0, 6.0]), np.array([1.0, 3.0]), np.array([6.0, 3.0])
    m = looks(world, np.zeros((0, 4)), np.array([[2.5, 2.7, 2.82, 3.3]]), pos)
    assert abs(m.next_stop(pos, nest)[1] - 3.0) > 0.3, "she heads around the person, not straight at them"
    m.see(pos, 0.0, lidar(pos, 0.0, world, np.zeros((0, 4)), 36, 6.0) * 6.0, 6.0, people=np.zeros(36, bool))
    m.age = 99
    assert np.allclose(m.next_stop(pos, nest), nest), "once they are gone she flies straight to the nest"


def test_she_waits_behind_a_person_in_a_hallway_instead_of_turning_away():
    m, pos = hallway(person_seen=True)
    stop = m.next_stop(pos, np.array([8.0, 1.5]))
    assert stop[0] > pos[0] + 0.9 and 1.0 < stop[1] < 2.0, "there is no way around, so she keeps to the hallway toward the nest"
