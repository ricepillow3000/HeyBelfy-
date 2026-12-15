import math
from types import SimpleNamespace

import numpy as np
import pytest

import gate
import hard_rooms
from belfy_env import BlankRoomEnv
from lessons import LESSONS

ROOM = np.array([4.0, 4.0])
WIDE = np.array([4.0, 3.0])
LESSON = next(les for les in LESSONS if les.name == "gentle_flying")
LINE = (np.array([0.5, 2.0]), np.array([3.5, 2.0]))
EDGE = (np.array([0.5, 0.0]), np.array([3.5, 0.0]))
DIAGONAL = (np.array([0.5, 0.5]), np.array([3.5, 3.5]))
EXAM_SEEDS = range(1000, 1100)
VALIDATION_SEEDS = range(2000, 2200)


def _boxes(*rows):
    return np.array(rows, dtype=float)


def _line(boxes, ends=LINE, room=ROOM):
    return hard_rooms.room_squeeze(*ends, boxes, room)[1]


def _hard(boxes, ends=LINE, room=ROOM):
    return hard_rooms.is_hard(*ends, boxes, room)


@pytest.fixture(scope="module")
def design():
    return hard_rooms.seeds(range(20000, 20100))


@pytest.fixture(scope="module")
def training():
    return hard_rooms.seeds(hard_rooms.TRAINING_SEEDS, count=5)


def test_box_to_box_gap_is_exact():
    gaps, _ = hard_rooms.room_squeeze(*LINE, _boxes([1, 1, 2, 2], [2.5, 1, 3.5, 2]), ROOM)
    assert gaps == pytest.approx([0.5, 0.5, 1, 1, 1, 2, 2, 2, 2.5])


def test_diagonal_box_gap_uses_true_distance():
    gaps, _ = hard_rooms.room_squeeze(*LINE, _boxes([1, 1, 2, 2], [2.2, 2.2, 3.2, 3.2]), ROOM)
    assert gaps[0] == pytest.approx(math.hypot(0.2, 0.2))


def test_each_wall_gap_is_exact():
    gaps, _ = hard_rooms.room_squeeze(*LINE, _boxes([0.7, 1.1, 1.9, 2.0]), WIDE)
    assert gaps == pytest.approx([0.7, 1.0, 1.1, 2.1])


def test_overlapping_boxes_have_no_gap():
    gaps, _ = hard_rooms.room_squeeze(*LINE, _boxes([1, 1, 2, 2], [1.5, 1.5, 2.5, 2.5]), ROOM)
    assert gaps[0] == 0


def test_gaps_are_sorted_and_all_counted():
    boxes = _boxes([0.2, 0.3, 0.8, 0.9], [1.5, 1.5, 2.0, 2.5], [3.0, 0.5, 3.6, 1.0])
    gaps, _ = hard_rooms.room_squeeze(*LINE, boxes, ROOM)
    assert gaps == sorted(gaps)
    assert len(gaps) == 3 * 4 + 3


def test_box_crossing_the_line_is_zero_away():
    assert _line(_boxes([1.5, 1.5, 2.5, 2.5])) == 0
    assert _line(_boxes([0.0, 3.0, 0.4, 3.6], [1.5, 1.5, 2.5, 2.5])) == 0


def test_line_distance_on_the_edge_is_exact_and_hard():
    boxes = _boxes([1.5, 0.3, 2.5, 1.3])
    assert _line(boxes, EDGE) == 0.3
    assert _hard(boxes, EDGE) is True


def test_a_hair_past_the_edge_is_not_hard():
    assert _hard(_boxes([1.5, 0.3 + 1e-9, 2.5, 1.3 + 1e-9]), EDGE) is False


def test_corner_can_be_the_closest_point():
    assert _hard(_boxes([2.2, 0.8, 3.2, 1.8]), DIAGONAL) is True
    assert _hard(_boxes([2.3, 0.7, 3.3, 1.7]), DIAGONAL) is False


def test_box_past_the_end_of_the_line_is_measured_from_the_end():
    assert _line(_boxes([3.7, 1.5, 4.0, 2.5])) == pytest.approx(0.2)
    assert _hard(_boxes([3.9, 1.5, 4.0, 2.5])) is False
    assert _hard(_boxes([3.8, 2.05, 4.0, 3.0])) is False
    assert _hard(_boxes([0.0, 1.5, 0.1, 2.5])) is False


def test_no_boxes_means_no_line_squeeze():
    gaps, line = hard_rooms.room_squeeze(*LINE, _boxes(), ROOM)
    assert gaps == []
    assert line == math.inf


def test_design_and_training_seeds_share_none():
    design, training = hard_rooms.DESIGN_SEEDS, hard_rooms.TRAINING_SEEDS
    assert design.stop <= training.start or training.stop <= design.start


@pytest.mark.parametrize("held_out", [EXAM_SEEDS, VALIDATION_SEEDS])
def test_exam_and_validation_seeds_stay_untouched(held_out):
    for pool in (hard_rooms.DESIGN_SEEDS, hard_rooms.TRAINING_SEEDS):
        assert pool.stop <= held_out.start or held_out.stop <= pool.start


def test_training_seeds_come_from_training(training):
    assert len(training) == 5
    assert all(s in hard_rooms.TRAINING_SEEDS and s not in hard_rooms.DESIGN_SEEDS for s in training)


def test_design_seeds_come_from_design(design):
    assert design and all(s in hard_rooms.DESIGN_SEEDS for s in design)


@pytest.mark.parametrize("pool", [EXAM_SEEDS, VALIDATION_SEEDS, range(99_990, 100_010), range(99_999, 100_001)])
def test_seeds_refuse_pools_outside_one_block(pool):
    with pytest.raises(ValueError):
        hard_rooms.seeds(pool)


def test_seeds_match_a_plain_loop(design):
    env, plain = hard_rooms.exam_env(), []
    for s in range(20000, 20100):
        env.reset(seed=s)
        if hard_rooms.is_hard(env.pos, env.goal, env.boxes, env.room):
            plain.append(s)
    assert plain == design


def test_seeds_do_not_skip_the_start_seed(design):
    s = design[0]
    assert hard_rooms.seeds(range(s, s + 50), count=1) == [s]


def test_exam_env_builds_the_same_rooms_as_the_exam(monkeypatch):
    built = []

    def spy(**kwargs):
        built.append(BlankRoomEnv(**kwargs))
        return built[-1]

    stub = SimpleNamespace(predict=lambda obs, deterministic=True: (0, None), observation_space=BlankRoomEnv(n_boxes=LESSON.n_boxes, **LESSON.env_kwargs).observation_space)
    monkeypatch.setattr(gate, "BlankRoomEnv", spy)
    gate.exam(stub, LESSON, rooms=1)
    exam_rooms, ours = built[0], hard_rooms.exam_env()
    for s in range(20000, 20010):
        exam_rooms.reset(seed=s)
        ours.reset(seed=s)
        for name in ("pos", "goal", "boxes", "room"):
            assert np.array_equal(getattr(exam_rooms, name), getattr(ours, name)), (s, name)
