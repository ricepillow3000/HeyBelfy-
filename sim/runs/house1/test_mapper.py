import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import belfy_env as E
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
