import numpy as np

import homes
from belfy_env import FORWARD, IDLE, LOOK, BlankRoomEnv

BOX = [[2.0, 1.8, 2.4, 2.2]]


def nose_to_box(soft, speed=0.03):
    env = BlankRoomEnv(senses="v2", feel_soft=True)
    env.reset(seed=0)
    env.boxes, env.soft = np.array(BOX), np.array([soft])
    env.pos, env.heading, env.vel = np.array([1.7, 2.0]), 0.0, np.array([speed, 0.0])
    env.goal = np.array([3.5, 3.5])
    return env


def test_the_touch_slot_is_off_unless_asked_so_old_brains_still_load():
    assert BlankRoomEnv(senses="v2").reset(seed=0)[0].shape == (LOOK["v2"],)
    assert BlankRoomEnv(senses="v2", feel_soft=True).reset(seed=0)[0].shape == (LOOK["v2"] + 1,)


def test_no_touch_yet_reads_zero():
    env = BlankRoomEnv(senses="v2", feel_soft=True)
    assert env.reset(seed=0)[0][-1] == 0.0


def test_a_gentle_touch_on_a_soft_box_reads_soft():
    env = nose_to_box(True)
    obs = env.step(IDLE)[0]
    assert obs[-1] == 1.0


def test_a_gentle_touch_on_a_hard_box_reads_hard():
    env = nose_to_box(False)
    obs = env.step(IDLE)[0]
    assert obs[-1] == -1.0


def test_a_room_wall_is_hard_and_the_feel_stays_until_the_next_touch():
    env = BlankRoomEnv(senses="v2", feel_soft=True)
    env.reset(seed=0)
    env.pos, env.heading, env.vel = np.array([3.6, 2.0]), 0.0, np.zeros(2)
    looks = [env.step(FORWARD)[0][-1] for _ in range(30)]
    assert looks[-1] == -1.0
    env.pos, env.vel = np.array([2.0, 2.0]), np.zeros(2)
    assert env.step(IDLE)[0][-1] == -1.0, "she remembers her last touch"


def test_in_the_house_only_the_bed_is_soft():
    home = homes.make_home(2000, 9)
    soft = homes.soft(home)
    kinds = ["wall"] * len(home["walls"]) + [p["type"] for p, s in zip(home["furniture"], homes.solid(home)) if s]
    assert len(soft) == len(homes.boxes(home))
    assert [k for k, s in zip(kinds, soft) if s] == [k for k in kinds if k == "bed"]
    assert "bed" in kinds
