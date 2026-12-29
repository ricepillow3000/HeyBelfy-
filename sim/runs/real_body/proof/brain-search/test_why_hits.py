import math
import types

import numpy as np
from why_hits import aimed, blind_side, spots

ROOM = types.SimpleNamespace(room=np.array([10.0, 10.0]), boxes=np.array([[6.0, 6.0, 7.0, 7.0]]), radius=0.4)
CLOSE_TO_THE_WALL = np.array([2.0, 0.5])


def test_a_sensor_can_see_the_wall_she_bumps_with_her_blind_side():
    wall = np.linalg.norm(spots(ROOM, CLOSE_TO_THE_WALL) - CLOSE_TO_THE_WALL, axis=1).argmin()
    for heading, seen in ((-20, True), (-5, False), (90, False)):
        assert blind_side(ROOM, CLOSE_TO_THE_WALL, math.radians(heading), wall)
        assert aimed(ROOM, CLOSE_TO_THE_WALL, math.radians(heading), wall) == seen


def test_a_box_counts_only_when_a_sensor_points_at_it():
    spot, box = np.array([4.0, 6.5]), 4
    assert aimed(ROOM, spot, 0.0, box) and aimed(ROOM, spot, -math.pi / 4, box) and not aimed(ROOM, spot, math.pi, box)
