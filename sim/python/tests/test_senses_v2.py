import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from gymnasium import spaces

import gate
from belfy_env import _blocked, DT, FEELER_RANGE, IDLE, LEFT, LOOK, RESERVED, BlankRoomEnv
from lessons import Lesson

V1_AFTER_5_FORWARD = {
    0: [0.1666328311, -0.3522994518, -0.1770002544, -0.9842107892, 0.4914120138, 0.0, 0.9729166627, 0.2311562151, 0.5833164454, 0.4166835845, 0.3238502741, 0.6761497259, 0.4664711356, 1.0, 0.7888203263, 0.6580912471, 0.4489769638, 0.8467364311, 1.0, 0.5407610536, 0.3729832768],
    1: [-0.0085222358, 0.646274507, -0.7461156249, -0.6658164263, 0.4914120138, 0.0, 0.6270791292, -0.7789555788, 0.4957388937, 0.5042611361, 0.8231372237, 0.1768627614, 0.2629582584, 1.0, 1.0, 0.713516295, 1.0, 0.4740894139, 0.3542971015, 0.5312658548, 0.9930799007],
    2: [-0.396191597, -0.2942513824, 0.2031813413, -0.9791411161, 0.4914120138, 0.0, -0.9892711639, 0.14609088, 0.3019042015, 0.6980957985, 0.3528743088, 0.6471256614, 0.4619667232, 0.6166715026, 0.7222344875, 0.2745346129, 0.8441684246, 0.6097071767, 1.0, 0.5936670303, 1.0],
}


def put(env, room, pos, heading, vel, goal, boxes=()):
    env.reset(seed=0)
    env.room, env.boxes = np.array(room), np.array(boxes, dtype=float).reshape(-1, 4)
    env.pos, env.heading, env.vel, env.goal = np.array(pos), heading, np.array(vel), np.array(goal)
    env.nest_seen_at, env.nest_since = None, 0.0
    return env._obs()


def test_v2_looks_are_31_numbers_and_the_space_says_so():
    env = BlankRoomEnv(n_boxes=3, senses="v2")
    obs, _ = env.reset(seed=0)
    assert LOOK["v2"] == 31
    assert obs.shape == (31,) and obs.dtype == np.float32 and env.observation_space.shape == (31,)
    assert env.observation_space.contains(obs)


def test_the_class_space_is_one_v1_look_and_each_env_keeps_its_own():
    assert BlankRoomEnv.observation_space == BlankRoomEnv().observation_space
    assert BlankRoomEnv.observation_space.shape == (LOOK["v1"],)
    assert BlankRoomEnv(senses="v2").observation_space.shape == (LOOK["v2"],)
    assert BlankRoomEnv.observation_space.shape == (LOOK["v1"],)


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


def test_reserved_slots_are_exactly_zero_over_500_random_steps():
    assert RESERVED == set(range(17, 25)) | {28, 29, 30}
    env = BlankRoomEnv(n_boxes=3, senses="v2")
    obs, _ = env.reset(seed=1)
    env.action_space.seed(1)
    for _ in range(500):
        assert not obs[sorted(RESERVED)].any()
        obs, _, done, cut, _ = env.step(env.action_space.sample())
        if done or cut:
            obs, _ = env.reset()


BOX = [(1.8, 1.0, 2.2, 3.0)]
BEHIND = dict(room=(4, 4), pos=(1.0, 2.0), goal=(3.0, 2.0), boxes=BOX, vel=(0.0, 0.0))


def test_a_nest_behind_a_box_is_hidden_and_in_the_open_it_is_real():
    hidden = put(BlankRoomEnv(senses="v2"), heading=0.0, **BEHIND)
    assert np.allclose(hidden[4:7], [0.0, 0.0, 1.0], atol=1e-6)
    beside = put(BlankRoomEnv(senses="v2"), heading=0.0, **{**BEHIND, "goal": (1.0, 3.5)})
    assert np.allclose(beside[4:7], [0.0, 1.0, 0.75], atol=1e-6)
    near = put(BlankRoomEnv(senses="v2"), heading=0.0, **{**BEHIND, "pos": (2.6, 2.0)})
    assert np.allclose(near[4:7], [1.0, 0.0, 0.2], atol=1e-6)


OPEN = dict(room=(8, 8), heading=0.0, vel=(0.0, 0.0))


def test_a_nest_in_clear_view_but_past_her_sight_is_not_seen_or_remembered():
    env = BlankRoomEnv(senses="v2")
    far = put(env, pos=(1.0, 4.0), goal=(1.0 + FEELER_RANGE + 0.5, 4.0), **OPEN)
    assert np.allclose(far[4:7], [0.0, 0.0, 1.0], atol=1e-6)
    env.step(IDLE)
    assert env.nest_seen_at is None


def test_a_nest_in_clear_view_inside_her_sight_is_seen_and_remembered():
    env = BlankRoomEnv(senses="v2")
    near = put(env, pos=(1.0, 4.0), goal=(1.0 + FEELER_RANGE - 0.5, 4.0), **OPEN)
    assert np.allclose(near[4:7], [1.0, 0.0, 0.75], atol=1e-6)
    env.step(IDLE)
    assert np.allclose(env.nest_seen_at, env.goal)


def test_old_brains_can_still_be_scored_with_endless_sight():
    run = subprocess.run([sys.executable, "-c", "import belfy_env; print(belfy_env.BlankRoomEnv.sight)"], cwd=Path(__file__).resolve().parent.parent,
                         env={**os.environ, "SIGHT_RANGE": "inf"}, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=True)
    assert run.stdout.strip() == "inf"
    assert BlankRoomEnv.sight == FEELER_RANGE


def test_a_nest_never_seen_reads_zero_zero_one_in_the_memory_slots():
    env = BlankRoomEnv(senses="v2")
    obs = put(env, heading=0.0, **BEHIND)
    for _ in range(3):
        obs = env.step(LEFT)[0]
    assert np.allclose(obs[25:28], [0.0, 0.0, 1.0], atol=1e-6)


def test_memory_tracks_the_last_seen_nest_as_she_turns_and_time_grows():
    env = BlankRoomEnv(senses="v2")
    put(env, heading=0.0, **{**BEHIND, "pos": (2.6, 2.0), "goal": (3.4, 2.0), "boxes": []})
    obs = env.step(IDLE)[0]
    assert np.allclose(obs[25:28], [0.0, 1.0, 0.0], atol=1e-6)
    env.pos, env.boxes = np.array(BEHIND["pos"]), np.array(BOX, dtype=float)
    for k in range(1, 8):
        obs = env.step(LEFT)[0]
        c, s = np.cos(env.heading), np.sin(env.heading)
        dx, dy = np.array([3.4, 2.0]) - env.pos
        want = np.array([-dx * s + dy * c, dx * c + dy * s])
        want = want / np.hypot(*want)
        assert np.allclose(obs[4:7], [0.0, 0.0, 1.0], atol=1e-6)
        assert np.allclose(obs[25:27], want, atol=1e-6)
        assert abs(obs[27] - k * DT / 60.0) < 1e-6


def test_a_new_trip_forgets_the_last_nest():
    env = BlankRoomEnv(n_boxes=3, senses="v2")
    hidden_seed = next(s for s in range(100) if BlankRoomEnv(n_boxes=3, senses="v2").reset(seed=s)[0][6] == 1.0)
    put(env, heading=0.0, **{**BEHIND, "pos": (2.6, 2.0), "goal": (3.4, 2.0), "boxes": []})
    assert env.step(IDLE)[0][27] == 0.0 and env.nest_seen_at is not None
    obs, _ = env.reset(seed=hidden_seed)
    assert np.allclose(obs[4:7], [0.0, 0.0, 1.0], atol=1e-6)
    assert np.allclose(obs[25:28], [0.0, 0.0, 1.0], atol=1e-6)


def test_the_memory_is_set_at_reset_and_updated_after_her_move_not_before():
    env = BlankRoomEnv(n_boxes=0, senses="v2")
    next(s for s in range(100) if (env.reset(seed=s), env.goal[0] <= 2.0)[1])
    gx, gy = env.goal
    env.pos, env.heading, env.vel = np.array([gx + 1.5, gy]), 0.0, np.array([0.0, -0.3])
    env.boxes = np.array([(gx + 0.5, gy - 0.5, gx + 0.9, gy - 0.01)])
    assert not _blocked(env.pos, env.goal, env.boxes)
    obs = env.step(IDLE)[0]
    assert _blocked(env.pos, env.goal, env.boxes)
    assert abs(obs[27] - DT / 60.0) < 1e-6
    dx, dy = env.goal - env.pos
    assert np.allclose(obs[25:27], np.array([dy, dx]) / np.hypot(dx, dy), atol=1e-6)


def test_the_memory_starts_at_reset_when_the_nest_is_in_view():
    env = BlankRoomEnv(n_boxes=0, senses="v2")
    env.reset(seed=0)
    assert np.allclose(env.nest_seen_at, env.goal) and env.nest_since == 0.0
    env.pos, env.vel, env.heading = env.goal + [0.0, 0.5], np.zeros(2), 0.0
    env.boxes = np.array([(env.goal[0] - 0.1, env.goal[1] + 0.2, env.goal[0] + 0.1, env.goal[1] + 0.3)])
    obs = env.step(IDLE)[0]
    assert abs(obs[27] - DT / 60.0) < 1e-6


def test_a_box_beyond_the_nest_does_not_hide_it_and_one_behind_her_neither():
    seen = put(BlankRoomEnv(senses="v2"), heading=0.0, **{**BEHIND, "goal": (2.0, 2.0), "boxes": [(2.5, 1.5, 3.0, 2.5)]})
    assert np.allclose(seen[4:7], [1.0, 0.0, 0.5], atol=1e-6)
    behind = put(BlankRoomEnv(senses="v2"), heading=0.0, **{**BEHIND, "goal": (2.0, 2.0), "boxes": [(0.2, 1.5, 0.6, 2.5)]})
    assert np.allclose(behind[4:7], [1.0, 0.0, 0.5], atol=1e-6)


def test_person_closeness_is_zero_when_gone_and_real_when_here():
    env = BlankRoomEnv(senses="v2")
    put(env, heading=0.0, **BEHIND)
    env.person = (0.0, 0.0, 0.0)
    assert env._obs()[30] == 0.0
    env.person = (0.0, 1.0, 0.5)
    assert abs(env._obs()[30] - 0.75) < 1e-6


def test_reserved_columns_stay_exactly_zero_in_both_nets_after_training(tmp_path):
    pytest.importorskip("stable_baselines3", reason="CI has no training library")
    import train
    lesson = Lesson("v2_unit", 3, 2048, 0, 9, 999, stack=4, env_kwargs={"senses": "v2"})
    model = train.train(lesson, steps=2048, verbose=0, log_dir=tmp_path)
    cols = [k * LOOK["v2"] + i for k in range(4) for i in sorted(RESERVED)]
    live = [c for c in range(4 * LOOK["v2"]) if c not in cols]
    for net in (model.policy.mlp_extractor.policy_net, model.policy.mlp_extractor.value_net):
        w = net[0].weight.detach().numpy()
        assert w.shape[1] == 4 * LOOK["v2"]
        assert not w[:, cols].any()
        assert w[:, live].any()


def test_v2_slots_mean_what_the_design_says():
    state = dict(room=(4, 4), pos=(1.0, 2.5), heading=1.1, vel=(0.2, -0.1), goal=(2.5, 3.0))
    v1 = put(BlankRoomEnv(), **state)
    v2 = put(BlankRoomEnv(senses="v2"), **state)
    assert np.allclose(v2[0:2], [np.sin(1.1), np.cos(1.1)], atol=1e-6)
    assert np.allclose(v2[2:4], v1[4:6], atol=1e-6) and np.allclose(v2[0:2], v1[2:4], atol=1e-6)
    assert np.allclose(v2[4:6], v1[6:8], atol=1e-6)
    assert abs(np.hypot(*v2[4:6]) - 1) < 1e-6
    assert abs(v2[6] - min(np.hypot(1.5, 0.5) / FEELER_RANGE, 1.0)) < 1e-6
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
        observation_space = spaces.Box(-1.0, 1.0, shape=(LOOK["v2"],), dtype=np.float32)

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
    assert [e.observation_space.shape for e in made] == [(LOOK["v2"],), (21,)]


def test_a_model_that_sees_v2_looks_stacks_by_31():
    class Sized:
        class observation_space:
            shape = (186,)

    assert gate.stack_of(Sized, "v2") == 6


@pytest.mark.usefixtures("old_body")
def test_v1_stays_the_default_and_is_unchanged():
    for seed, want in V1_AFTER_5_FORWARD.items():
        env = BlankRoomEnv(n_boxes=3)
        env.reset(seed=seed)
        for _ in range(5):
            obs = env.step(1)[0]
        assert env.observation_space.shape == (21,)
        assert np.allclose(obs, want, atol=1e-9)


def test_reserved_columns_are_zeroed_from_scratch_but_not_on_a_warm_start(tmp_path, monkeypatch):
    pytest.importorskip("stable_baselines3", reason="CI has no training library")
    import train
    calls = []
    real = train.zero_reserved
    monkeypatch.setattr(train, "zero_reserved", lambda model, stack: (calls.append(stack), real(model, stack)))
    monkeypatch.setattr(train, "MODELS", tmp_path)
    kwargs = {"senses": "v2"}
    base = Lesson("base", 3, 2048, 0, 9, 999, stack=4, env_kwargs=kwargs)
    train.train(base, steps=2048, verbose=0, log_dir=tmp_path / "a").save(tmp_path / "base_seed0.zip")
    assert calls == [4]
    warm = Lesson("warm", 3, 2048, 0, 9, 999, stack=4, env_kwargs=kwargs, start_from="base")
    train.train(warm, steps=2048, verbose=0, log_dir=tmp_path / "b")
    assert calls == [4]
