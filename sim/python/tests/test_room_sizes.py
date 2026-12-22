import itertools
import json
import pathlib
import re

import numpy as np
import pytest
from gymnasium import spaces

import gate
from belfy_env import BlankRoomEnv, RADIUS, ROOM, _clear, _clear_many, free_grid, nest_reachable, path_distance_map
from lessons import LESSONS

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"
SEEDS = range(1000, 1100)
OLD_LESSONS = json.loads((pathlib.Path(__file__).parent / "old_lessons.json").read_text(encoding="utf-8"))


def rooms():
    out = []
    for seed in SEEDS:
        env = BlankRoomEnv(n_boxes=3, room_sizes=True, held_out=True)
        env.reset(seed=seed)
        out.append(env)
    return out


def test_rooms_vary_in_size_and_stay_between_3_and_6_by_3_and_5():
    envs = rooms()
    sizes = {tuple(e.room) for e in envs}
    assert len(sizes) >= 10, f"only {len(sizes)} different rooms in 100 resets"
    for w, h in sizes:
        assert 3.0 <= w <= 6.0 and 3.0 <= h <= 5.0, f"room {w} x {h} is out of range"
        assert abs(w / 0.05 - round(w / 0.05)) < 1e-9 and abs(h / 0.05 - round(h / 0.05)) < 1e-9, f"room {w} x {h} is off the 0.05 m grid"
    areas = [w * h for w, h in sizes]
    assert min(areas) <= 10.5 and max(areas) >= 26, f"areas only run {min(areas)} to {max(areas)}"


def test_every_mixed_room_holds_its_boxes_nest_and_belfy():
    for seed, env in zip(SEEDS, rooms()):
        w, h = env.room
        assert len(env.boxes) == max(1, round(3 * w * h / 16)), f"seed {seed}: {len(env.boxes)} boxes in {w} x {h}"
        assert (env.boxes[:, :2] >= 0).all() and (env.boxes[:, 2] <= w).all() and (env.boxes[:, 3] <= h).all(), f"seed {seed}: a box pokes out of the walls"
        for p in (env.pos, env.goal):
            assert 0.5 <= p[0] <= w - 0.5 and 0.5 <= p[1] <= h - 0.5, f"seed {seed}: {p} is not inside {w} x {h}"
        assert nest_reachable(env.pos, env.goal, env.boxes, room=(w, h)), f"seed {seed}: nest not reachable"


def test_bigger_rooms_get_more_boxes_than_smaller_ones():
    envs = sorted(rooms(), key=lambda e: e.room[0] * e.room[1])
    assert len(envs[-1].boxes) > len(envs[0].boxes)


def test_a_random_flight_in_any_room_never_leaves_the_walls_and_the_obs_stays_in_range():
    rng = np.random.default_rng(5)
    for seed in range(1000, 1030):
        env = BlankRoomEnv(n_boxes=3, room_sizes=True, held_out=True)
        obs, _ = env.reset(seed=seed)
        w, h = env.room
        for _ in range(300):
            assert obs.shape == (21,) and (obs >= -1).all() and (obs <= 1).all(), f"seed {seed}: obs out of range"
            obs, *_ = env.step(int(rng.integers(5)))
            assert RADIUS - 1e-9 <= env.pos[0] <= w - RADIUS + 1e-9 and RADIUS - 1e-9 <= env.pos[1] <= h - RADIUS + 1e-9, f"seed {seed}: left the {w} x {h} room at {env.pos}"


def test_the_path_map_covers_a_rectangular_room_and_matches_the_straight_line_without_boxes():
    goal = np.array([4.3, 2.2])
    d, rep = path_distance_map(goal, np.zeros((0, 4)), room=(6.0, 5.0))
    assert d.shape == (121, 101) and rep.shape == (121, 101, 2)
    straight = np.hypot(*(rep - goal).transpose(2, 0, 1))
    stand = free_grid(np.zeros((0, 4)), room=(6.0, 5.0))
    assert np.isfinite(d[stand]).all(), "every spot she can stand on has a walking distance"
    assert (d[stand] >= straight[stand] - 1e-9).all(), "a walk is never shorter than the straight line"
    assert (d[stand] <= 1.03 * straight[stand] + 0.01).all(), f"worst walk is {np.max(d[stand] / np.maximum(straight[stand], 1e-9))} times the straight line"


def test_the_fast_clear_agrees_with_the_full_clear_in_a_6_by_5_room():
    rng = np.random.default_rng(0)
    for seed in range(1000, 1005):
        env = BlankRoomEnv(n_boxes=3, room_sizes=True, held_out=True)
        env.reset(seed=seed)
        room = (6.0, 5.0)
        p = rng.uniform(0, 1, (100000, 2)) * room
        q = p + rng.normal(0, 0.15, p.shape)
        fast = _clear_many(p, q, env.boxes, np.ones(len(p), bool), room=room)
        assert np.array_equal(fast, _clear(p, q, env.boxes, room=room)), f"seed {seed}: segments disagree"


def test_the_first_three_lessons_play_out_as_before_with_the_old_endless_sight(monkeypatch):
    monkeypatch.setattr(BlankRoomEnv, "sight", np.inf)
    actions = np.random.default_rng(7).choice(5, 60, p=[0.05, 0.6, 0.1, 0.125, 0.125])
    runs = iter(OLD_LESSONS)
    for lesson in LESSONS[:3]:
        for seed in range(20):
            want = next(runs)
            env = BlankRoomEnv(n_boxes=lesson.n_boxes, **lesson.env_kwargs)
            obs, _ = env.reset(seed=seed)
            where = f"{lesson.name} seed {seed}"
            for got, key in ((env.boxes.ravel(), "boxes"), (env.pos, "pos"), (env.goal, "goal"), (env.heading, "heading")):
                assert np.allclose(got, want[key], rtol=0, atol=1e-9), f"{where}: {key} changed"
            obs_sum, reward_sum, ended = float(obs.sum()), 0.0, 60
            for n, a in enumerate(actions, 1):
                obs, reward, terminated, truncated, _ = env.step(int(a))
                obs_sum += float(obs.sum())
                reward_sum += reward
                if terminated or truncated:
                    ended = n
                    break
            assert ended == want["ended"], f"{where}: ended at step {ended}, not {want['ended']}"
            assert np.isclose(obs_sum, want["obs_sum"], rtol=0, atol=1e-6), f"{where}: what she senses changed"
            assert np.isclose(reward_sum, want["reward_sum"], rtol=0, atol=1e-6), f"{where}: rewards changed"


def test_every_lesson_uses_the_real_robot_senses_and_only_find_bed_and_dodge_boxes_have_passed():
    assert [(l.name, l.env_kwargs.get("senses"), l.passed) for l in LESSONS] == [(l.name, "v2", l.name in ("find_bed", "dodge_boxes")) for l in LESSONS]


def test_lesson_four_is_many_rooms_with_the_same_gate_as_gentle_flying():
    flying, many = LESSONS[2], LESSONS[3]
    assert many.name == "many_rooms" and not many.passed and many.n_boxes == 3
    assert (many.min_success, many.max_hits, many.max_steps, many.stack, many.ent_coef, many.train_steps) == (98.0, 0.20, 120.0, 4, 0.01, 6_000_000)
    assert many.env_kwargs == {**flying.env_kwargs, "room_sizes": True}


def test_the_exam_for_many_rooms_uses_mixed_room_sizes():
    made = []

    class Spy(BlankRoomEnv):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)

    class Idle:
        observation_space = spaces.Box(-1.0, 1.0, shape=(84,), dtype=np.float32)

        def predict(self, obs, deterministic=True):
            return 0, None

    old = gate.BlankRoomEnv
    gate.BlankRoomEnv = Spy
    try:
        gate.exam(Idle(), LESSONS[3], rooms=3)
    finally:
        gate.BlankRoomEnv = old
    assert made[0].room_sizes, "the exam must grade many_rooms on mixed rooms"


def test_godot_gets_the_room_as_a_size_and_has_a_rooms_fixture():
    obs = (GODOT / "belfy_obs.gd").read_text(encoding="utf-8")
    assert re.search(r"static func compute\([^)]*room: Vector2", obs), "BelfyObs.compute must take the room as a Vector2"
    data = json.loads((GODOT / "fixtures" / "obs_cases.json").read_text(encoding="utf-8"))
    sizes = [r["size"] for r in data["rooms"]]
    assert any(w <= 3.5 and h <= 3.5 for w, h in sizes) and any(w >= 5.5 and h >= 4.5 for w, h in sizes), f"need a small and a big room, got {sizes}"
    for r in data["rooms"]:
        env = BlankRoomEnv(n_boxes=3, room_sizes=True, held_out=True)
        env.reset(seed=r["seed"])
        assert list(env.room) == r["size"] and np.allclose(env.boxes, r["layout"], atol=1e-6) and np.allclose(env.goal, r["nest"], atol=1e-6)
        assert r["cases"] and all(len(c["obs"]) == 21 for c in r["cases"])


def test_godot_main_has_a_room_depth_slider_and_a_room_arg():
    main = (GODOT / "main.gd").read_text(encoding="utf-8")
    m = re.search(r"^@export_range\([^)]*\) var room_depth := ([0-9.]+)", main, re.M)
    assert m and float(m.group(1)) == ROOM, "main.gd needs room_depth starting at the Python room size"
    assert "--room=" in main, "main.gd should read --room=WxH for demos"


@pytest.mark.usefixtures("old_body")
@pytest.mark.parametrize("pos, goal, box", [
    ([5.0, 2.4], [5.8, 2.4], [5.3, 1.2, 5.5, 3.6]),
    ([2.4, 4.4], [2.4, 3.2], [1.2, 3.6, 3.6, 3.9]),
])
def test_the_walk_reward_knows_the_whole_room_past_4_m(pos, goal, box):
    env = BlankRoomEnv(n_boxes=3, path_progress=True, room_sizes=True, held_out=True)
    env.reset(seed=1017)
    w, h = env.room
    assert env._dmap[0].shape == (round(w / 0.05) + 1, round(h / 0.05) + 1), "the path map must cover the whole room"
    env.pos, env.goal, env.boxes = np.array(pos), np.array(goal), np.array([box])
    env._dmap = path_distance_map(env.goal, env.boxes, env.room)
    straight = np.linalg.norm(env.goal - env.pos)
    at_her_cell = env._dmap[0][round(pos[0] / 0.05), round(pos[1] / 0.05)]
    walk = env._goal_distance()
    assert walk > straight + 0.5, f"the box is in the way, but the walk {walk:.2f} m is close to the straight line {straight:.2f} m"
    assert abs(walk - at_her_cell) < 0.1, f"the walk {walk:.2f} m should match the map at her spot {at_her_cell:.2f} m"


def test_find_bed_trains_long_enough_for_the_slow_body():
    assert LESSONS[0].train_steps == 1_000_000, "a validation pilot passed every check from 700k to 1.2M steps; 300k failed the exam"


def test_gentle_flying_keeps_training_the_dodge_boxes_brain():
    """gentle_flying warm starts from dodge_boxes, so the two must share the env the loaded brain fits."""
    dodge, flying = LESSONS[1], LESSONS[2]
    assert flying.start_from == "dodge_boxes", "gentle_flying should keep training the dodge_boxes brain"
    assert (dodge.n_boxes, dodge.env_kwargs, dodge.stack) == (flying.n_boxes, flying.env_kwargs, flying.stack), "the loaded brain only fits the same env"
    assert dodge.train_steps == 6_000_000, "dodge_boxes keeps its 6M recipe"
    assert (dodge.min_success, dodge.max_hits, dodge.max_steps) == (90.0, 1.0, 100.0), "the dodge_boxes bars stay the same"


def test_no_two_lessons_train_the_same_way():
    """Two lessons with one recipe build the same brain from the same seed, so only the exam bar would differ."""
    def recipe(lesson):
        return (lesson.n_boxes, lesson.env_kwargs, lesson.stack, lesson.ent_coef, lesson.train_steps, lesson.start_from)

    for a, b in itertools.combinations(LESSONS, 2):
        assert recipe(a) != recipe(b), f"{a.name} and {b.name} train exactly the same way, so the same seed makes the same brain and the later exam only moves the bar: give the later lesson start_from={a.name} to keep training the earlier brain, or change what it practices"
