import json
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
from brain import Brain
from real_body import (
    BODY,
    BODY_R,
    FLAP_COST,
    NOMINAL,
    RANGES,
    SLOTS,
    STACK,
    RealBodyEnv,
    export_brain,
    pool,
    status_look,
)

LOOK = len(SLOTS)
DID = slice(4, 9)
NOSE = BODY["body_offsets_m"][0] + BODY_R


def place(env, pos, heading=0.0, vel=(0.0, 0.0), room=(4.0, 4.0)):
    env.room, env.boxes = np.array(room, float), np.zeros((0, 4))
    env.pos, env.heading, env.vel = np.array(pos, float), heading, np.array(vel, float)


def newest(obs):
    return obs[-LOOK:]


PAIR = {"balloon_diameter_in": 28, "balloon_count": 2}
PAIR_R = 28 * 0.0254 / 2 / 1.3110
AIM = np.radians(28)


def body_copy(tmp_path, **values):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    for key, value in values.items():
        raw[key]["value"] = value
    path = tmp_path / f"body_{len(list(tmp_path.iterdir()))}.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def wall_reading_m(env):
    env.reset(seed=10_040)
    looks = []
    for _ in range(200):
        place(env, (2.0, 2.0))
        looks.append(newest(env.step(E.IDLE)[0])[0])
    return float(np.median(looks)) * 4


def wall_stop_m(env):
    env.reset(seed=10_042)
    place(env, (3.95, 2.0), vel=(0.05, 0.0))
    env.step(E.IDLE)
    return 4 - env.pos[0]


def test_her_sim_size_comes_from_the_balloon_size(tmp_path):
    small = RealBodyEnv(body_path=body_copy(tmp_path, balloon_count=1, balloon_diameter_in=28))
    big = RealBodyEnv(body_path=body_copy(tmp_path, balloon_count=1, balloon_diameter_in=36))
    pair = RealBodyEnv(body_path=body_copy(tmp_path, **PAIR, balloon_layout="side_by_side"))
    assert wall_reading_m(small) == pytest.approx(2 - 0.271, abs=0.01)
    assert wall_reading_m(big) == pytest.approx(2 - 0.349, abs=0.01)
    assert wall_reading_m(pair) == pytest.approx(2 - 2 * 0.271, abs=0.01)
    assert wall_stop_m(small) == pytest.approx(0.271, abs=0.001)
    assert wall_stop_m(big) == pytest.approx(0.349, abs=0.001)
    assert wall_stop_m(pair) == pytest.approx(2 * 0.271, abs=0.001)


@pytest.mark.parametrize("wall", ["room", "box"])
def test_side_by_side_bumps_into_what_she_clears_stacked(tmp_path, wall):
    def bump(layout):
        env = RealBodyEnv(body_path=body_copy(tmp_path, **PAIR, balloon_layout=layout))
        env.reset(seed=10_043)
        place(env, (2.0, 2.0), heading=np.pi / 2, vel=(0.0, 0.1))
        if wall == "room":
            env.room = np.array([4.0, 2 + PAIR_R + 0.05])
        else:
            env.boxes = np.array([[1.5, 2 + PAIR_R + 0.05, 2.5, 3.0]])
        return env.step(E.IDLE)[4]["hard"]

    assert bump("side_by_side") and not bump("stacked")


def test_her_back_balloon_swings_into_a_wall_when_she_turns(tmp_path):
    def bump(layout):
        env = RealBodyEnv(body_path=body_copy(tmp_path, **PAIR, balloon_layout=layout))
        env.reset(seed=10_045)
        place(env, (2.0, PAIR_R + 0.02))
        env.spin = -0.3
        return env.step(E.IDLE)[4]["hard"]

    assert bump("side_by_side") and not bump("stacked")


def test_her_sensors_sit_on_her_front_balloon_and_turn_with_her(tmp_path):
    for layout, ahead in (("side_by_side", PAIR_R), ("stacked", 0.0)):
        env = RealBodyEnv(body_path=body_copy(tmp_path, **PAIR, balloon_layout=layout, left_present=True))
        env.reset(seed=10_044)
        looks = []
        for _ in range(200):
            place(env, (2.0, 2.0), heading=np.pi / 2)
            looks.append(newest(env.step(E.IDLE)[0]))
        front, left = np.median(looks, axis=0)[:2] * 4
        assert front == pytest.approx(2 - ahead - PAIR_R, abs=0.01), layout
        assert left == pytest.approx((2 - ahead) / np.cos(AIM) - PAIR_R, abs=0.01), layout


@pytest.mark.parametrize("count, inches", [(1, 36), (2, 28)])
def test_she_never_starts_inside_a_wall_or_box(tmp_path, count, inches):
    path = body_copy(tmp_path, balloon_count=count, balloon_diameter_in=inches)
    env = RealBodyEnv(homes=pool(range(10_000, 10_040), (0, 5, 9)), body_path=path)
    for seed in range(10_000, 10_120):
        env.reset(seed=seed)
        start = env.pos.copy()
        env.step(E.IDLE)
        assert np.array_equal(env.pos, start), seed


def test_a_body_copy_with_more_thrust_flies_her_faster(tmp_path):
    def speed(env):
        env.reset(seed=10_041)
        place(env, (2.0, 15.0), room=(30.0, 30.0))
        for _ in range(30):
            env.step(E.FORWARD)
        return np.linalg.norm(env.vel)

    assert speed(RealBodyEnv(body_path=body_copy(tmp_path, thrust_m_s2=4 * NOMINAL.thrust))) > 1.5 * speed(RealBodyEnv())


def test_a_body_copy_missing_a_key_fails_when_the_sim_opens_it(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    del raw["drag_per_m"]
    path = tmp_path / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="drag_per_m"):
        RealBodyEnv(body_path=path)


LEFT_M = (BODY_R / np.sin(AIM) - BODY_R + BODY["stop_mm"] / 1000) / 2


def left_wall_room(env):
    place(env, (2.0, 2.0), room=(4.0, 2.0 + (LEFT_M + BODY_R) * np.sin(AIM)))


@pytest.mark.parametrize("left_present", [True, False])
def test_her_reflex_backs_off_only_from_what_a_fitted_sensor_sees(tmp_path, left_present):
    env = RealBodyEnv(body_path=body_copy(tmp_path, left_present=left_present, sensor_noise_m=0.0, sensor_dropout=0.0))
    env.reset(seed=10_046)
    left_wall_room(env)
    for _ in range(4):
        env.step(E.FORWARD)
    assert (env.pos[0] > 2.0) != left_present


@pytest.mark.parametrize("left_present", [True, False])
def test_the_sim_gives_her_brain_the_look_the_laptop_makes_from_the_board(tmp_path, left_present):
    env = RealBodyEnv(body_path=body_copy(tmp_path, left_present=left_present, sensor_noise_m=0.0, sensor_dropout=0.0))
    env.reset(seed=10_047)
    for _ in range(2):
        left_wall_room(env)
        obs, *_ = env.step(E.IDLE)
    front_mm = round((2.0 - BODY["body_offsets_m"][0] - BODY_R) * 1000)
    board = {"forward_mm": front_mm, "angled_mm": round(LEFT_M * 1000) if left_present else 9999, "tof_ok": [1, int(left_present)]}
    assert newest(obs) == pytest.approx(status_look(board, E.IDLE, board), abs=1e-3)


def test_she_senses_two_noisy_distances_and_nothing_else(tmp_path):
    env = RealBodyEnv(body_path=body_copy(tmp_path, **PAIR, balloon_layout="stacked", left_present=True))
    env.reset(seed=10_001)
    looks = []
    for _ in range(400):
        place(env, (2.0, 2.0))
        obs, *_ = env.step(E.IDLE)
        assert obs.shape == (STACK * LOOK,) and obs.min() >= -1 and obs.max() <= 1
        looks.append(newest(obs))
    front, left = np.array(looks)[:, 0], np.array(looks)[:, 1]
    assert abs(np.median(front) - (4 - 2 - PAIR_R) / 4) < 0.01
    assert abs(np.median(left) - (2 / np.cos(AIM) - PAIR_R) / 4) < 0.01
    assert 0.01 < np.mean(front == 1.0) < 0.15
    assert front.std() > 0
    place(env, (0.5, 2.0))
    obs, *_ = env.step(E.IDLE)
    assert newest(obs)[0] == 1.0


def test_she_remembers_her_last_move_and_last_looks_oldest_first():
    env = RealBodyEnv()
    obs, _ = env.reset(seed=10_002)
    assert not obs[:-LOOK].any() and not newest(obs)[DID].any()
    after, *_ = env.step(E.FORWARD)
    assert list(newest(after)[DID]) == [0, 1, 0, 0, 0]
    assert np.array_equal(after[-2 * LOOK:-LOOK], newest(obs))


def test_the_change_slots_show_a_wall_coming_closer():
    env = RealBodyEnv()
    env.reset(seed=10_003)
    place(env, (1.0, 2.0), vel=(0.14, 0.0))
    changes = [newest(env.step(E.IDLE)[0])[2] for _ in range(30)]
    assert np.median(changes) < -0.2


def test_a_fast_hit_is_hard_and_costs_more_than_a_soft_touch():
    env = RealBodyEnv()
    env.reset(seed=10_004)
    place(env, (4 - NOSE - 0.005, 2.0), vel=(0.1, 0.0))
    _, reward, _, _, info = env.step(E.FORWARD)
    assert info["hard"] and reward < -1
    env.reset(seed=10_004)
    place(env, (4 - NOSE - 0.005, 2.0), vel=(0.03, 0.0))
    _, reward, _, _, info = env.step(E.IDLE)
    assert not info["hard"] and reward >= 0


def test_the_firmware_reflex_backs_her_off_a_near_wall_unless_she_coasts():
    env = RealBodyEnv()
    env.reset(seed=10_005)
    place(env, (4 - NOSE - 0.3, 2.0))
    for _ in range(4):
        env.step(E.FORWARD)
    assert env.vel[0] < 0
    env.reset(seed=10_005)
    place(env, (4 - NOSE - 0.3, 2.0))
    for _ in range(4):
        env.step(E.IDLE)
    assert not env.vel.any()


def test_flapping_costs_a_little_and_coasting_is_free():
    env = RealBodyEnv()
    env.reset(seed=10_006)
    _, reward, _, _, info = env.step(E.IDLE)
    assert reward == info["new_floor"]
    _, reward, _, _, info = env.step(E.LEFT)
    assert reward == pytest.approx(info["new_floor"] - FLAP_COST)


def test_flying_faster_than_a_gentle_touch_costs_every_tick():
    def coast(speed):
        env = RealBodyEnv()
        env.reset(seed=10_009)
        place(env, (15.0, 15.0), vel=(speed, 0.0), room=(30.0, 30.0))
        _, reward, _, _, info = env.step(E.IDLE)
        return reward - info["new_floor"]

    assert coast(0.04) == 0
    assert coast(0.10) < coast(0.08) < 0


def test_she_speeds_up_slowly_like_the_real_balloon():
    env = RealBodyEnv()
    env.reset(seed=10_007)
    place(env, (2.0, 15.0), room=(30.0, 30.0))
    top = np.sqrt(env.body["default_power"] * NOMINAL.thrust / NOMINAL.drag)
    speeds = []
    for _ in range(400):
        env.step(E.FORWARD)
        speeds.append(np.linalg.norm(env.vel))
    assert speeds[9] < top / 3
    assert speeds[-1] == pytest.approx(top, rel=0.05)


def test_a_draft_pushes_her_even_while_she_coasts():
    def drift(air):
        env = RealBodyEnv(air=air)
        env.reset(seed=10_008)
        place(env, (15.0, 15.0), room=(30.0, 30.0))
        for _ in range(400):
            env.step(E.IDLE)
        return np.linalg.norm(env.vel)

    assert drift(0.0) == 0.0
    assert 0.01 < drift(0.05) <= 0.05


def test_training_shakes_her_physics_inside_the_researched_ranges_and_judging_uses_the_middle():
    shaken = [RealBodyEnv(shake=True) for _ in range(8)]
    for seed, env in enumerate(shaken, 10_010):
        env.reset(seed=seed)
        assert all(lo <= v <= hi for v, (lo, hi) in zip(env.physics, RANGES))
    assert len({env.physics for env in shaken}) == 8
    env = RealBodyEnv()
    env.reset(seed=10_020)
    assert env.physics == NOMINAL


def test_the_laptop_turns_the_body_status_into_the_same_look():
    first = {"forward_mm": 1700, "angled_mm": 9999, "tof_ok": [1, 1]}
    assert status_look(first, None, None) == [0.425, 1.0, 0.0, 0.0, 0, 0, 0, 0, 0, 0.0]
    second = {"forward_mm": 1650, "angled_mm": 30, "tof_ok": [1, 1]}
    assert status_look(second, E.LEFT, first) == pytest.approx([0.4125, 0.0075, -0.5, -1.0, 0, 0, 0, 1, 0, 1.0])
    broken = {"forward_mm": 500, "angled_mm": 1000, "tof_ok": [0, 1]}
    assert status_look(broken, E.FORWARD, None)[0] == 0.0 and status_look(broken, E.FORWARD, None)[-1] == 1.0


@pytest.mark.parametrize("angled_mm", [9999, 300])
def test_a_left_sensor_that_is_not_ok_reads_as_nothing_there_like_her_reflex_treats_it(angled_mm):
    one_eye = {"forward_mm": 1700, "angled_mm": angled_mm, "tof_ok": [1, 0]}
    assert status_look(one_eye, E.FORWARD, one_eye) == [0.425, 1.0, 0.0, 0.0, 0, 1, 0, 0, 0, 0.0]


def test_training_can_never_open_a_judging_house():
    with pytest.raises(ValueError):
        RealBodyEnv(homes=pool([2000], [0])).reset(seed=10_030)


def test_the_robot_loader_flies_the_exported_brain_the_same(tmp_path):
    PPO = pytest.importorskip("stable_baselines3", reason="CI has no training library").PPO
    env = RealBodyEnv()
    model = PPO("MlpPolicy", env, seed=0, device="cpu")
    export_brain(model, tmp_path / "brain.json")
    brain = Brain(tmp_path / "brain.json")
    obs, _ = env.reset(seed=10_031)
    for _ in range(20):
        stacked = brain.observe(newest(obs))
        assert np.allclose(stacked, obs)
        move = brain.pick(stacked)
        assert move == int(model.predict(obs, deterministic=True)[0])
        obs, *_ = env.step(move)


def test_people_in_the_house_are_boxes_her_sensors_and_body_meet():
    plain, crowded = pool([10_000], [10])[0], pool([10_000], [10], crowd=4)[0]
    assert len(crowded["people"]) == 4 and "people" not in plain
    assert crowded["boxes"] == plain["boxes"] + [p["rect"] for p in crowded["people"]]


def test_the_sim_stays_down_when_her_parts_weigh_more_than_her_lift(tmp_path):
    moved = []
    for grams in (8.2, 1000):
        env = RealBodyEnv(body_path=body_copy(tmp_path, part_battery_g=[grams, grams]))
        env.reset(seed=10_001)
        place(env, (2.0, 2.0))
        for _ in range(30):
            env.step(E.FORWARD)
        moved.append(bool(np.linalg.norm(env.pos - (2.0, 2.0)) > 0.01))
    assert moved == [True, False]
