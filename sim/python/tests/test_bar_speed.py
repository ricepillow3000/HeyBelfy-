import numpy as np
import pytest

import belfy_env
import gate
from belfy_env import BlankRoomEnv
from lessons import Lesson


class Always:
    class observation_space:
        shape = (21,)

    def __init__(self, action):
        self.action = action

    def predict(self, obs, deterministic=True):
        return self.action, None


def exam_of(action, first, **kwargs):
    result = gate.exam(Always(action), Lesson("x", 3, 1, 0, 9, 999, env_kwargs=kwargs), rooms=6, first=first)
    return result.success, result.hits, result.steps


@pytest.mark.usefixtures("old_body")
def test_at_the_old_body_the_exam_and_the_trip_cap_are_bit_identical_to_before():
    assert exam_of(1, 2000) == pytest.approx((0.0, 364.1666666666667, 400.0))
    assert exam_of(1, 2000, room_sizes=True) == pytest.approx((0.0, 392.1666666666667, 399.82525334189114))
    assert exam_of(0, 2000) == pytest.approx((0.0, 0.0, 400.0))
    assert exam_of(0, 2000, room_sizes=True) == pytest.approx((0.0, 0.0, 399.82525334189114))
    env = BlankRoomEnv(n_boxes=3, room_sizes=True, held_out=True)
    assert [(env.reset(seed=s), env.max_steps)[1] for s in range(2000, 2006)] == [393, 347, 519, 459, 474, 418]


def test_a_trip_at_0_3_meters_a_second_counts_its_raw_steps(monkeypatch):
    trip = (True, 0, 100, np.zeros((1, 2)), np.zeros(2), np.zeros((0, 4)))
    monkeypatch.setattr(gate, "run_episode", lambda *args: trip)
    result = gate.exam(Always(0), Lesson("x", 0, 1, 0, 9, 999), rooms=3)
    assert belfy_env.MAX_SPEED == 0.3
    assert result.steps == pytest.approx(100.0, abs=1e-9)


def test_the_trip_cap_is_667_steps_on_a_4_by_4_room():
    env = BlankRoomEnv()
    env.reset(seed=0)
    assert env.max_steps == 667
