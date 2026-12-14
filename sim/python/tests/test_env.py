import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

import belfy_env
from belfy_env import BlankRoomEnv, FEELER_RANGE, FORWARD, IDLE, LEFT, LEVEL2_BOXES, MAX_SPEED, ROOM, RADIUS, nest_reachable


def make(seed=0):
    env = BlankRoomEnv()
    env.reset(seed=seed)
    return env


def test_gymnasium_check_passes():
    check_env(BlankRoomEnv(), skip_render_check=True)


def test_wall_hit_is_negative_and_she_stays_inside():
    env = make()
    env.pos = np.array([3.5, 2.0])
    env.vel = np.array([MAX_SPEED, 0.0])
    env.heading = 0.0
    env.goal = np.array([0.5, 2.0])
    hit = None
    for _ in range(30):
        _, reward, _, _, info = env.step(FORWARD)
        assert RADIUS <= env.pos[0] <= ROOM - RADIUS
        if info["wall_hit"]:
            hit = reward
            break
    assert hit is not None and hit < 0


def test_reaching_goal_ends_episode_with_positive_reward():
    env = make()
    env.pos = np.array([2.0, 2.0])
    env.vel = np.zeros(2)
    env.goal = np.array([2.0, 2.0])
    _, reward, terminated, _, info = env.step(IDLE)
    assert terminated and reward > 0 and info["reached_goal"]


def test_fast_pass_over_goal_does_not_count():
    env = make()
    env.pos = np.array([2.0, 2.0])
    env.vel = np.array([MAX_SPEED, 0.0])
    env.goal = np.array([2.0, 2.0])
    _, _, terminated, _, _ = env.step(IDLE)
    assert not terminated


def test_drag_slows_her_down_when_idle():
    env = make()
    env.pos = np.array([1.0, 2.0])
    env.vel = np.array([0.4, 0.0])
    env.goal = np.array([3.5, 3.5])
    speeds = [np.linalg.norm(env.vel)]
    for _ in range(10):
        env.step(IDLE)
        speeds.append(np.linalg.norm(env.vel))
    assert all(b < a for a, b in zip(speeds, speeds[1:]))
    assert speeds[-1] > 0  # she glides, she does not stop dead


def test_same_seed_same_episode():
    def run(seed):
        env = BlankRoomEnv()
        obs, _ = env.reset(seed=seed)
        out = [np.append(obs, 0.0)]
        for a in [1, 1, 3, 1, 4, 2, 0, 1] * 5:
            obs, reward, *_ = env.step(a)
            out.append(np.append(obs, reward))
        return np.array(out)

    assert np.array_equal(run(7), run(7))
    assert not np.array_equal(run(7), run(8))


def test_speed_never_exceeds_the_cap():
    env = make()
    for _ in range(300):
        env.step(FORWARD)
        assert np.linalg.norm(env.vel) <= MAX_SPEED + 1e-9
    env.vel = np.array([5.0, 5.0])
    env.step(IDLE)
    assert np.linalg.norm(env.vel) <= MAX_SPEED + 1e-9


def test_episode_stops_after_667_steps():
    env = make()
    env.goal = np.array([3.9, 3.9])
    for _ in range(667):
        _, _, terminated, truncated, _ = env.step(IDLE)
        if terminated or truncated:
            break
    assert truncated


def test_goal_is_visible_up_close():
    env = make()
    env.pos = np.array([2.0, 2.0])
    env.goal = np.array([2.27, 2.0])
    obs = env._obs()
    assert obs.shape == (21,)
    assert np.isclose(np.linalg.norm(obs[6:8]), 1.0, atol=1e-3)
    assert np.isclose(obs[12], 0.27 / ROOM, atol=1e-3)


def boxed(seed=0):
    env = BlankRoomEnv(n_boxes=3)
    env.reset(seed=seed)
    return env


def test_boxes_are_inside_and_leave_room_around_start_and_nest():
    for seed in range(50):
        env = boxed(seed)
        assert env.boxes.shape == (3, 4)
        for x0, y0, x1, y1 in env.boxes:
            assert 0 <= x0 < x1 <= ROOM and 0 <= y0 < y1 <= ROOM
            assert 0.4 <= x1 - x0 <= 0.8 and 0.4 <= y1 - y0 <= 0.8
            for p in (env.pos, env.goal):
                gap = np.hypot(max(x0 - p[0], 0, p[0] - x1), max(y0 - p[1], 0, p[1] - y1))
                assert gap >= 0.4


def test_pushing_into_a_box_never_overlaps_it_and_counts_as_a_hit():
    env = boxed()
    env.boxes = np.array([[2.0, 1.6, 2.6, 2.2]])
    env.pos = np.array([1.0, 1.9])
    env.vel = np.zeros(2)
    env.heading = 0.0
    env.goal = np.array([0.5, 0.5])
    hits = 0
    for _ in range(200):
        _, _, _, _, info = env.step(FORWARD)
        hits += info["wall_hit"]
        nearest = np.array([np.clip(env.pos[0], 2.0, 2.6), np.clip(env.pos[1], 1.6, 2.2)])
        assert np.linalg.norm(env.pos - nearest) >= RADIUS - 1e-9
    assert hits > 0


def test_forward_feeler_sees_a_box_and_a_clear_feeler_sees_the_wall():
    env = boxed()
    env.boxes = np.array([[2.0, 1.6, 2.6, 2.2]])
    env.pos = np.array([1.0, 1.9])
    env.heading = 0.0
    obs = env._obs()
    assert np.isclose(obs[13], 1.0 / FEELER_RANGE, atol=1e-6)  # box face is 1.0 m ahead
    env.boxes = np.zeros((0, 4))
    env.pos = np.array([3.0, 2.0])
    obs = env._obs()
    assert np.isclose(obs[13], 1.0 / FEELER_RANGE, atol=1e-6)  # wall is 1.0 m ahead
    env.pos = np.array([1.0, 2.0])
    assert np.isclose(env._obs()[13], 1.0, atol=1e-6)  # 3.0 m away, capped at the range


def test_obs_has_feelers_and_default_room_has_no_boxes():
    env = BlankRoomEnv()
    obs, _ = env.reset(seed=0)
    assert obs.shape == (21,) and env.observation_space.shape == (21,)
    assert len(env.boxes) == 0


def overlaps(env):
    return any(env._gap(b, env.pos) < belfy_env.RADIUS - 1e-9 for b in env.boxes)


@pytest.mark.usefixtures("old_body")
def test_she_never_overlaps_a_box_in_a_gap_too_narrow_for_her():
    env = boxed()
    env.boxes = np.array([[1.5, 1.0, 2.1, 2.6], [2.37, 1.0, 2.97, 2.6]])  # 0.27 m gap
    env.pos = np.array([2.235, 0.5])
    env.vel = np.zeros(2)
    env.heading = np.pi / 2
    env.goal = np.array([0.5, 3.5])
    for _ in range(200):
        env.step(FORWARD)
        assert not overlaps(env)


@pytest.mark.usefixtures("old_body")
def test_two_boxes_close_together_cannot_trap_her_inside_one():
    env = boxed()
    env.boxes = np.array([[2.547, 0.214, 3.134, 0.843], [3.408, 0.998, 3.899, 1.658]])
    env.pos = np.array([3.29018622, 0.89939187])
    env.vel = np.array([-0.07553642, 0.07570516])
    env.heading = 2.7999743723270294
    env.goal = np.array([0.5, 3.5])
    env.step(LEFT)
    assert not overlaps(env)


@pytest.mark.usefixtures("old_body")
def test_a_near_miss_past_a_box_corner_is_not_a_hit():
    env = boxed()
    env.boxes = np.array([[2.0, 2.0, 2.6, 2.6]])
    env.pos = np.array([1.88, 1.88])  # corner is 0.17 m away, she is 0.15 m wide
    env.vel = np.zeros(2)
    env.goal = np.array([0.5, 0.5])
    _, _, _, _, info = env.step(IDLE)
    assert not info["wall_hit"]


def test_feeler_sees_a_box_on_her_left_and_one_behind_her_but_not_ahead():
    env = boxed()
    env.heading = 0.0
    env.pos = np.array([1.0, 2.0])
    env.boxes = np.array([[0.8, 2.8, 1.4, 3.2]])  # 0.8 m to her left
    obs = env._obs()
    assert np.isclose(obs[15], 0.8 / FEELER_RANGE, atol=1e-6)
    env.boxes = np.array([[0.2, 1.8, 0.6, 2.2]])  # 0.4 m behind her
    obs = env._obs()
    assert np.isclose(obs[17], 0.4 / FEELER_RANGE, atol=1e-6)
    assert np.isclose(obs[13], 1.0, atol=1e-6)  # forward still sees only the far wall


def test_speed_into_the_box_face_is_zero_after_a_head_on_hit():
    env = boxed()
    env.boxes = np.array([[2.0, 1.6, 2.6, 2.2]])
    env.pos = np.array([1.0, 1.9])
    env.vel = np.zeros(2)
    env.heading = 0.0
    env.goal = np.array([0.5, 0.5])
    for _ in range(200):
        _, _, _, _, info = env.step(FORWARD)
        if info["wall_hit"]:
            break
    assert info["wall_hit"] and env.vel[0] == 0.0


def test_she_slides_along_a_box_face_when_thrusting_diagonally_into_it():
    env = boxed()
    env.boxes = np.array([[2.0, 0.5, 2.6, 3.5]])
    env.pos = np.array([1.5, 1.0])
    env.vel = np.zeros(2)
    env.heading = np.pi / 4
    env.goal = np.array([0.5, 0.5])
    ys = []
    for _ in range(60):
        env.step(FORWARD)
        ys.append(env.pos[1])
    assert np.isclose(env.pos[0], 2.0 - RADIUS, atol=1e-6)  # pressed on the face
    assert ys[-1] - ys[-11] > 0.1  # and still gliding up along it


def test_nest_reachable_sees_a_sealed_pocket():
    start, goal = np.array([0.51, 0.51]), np.array([2.0, 2.0])
    sealed = np.array([[0.2, 0.93, 0.99, 1.53], [0.93, 0.2, 1.53, 0.99], [2.5, 0.5, 3.1, 1.1]])
    assert not nest_reachable(start, goal, sealed)
    assert nest_reachable(start, goal, np.zeros((0, 4)))


def test_grow_spreads_one_cell_to_the_four_sides():
    reached = np.zeros((5, 5), dtype=bool)
    reached[2, 2] = True
    grown = belfy_env.grow(reached)
    assert grown.sum() == 5
    assert grown[2, 2] and grown[1, 2] and grown[3, 2] and grown[2, 1] and grown[2, 3]
    assert reached.sum() == 1


def test_the_nest_is_always_reachable_after_reset():
    for seed in range(200):
        env = BlankRoomEnv(n_boxes=LEVEL2_BOXES)
        env.reset(seed=seed)
        assert nest_reachable(env.pos, env.goal, env.boxes), seed


def wall_between(**kwargs):
    """She is left of a tall box and the nest is right of it, so the way there goes up and over."""
    from belfy_env import path_distance_map
    env = BlankRoomEnv(**kwargs)
    env.reset(seed=0)
    env.boxes = np.array([[1.8, 0.5, 2.2, 3.5]])
    env.pos, env.goal = np.array([1.5, 2.0]), np.array([2.5, 2.0])
    env.vel, env.heading = np.array([0.0, 0.4]), np.pi / 2
    if kwargs.get("path_progress"):
        env._dmap = path_distance_map(env.goal, env.boxes)
    return env


@pytest.mark.usefixtures("old_body")
def test_path_progress_pays_for_going_around_a_box():
    straight = wall_between().step(IDLE)[1]
    around = wall_between(path_progress=True).step(IDLE)[1]
    assert straight < 0 < around, "gliding up toward the open end of the box is progress when the reward counts the walk around it"


@pytest.mark.usefixtures("old_body")
def test_path_distance_is_the_walk_around_the_box_not_the_straight_line():
    env = wall_between(path_progress=True)
    assert env._goal_distance() > 2.5, "the straight line is 1.0 but the walk over the top is much longer"


@pytest.mark.usefixtures("old_body")
def test_the_zone_penalty_charges_for_closing_in_on_a_wall_not_for_backing_off():
    def reward(vx):
        env = wall_between(zone_k=1.5)
        env.pos, env.vel, env.heading = np.array([1.5, 3.8]), np.array([0.0, vx]), np.pi / 2
        env.goal = env.pos.copy()
        return env.step(IDLE)[1]
    assert reward(0.4) < reward(-0.4) - 0.1, "flying at the wall costs more than flying away from it"


def test_path_distance_has_no_jump_at_a_narrow_passage_with_no_grid_cell_in_it():
    from belfy_env import _STEP, path_distance_map
    env = BlankRoomEnv(path_progress=True)
    env.reset(seed=0)
    env.boxes = np.array([[1.0, 0.93, 1.7, 1.53], [1.0, 1.84, 1.7, 2.44]])
    env.goal = np.array([3.3, 1.685])
    env._dmap = path_distance_map(env.goal, env.boxes)
    step, cell = 0.05, _STEP
    dists = []
    for x in np.arange(0.9, 1.81, step):
        env.pos = np.array([x, 1.685])
        dists.append(env._goal_distance())
    jumps = np.abs(np.diff(dists))
    assert jumps.max() <= step + cell + 1e-9, f"one {step} m step moved the path distance by {jumps.max():.2f} m (a legal step can change it by about one step plus one grid cell)"


@pytest.mark.usefixtures("old_body")
def test_a_gap_too_narrow_for_her_is_not_a_shortcut_in_the_path_distance():
    from belfy_env import path_distance_map
    env = BlankRoomEnv(path_progress=True)
    env.reset(seed=0)
    env.boxes = np.array([[1.8, 0.5, 2.2, 1.875], [1.8, 2.125, 2.2, 4.0]])
    env.goal, env.pos = np.array([3.3, 2.0]), np.array([1.0, 2.0])
    env._dmap = path_distance_map(env.goal, env.boxes)
    assert env._goal_distance() > 3.0, f"a 0.25 m gap is too tight for her but the path distance was {env._goal_distance():.2f} m (straight through is 2.3)"


def path_env(boxes, goal):
    from belfy_env import path_distance_map
    env = BlankRoomEnv(path_progress=True)
    env.reset(seed=0)
    env.boxes, env.goal = np.array(boxes), np.array(goal)
    env._dmap = path_distance_map(env.goal, env.boxes)
    return env


@pytest.mark.usefixtures("old_body")
def test_a_corner_gap_too_narrow_for_her_is_not_a_diagonal_shortcut():
    env = path_env([[1, 1, 1.6, 1.6], [1.805, 1.805, 2.405, 2.405]], [2.6, 1])
    env.pos = np.array([1.2, 2.6])
    assert env._goal_distance() >= 2.8, f"the corner gap is 0.29 m, she is 0.30 m wide, but the path distance was {env._goal_distance():.2f} m (the real walk is about 2.89)"


@pytest.mark.parametrize("gap, blocked", [(0.58, True), (0.62, False)])
def test_a_gap_just_under_her_0_60_m_width_is_no_shortcut_and_one_just_over_is(gap, blocked):
    env = path_env([[1.8, 1.0, 2.2, 2.0 - gap / 2], [1.8, 2.0 + gap / 2, 2.2, 3.0]], [3.3, 2.0])
    env.pos = np.array([1.0, 2.0])
    assert (env._goal_distance() > 3.0) == blocked, f"a {gap} m gap against her 0.60 m width: path distance {env._goal_distance():.2f} m (straight through is 2.3)"


def test_path_distance_has_no_jump_inside_a_thin_lane_between_two_boxes():
    env = path_env([[1.0, 0.93, 1.7, 1.5315], [1.0, 1.8335, 1.7, 2.44]], [3.3, 1.6825])
    xs = np.arange(1.02, 1.681, 0.01)
    dists = []
    for x in xs:
        env.pos = np.array([x, 1.6825])
        dists.append(env._goal_distance())
    assert np.abs(np.diff(dists)).max() <= 0.05, f"a 0.01 m step moved the path distance by {np.abs(np.diff(dists)).max():.2f} m"
    assert all(d >= 3.3 - x - 1e-9 for x, d in zip(xs, dists)), "the path distance can never be shorter than the straight line"


@pytest.mark.usefixtures("old_body")
@pytest.mark.parametrize("gap", [0.2899, 0.2956, 0.2991])
def test_no_corner_gap_under_her_width_is_a_shortcut(gap):
    o = gap / np.sqrt(2)
    env = path_env([[1, 1, 1.6, 1.6], [1.6 + o, 1.6 + o, 2.2 + o, 2.2 + o]], [2.6, 1])
    env.pos = np.array([1.2, 2.6])
    assert env._goal_distance() >= 2.8, f"a {gap} m corner gap is under her 0.30 m width but the path distance was {env._goal_distance():.2f} m"


@pytest.mark.usefixtures("old_body")
def test_the_path_map_keeps_its_exact_distances():
    from belfy_env import path_distance_map
    expected = {
        0: {(10, 10): 0.13472776536457443, (40, 40): 2.1599751004227112, (70, 20): 2.9796781770355545},
        7: {(10, 10): 2.484649215995919, (40, 40): np.inf, (70, 20): 0.7127221347554584},
        31: {(10, 10): 2.60939388661899, (40, 40): 0.537286903752929, (70, 20): 1.3502536338008126},
    }
    env = BlankRoomEnv(n_boxes=3)
    for seed, cells in expected.items():
        env.reset(seed=seed)
        d, _ = path_distance_map(env.goal, env.boxes)
        for cell, want in cells.items():
            assert np.isclose(d[cell], want, rtol=0, atol=1e-9), f"seed {seed} cell {cell}: {d[cell]} not {want}"


def test_the_fast_clear_agrees_with_the_full_clear():
    from belfy_env import ROOM, _clear, _clear_many
    rng = np.random.default_rng(0)
    env = BlankRoomEnv(n_boxes=3)
    for seed in range(5):
        env.reset(seed=seed)
        p = rng.uniform(0, ROOM, (100000, 2))
        q = p + rng.normal(0, 0.15, p.shape)
        fast = _clear_many(p, q, env.boxes, np.ones(len(p), bool))
        assert np.array_equal(fast, _clear(p, q, env.boxes)), f"seed {seed}: {np.sum(fast != _clear(p, q, env.boxes))} segments disagree"
