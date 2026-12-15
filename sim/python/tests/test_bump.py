import numpy as np

import belfy_env
import gate
from belfy_env import FORWARD, IDLE, BlankRoomEnv

BOX = [[2.0, 1.8, 2.4, 2.2]]
BUMP = 15


def touching(env, speed):
    """Reset, then park her just off the box's left face, nose to it, moving toward it at `speed`."""
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.array(BOX)
    env.pos, env.heading, env.vel = np.array([1.7, 2.0]), 0.0, np.array([speed, 0.0])
    env.goal = np.array([3.5, 3.5])
    env.nest_seen_at = None
    return env


def test_a_long_push_flags_only_the_first_look_after_contact():
    env = touching(BlankRoomEnv(senses="v2"), 0.2)
    flags, hits = [], []
    for _ in range(8):
        obs, _, _, _, info = env.step(FORWARD)
        flags.append(float(obs[BUMP]))
        hits.append(info["wall_hit"])
    assert hits == [True] * 8, "she should keep pushing into the box"
    assert flags == [1.0] + [0.0] * 7, f"slot 15 should flag the first look only, got {flags}"


def test_a_slow_touch_flags_nothing():
    env = touching(BlankRoomEnv(senses="v2"), 0.03 / 0.9)
    obs, _, _, _, info = env.step(IDLE)
    assert info["wall_hit"] and 0.03 < belfy_env.BUMP_MIN_SPEED_CHANGE
    assert obs[BUMP] == 0.0, f"a 0.03 m/s touch is under BUMP_MIN_SPEED_CHANGE, got {obs[BUMP]}"


def test_a_hit_at_0_10_flags_exactly_once():
    env = touching(BlankRoomEnv(senses="v2"), 0.10 / 0.9)
    flags = []
    for _ in range(4):
        obs = env.step(IDLE)[0]
        flags.append(float(obs[BUMP]))
    assert flags[0] == 1.0 and sum(flags) == 1.0, f"a 0.10 m/s hit should flag once, got {flags}"


def test_backing_off_and_hitting_again_flags_again():
    env = touching(BlankRoomEnv(senses="v2"), 0.2)
    assert env.step(IDLE)[0][BUMP] == 1.0
    env.pos, env.vel = np.array([1.5, 2.0]), np.array([0.0, 0.0])
    assert env.step(IDLE)[0][BUMP] == 0.0
    env.pos, env.vel = np.array([1.7, 2.0]), np.array([0.2, 0.0])
    assert env.step(IDLE)[0][BUMP] == 1.0, "a fresh contact after a free step is a new onset"


def test_reset_clears_the_flag():
    env = touching(BlankRoomEnv(senses="v2"), 0.2)
    env.step(IDLE)
    env.reset(seed=1)
    assert env._obs()[BUMP] == 0.0


class Pusher(BlankRoomEnv):
    """Every trip starts nose to a box and 16 steps long, and the flags she saw are kept."""

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        touching(self, 0.2)
        self.max_steps = 16
        self.flags = []
        return self._obs(), {}

    def step(self, action):
        out = super().step(action)
        self.flags.append(float(out[0][BUMP]))
        return out


def test_the_gate_still_counts_every_pushing_step_as_a_hit():
    env = Pusher(senses="v2")
    _, hits, steps, *_ = gate.run_episode(env, lambda obs: FORWARD, 0)
    assert sum(env.flags) == 1.0, "slot 15 flags the first contact only"
    assert (hits, steps) == (16, 16), f"the gate must count all 16 pushing steps as hits, got {hits} in {steps}"


def test_a_graze_along_the_wall_flags_nothing():
    env = BlankRoomEnv(senses="v2")
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.zeros((0, 4))
    env.pos, env.heading, env.vel = np.array([0.301, 2.0]), 0.0, np.array([-0.02, 0.29])
    obs, _, _, _, info = env.step(IDLE)
    assert info["wall_hit"], "the graze should still count as a hit for the gate"
    assert obs[BUMP] == 0.0, f"only 0.018 m/s went into the wall, got {obs[BUMP]}"


def test_pressing_on_from_rest_flags_once_in_total():
    env = BlankRoomEnv(senses="v2")
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.zeros((0, 4))
    env.pos, env.heading, env.vel = np.array([belfy_env.RADIUS, 2.0]), np.pi, np.zeros(2)
    flags = [float(env.step(a)[0][BUMP]) for a in [IDLE, FORWARD] * 3]
    assert flags == [0.0] * 6, f"pressing a wall she already touches is not a new contact, got {flags}"


def test_reset_clears_in_contact():
    env = touching(BlankRoomEnv(senses="v2"), 0.2)
    env.in_contact = {4}
    BlankRoomEnv.reset(env, seed=1)
    env.boxes = np.array(BOX)
    env.pos, env.heading, env.vel = np.array([1.7, 2.0]), 0.0, np.array([0.10 / 0.9, 0.0])
    assert env.step(IDLE)[0][BUMP] == 1.0, "the first hit after a reset must flag"


def test_sliding_along_a_wall_into_a_box_flags_the_box_hit_once():
    env = BlankRoomEnv(senses="v2")
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.array([[2.0, 0.0, 2.4, 0.6]])
    env.pos, env.heading, env.vel = np.array([1.5, 0.3]), 0.0, np.array([0.3, 0.0])
    env.goal, env.nest_seen_at = np.array([3.5, 3.5]), None
    steps = [env.step(FORWARD) for _ in range(12)]
    first_hit = next(i for i, s in enumerate(steps) if s[4]["wall_hit"])
    flags = [float(s[0][BUMP]) for s in steps]
    assert flags[first_hit] == 1.0 and sum(flags) == 1.0, f"the box hit should flag once, got {flags}"


def in_open_room(pos, vel):
    env = BlankRoomEnv(senses="v2")
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.zeros((0, 4))
    env.pos, env.heading, env.vel = np.array(pos), 0.0, np.array(vel)
    env.goal, env.nest_seen_at = np.array([3.5, 3.5]), None
    return env


def test_a_slow_new_touch_flags_nothing():
    env = in_open_room([1.0, 0.301], [0.0, -0.02])
    obs, _, _, _, info = env.step(IDLE)
    assert info["wall_hit"] and obs[BUMP] == 0.0, f"a 0.018 m/s head-on touch is under the threshold, got {obs[BUMP]}"


def test_a_corner_hit_flags_one_look():
    env = in_open_room([0.301, 0.301], [-0.2, -0.2])
    flags = [float(env.step(IDLE)[0][BUMP]) for _ in range(3)]
    assert flags == [1.0, 0.0, 0.0], f"two walls joining at once is still one bump, got {flags}"


def test_a_slow_corner_touch_does_not_add_up_two_walls():
    env = in_open_room([0.301, 0.301], [-0.03, -0.03])
    obs, _, _, _, info = env.step(IDLE)
    assert info["wall_hit"] and obs[BUMP] == 0.0, f"each wall gets under 0.05 m/s, so no bump, got {obs[BUMP]}"


def test_leaving_a_wall_and_hitting_it_again_flags_again():
    env = in_open_room([0.301, 2.0], [-0.2, 0.0])
    assert env.step(IDLE)[0][BUMP] == 1.0
    env.pos, env.vel = np.array([0.8, 2.0]), np.zeros(2)
    assert env.step(IDLE)[0][BUMP] == 0.0
    env.pos, env.vel = np.array([0.301, 2.0]), np.array([-0.2, 0.0])
    assert env.step(IDLE)[0][BUMP] == 1.0, "the same wall after a free step is a new contact"


def test_driving_into_a_gap_narrower_than_her_body_flags_once():
    env = BlankRoomEnv(senses="v2")
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.array([[2.0, 1.0, 2.6, 1.75], [2.0, 2.25, 2.6, 3.0]])
    env.pos, env.heading, env.vel = np.array([1.5, 2.0]), 0.0, np.array([0.3, 0.0])
    env.goal, env.nest_seen_at = np.array([3.5, 3.5]), None
    flags = [float(env.step(FORWARD)[0][BUMP]) for _ in range(20)]
    assert sum(flags) == 1.0, f"a wedge is one contact and should flag once, got {flags}"


def test_leaving_one_surface_while_pressing_another_flags_nothing():
    env = BlankRoomEnv(senses="v2")
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.array([[0.0, 0.0, 0.5, 0.7]])
    env.pos, env.heading, env.vel = np.array([0.3, 1.0]), np.pi * 0.85, np.array([0.0, 0.1])
    env.goal, env.nest_seen_at, env.in_contact = np.array([3.5, 3.5]), None, {0, 4}
    flags = [float(env.step(FORWARD)[0][BUMP]) for _ in range(3)]
    assert flags == [0.0, 0.0, 0.0], f"the wall was already touched and nothing new was hit, got {flags}"


def test_a_wall_press_does_not_lend_its_speed_to_a_slow_box_touch():
    env = BlankRoomEnv(senses="v2")
    BlankRoomEnv.reset(env, seed=0)
    env.boxes = np.array([[0.0, 2.6, 0.5, 3.0]])
    env.pos, env.heading, env.vel = np.array([0.3, 2.2995]), np.pi, np.array([0.0, 0.02])
    env.goal, env.nest_seen_at, env.in_contact = np.array([3.5, 0.5]), None, {0}
    obs, _, _, _, info = env.step(FORWARD)
    assert info["wall_hit"] and obs[BUMP] == 0.0, f"only 0.018 m/s went into the box, got {obs[BUMP]}"
