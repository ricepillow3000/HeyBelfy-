import numpy as np
from gymnasium import spaces

import gate
from belfy_env import FEELER_RANGE, BlankRoomEnv
from lessons import Lesson

V1_AFTER_5_FORWARD = {
    0: [0.1666328311, -0.3522994518, -0.1770002544, -0.9842107892, 0.4914120138, 0.0, 0.9729166627, 0.2311562151, 0.5833164454, 0.4166835845, 0.3238502741, 0.6761497259, 0.4664711356, 1.0, 0.7888203263, 0.6580912471, 0.4489769638, 0.8467364311, 1.0, 0.5407610536, 0.3729832768],
    1: [-0.0085222358, 0.646274507, -0.7461156249, -0.6658164263, 0.4914120138, 0.0, 0.6270791292, -0.7789555788, 0.4957388937, 0.5042611361, 0.8231372237, 0.1768627614, 0.2629582584, 1.0, 1.0, 0.713516295, 1.0, 0.4740894139, 0.3542971015, 0.5312658548, 0.9930799007],
    2: [-0.396191597, -0.2942513824, 0.2031813413, -0.9791411161, 0.4914120138, 0.0, -0.9892711639, 0.14609088, 0.3019042015, 0.6980957985, 0.3528743088, 0.6471256614, 0.4619667232, 0.6166715026, 0.7222344875, 0.2745346129, 0.8441684246, 0.6097071767, 1.0, 0.5936670303, 1.0],
}


def put(env, room, pos, heading, vel, goal):
    env.reset(seed=0)
    env.room, env.boxes = np.array(room), np.zeros((0, 4))
    env.pos, env.heading, env.vel, env.goal = np.array(pos), heading, np.array(vel), np.array(goal)
    return env._obs()


def test_v2_looks_are_25_numbers_and_the_space_says_so():
    env = BlankRoomEnv(n_boxes=3, senses="v2")
    obs, _ = env.reset(seed=0)
    assert obs.shape == (25,) and obs.dtype == np.float32 and env.observation_space.shape == (25,)
    assert env.observation_space.contains(obs)


def test_v2_forgets_where_she_is_and_how_big_the_room_is():
    far = dict(room=(6, 6), heading=0.4, vel=(0.2, -0.1))
    a = put(BlankRoomEnv(senses="v2"), pos=(3.0, 3.0), goal=(3.5, 3.3), **far)
    b = put(BlankRoomEnv(senses="v2"), pos=(3.3, 2.8), goal=(3.8, 3.1), **far)
    assert np.allclose(a, b, atol=1e-6), "same nest offset and speed in open space must look the same wherever she stands"
    v1 = [put(BlankRoomEnv(), pos=p, goal=g, **far) for p, g in [((3.0, 3.0), (3.5, 3.3)), ((3.3, 2.8), (3.8, 3.1))]]
    assert not np.allclose(v1[0][:2], v1[1][:2]), "v1 does give x and y, so this check can tell the two apart"
    looks = []
    for seed in (4, 5):
        env = BlankRoomEnv(room_sizes=True, senses="v2")
        env.reset(seed=seed)
        centre = env.room / 2
        looks.append((env.room.copy(), put(env, room=env.room, pos=centre, goal=centre + (0.5, 0.3), heading=0.4, vel=(0.0, 0.0))))
    assert not np.array_equal(looks[0][0], looks[1][0])
    assert np.allclose(looks[0][1][:7], looks[1][1][:7], atol=1e-6), "the same nest offset in two room sizes must look the same"


def test_v2_slots_15_to_24_are_reserved_zeros():
    env = BlankRoomEnv(n_boxes=3, senses="v2")
    obs, _ = env.reset(seed=1)
    for _ in range(20):
        assert not obs[15:].any()
        obs = env.step(1)[0]


def test_v2_slots_mean_what_the_design_says():
    state = dict(room=(4, 4), pos=(1.0, 2.5), heading=1.1, vel=(0.2, -0.1), goal=(3.0, 3.0))
    v1 = put(BlankRoomEnv(), **state)
    v2 = put(BlankRoomEnv(senses="v2"), **state)
    assert np.allclose(v2[0:2], [np.sin(1.1), np.cos(1.1)], atol=1e-6)
    assert np.allclose(v2[2:4], v1[4:6], atol=1e-6) and np.allclose(v2[0:2], v1[2:4], atol=1e-6)
    assert np.allclose(v2[4:6], v1[6:8], atol=1e-6)
    assert abs(np.hypot(*v2[4:6]) - 1) < 1e-6
    assert abs(v2[6] - min(np.hypot(2.0, 0.5) / FEELER_RANGE, 1.0)) < 1e-6
    assert np.allclose(v2[7:15], v1[13:21], atol=1e-6)


def test_v2_nest_distance_is_one_when_far():
    obs = put(BlankRoomEnv(senses="v2"), room=(6, 6), pos=(0.5, 0.5), heading=0.0, vel=(0.0, 0.0), goal=(5.0, 5.0))
    assert obs[6] == 1.0


def test_v2_nest_distance_is_over_the_feeler_range():
    obs = put(BlankRoomEnv(senses="v2"), room=(6, 6), pos=(3.0, 3.0), heading=0.0, vel=(0.0, 0.0), goal=(4.0, 3.0))
    assert abs(obs[6] - 0.5) < 1e-6


def test_the_exam_for_a_v2_lesson_builds_a_v2_env():
    made = []

    class Spy(BlankRoomEnv):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

    class Idle:
        observation_space = spaces.Box(-1.0, 1.0, shape=(25,), dtype=np.float32)

        def predict(self, obs, deterministic=True):
            return 0, None

    lessons = [Lesson("two", 0, 1, 0, 9, 999, env_kwargs={"senses": "v2"}), Lesson("one", 0, 1, 0, 9, 999)]
    old = gate.BlankRoomEnv
    gate.BlankRoomEnv = Spy
    try:
        for lesson in lessons:
            gate.exam(Idle(), lesson, rooms=1)
    finally:
        gate.BlankRoomEnv = old
    assert [e.observation_space.shape for e in made] == [(25,), (21,)]


def test_a_model_that_sees_v2_looks_stacks_by_25():
    class Sized:
        class observation_space:
            shape = (150,)

    assert gate.stack_of(Sized, "v2") == 6


def test_v1_stays_the_default_and_is_unchanged():
    for seed, want in V1_AFTER_5_FORWARD.items():
        env = BlankRoomEnv(n_boxes=3)
        env.reset(seed=seed)
        for _ in range(5):
            obs = env.step(1)[0]
        assert env.observation_space.shape == (21,)
        assert np.allclose(obs, want, atol=1e-9)
