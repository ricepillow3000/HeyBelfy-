import numpy as np
import pytest
from gymnasium import spaces

import gate
from belfy_env import FORWARD, IDLE, LEFT, RIGHT, BlankRoomEnv
from lessons import Lesson


def looks(n):
    return spaces.Box(-1.0, 1.0, shape=(n,), dtype=np.float32)


class Steer:
    observation_space = looks(21)

    def predict(self, obs, deterministic=True):
        ahead, left, dist = obs[6], obs[7], obs[12] * 4
        if abs(left) > 0.1 or ahead < 0:
            return (LEFT if left >= 0 else RIGHT), None
        return (FORWARD if dist > 0.3 else IDLE), None


def test_the_exam_builds_its_room_with_every_env_kwarg_of_the_lesson():
    seen = []

    class Spy(BlankRoomEnv):
        def __init__(self, **kwargs):
            seen.append(kwargs)
            super().__init__(**kwargs)

    kwargs = {"path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0, "room_sizes": True}
    lesson = Lesson("k", n_boxes=3, train_steps=1, min_success=0, max_hits=9, max_steps=999, env_kwargs=kwargs)
    old, gate.BlankRoomEnv = gate.BlankRoomEnv, Spy
    try:
        gate.exam(Steer(), lesson, rooms=1)
    finally:
        gate.BlankRoomEnv = old
    assert seen == [{"n_boxes": 3, "held_out": True, **kwargs}]


def test_the_exam_stacks_as_many_looks_as_the_model_has_not_as_the_lesson_says():
    seen = []

    class Wide:
        observation_space = looks(84)

        def predict(self, obs, deterministic=True):
            seen.append(len(obs))
            return IDLE, None

    gate.exam(Wide(), Lesson("s", n_boxes=0, train_steps=1, min_success=0, max_hits=9, max_steps=999, stack=1), rooms=1)
    assert set(seen) == {84}


@pytest.mark.parametrize("seed", [1000, 1011, 1099, 2000, 2050, 2199])
def test_training_cannot_reset_on_an_exam_or_validation_room(seed):
    with pytest.raises(ValueError, match="held out"):
        BlankRoomEnv().reset(seed=seed)


@pytest.mark.parametrize("seed", [999, 1100, 1999, 2200])
def test_other_seeds_and_no_seed_reset_fine(seed):
    BlankRoomEnv().reset(seed=seed)
    BlankRoomEnv().reset()


def test_a_held_out_env_may_reset_on_exam_rooms():
    BlankRoomEnv(held_out=True).reset(seed=1011)
    BlankRoomEnv(held_out=True).reset(seed=2050)
