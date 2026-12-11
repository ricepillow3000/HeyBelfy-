import numpy as np
from gymnasium.utils.env_checker import check_env

from belfy_env import BlankRoomEnv, MAX_SPEED, ROOM, RADIUS

IDLE, FORWARD, BACK, LEFT, RIGHT = range(5)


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


def test_episode_stops_after_400_steps():
    env = make()
    env.goal = np.array([3.9, 3.9])
    for _ in range(400):
        _, _, terminated, truncated, _ = env.step(IDLE)
        if terminated or truncated:
            break
    assert truncated


def test_goal_is_visible_up_close():
    env = make()
    env.pos = np.array([2.0, 2.0])
    env.goal = np.array([2.27, 2.0])
    obs = env._obs()
    assert obs.shape == (13,)
    assert np.isclose(np.linalg.norm(obs[6:8]), 1.0, atol=1e-3)
    assert np.isclose(obs[12], 0.27 / ROOM, atol=1e-3)
