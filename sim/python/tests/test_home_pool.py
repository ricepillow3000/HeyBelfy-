import numpy as np
import pytest

import belfy_env
import homes
from belfy_env import APART, RADIUS, BlankRoomEnv


def layouts():
    return [
        {"seed": 1, "size": [4.0, 4.0], "boxes": [[1.5, 1.5, 2.3, 2.3]], "nest": [0.6, 0.6]},
        {"seed": 2, "size": [5.0, 4.5], "boxes": [[2.0, 0.5, 2.6, 2.5], [3.2, 2.8, 4.0, 3.6]], "nest": [4.4, 0.7]},
        {"seed": 3, "size": [3.5, 3.5], "boxes": [[1.2, 1.0, 1.9, 2.0]], "nest": [0.6, 2.9]},
    ]


def count_builds(monkeypatch):
    builds = []
    real = belfy_env.path_distance_map
    monkeypatch.setattr(belfy_env, "path_distance_map", lambda *a: builds.append(1) or real(*a))
    return builds


def test_a_saved_map_gives_the_same_rewards_as_a_fresh_one():
    for layout in layouts():
        pooled = BlankRoomEnv(homes=[layout], path_progress=True, zone_k=0.5)
        fresh = BlankRoomEnv(homes=[], path_progress=True, zone_k=0.5)
        rng = np.random.default_rng(layout["seed"])
        for seed in (10, 11, 12):
            fresh.homes = [{k: v for k, v in layout.items() if k != "map"}]
            a, b = pooled.reset(seed=seed)[0], fresh.reset(seed=seed)[0]
            assert np.array_equal(a, b)
            for _ in range(250):
                action = int(rng.integers(5))
                x, y = pooled.step(action), fresh.step(action)
                assert np.array_equal(x[0], y[0])
                assert x[1] == y[1]
                if x[2] or x[3]:
                    break


def test_each_home_builds_its_map_once(monkeypatch):
    builds = count_builds(monkeypatch)
    pool = layouts()
    env = BlankRoomEnv(homes=pool, path_progress=True)
    for seed in range(50):
        env.reset(seed=seed)
    assert len(builds) == 3


def test_the_map_is_built_even_when_the_reward_does_not_use_it(monkeypatch):
    builds = count_builds(monkeypatch)
    BlankRoomEnv(homes=layouts()[:1]).reset(seed=0)
    assert len(builds) == 1


def test_she_starts_far_by_foot_and_clear_of_everything():
    for layout in layouts():
        env = BlankRoomEnv(homes=[layout])
        starts = set()
        for seed in range(200):
            env.reset(seed=seed)
            d, rep = env._dmap
            (i, j), = np.argwhere((rep == env.pos).all(-1))
            assert d[i, j] >= APART
            assert np.isfinite(d[i, j])
            assert (env.pos >= RADIUS).all() and (env.pos <= env.room - RADIUS).all()
            assert all(env._gap(box, env.pos) >= RADIUS - belfy_env.TOUCH for box in env.boxes)
            assert np.array_equal(env.room, layout["size"])
            assert np.array_equal(env.goal, layout["nest"])
            starts.add(env.pos.tobytes())
        assert len(starts) > 50


def test_a_pool_never_holds_an_exam_or_validation_room():
    for seed in (1005, 2010):
        held = {**layouts()[0], "seed": seed}
        env = BlankRoomEnv(homes=layouts())
        env.homes = [held]
        with pytest.raises(ValueError, match="held out room"):
            env.reset(seed=0)
        BlankRoomEnv(homes=[held], held_out=True).reset(seed=0)


def test_a_home_with_no_far_spot_is_refused_before_anything_changes():
    base = layouts()[0]
    for bad in ({**base, "size": [1.2, 1.2], "boxes": [], "nest": [0.6, 0.6]}, {**base, "nest": [1.9, 1.9]}):
        env = BlankRoomEnv(homes=[bad])
        with pytest.raises(ValueError, match="no spot"):
            env.reset(seed=0)
        assert np.array_equal(env.room, [belfy_env.ROOM, belfy_env.ROOM])
        assert len(env.boxes) == 0


def test_training_envs_share_one_pool(monkeypatch):
    builds = count_builds(monkeypatch)
    make_vec_env = pytest.importorskip("stable_baselines3.common.env_util", reason="CI has no training library").make_vec_env
    pool = layouts()
    vec = make_vec_env(BlankRoomEnv, n_envs=2, seed=0, env_kwargs={"homes": pool, "path_progress": True})
    vec.reset()
    for _ in range(300):
        vec.step([1, 2])
    assert len(builds) == sum("map" in layout for layout in pool) <= 3


def test_thin_walls_and_corner_fills_work_like_boxes():
    nest = np.array([0.7, 2.25])
    layout = {"seed": 4, "size": [5.0, 4.5], "nest": nest, "boxes": [
        [2.45, 0.0, 2.55, 1.8], [2.45, 2.7, 2.55, 4.5], [3.5, 3.0, 5.0, 4.5]]}
    env = BlankRoomEnv(homes=[layout], path_progress=True)
    far_side = around = 0
    for seed in range(300):
        env.reset(seed=seed)
        assert all(env._gap(box, env.pos) >= RADIUS - belfy_env.TOUCH for box in env.boxes)
        if env.pos[0] > 2.55:
            far_side += 1
            walk = layout["map"][0][tuple(np.argwhere((layout["map"][1] == env.pos).all(-1))[0])]
            via_door = np.hypot(*(np.array([2.5, 2.25]) - nest)) + np.hypot(*(env.pos - [2.5, 2.25]))
            assert walk <= via_door + 0.1
            if not belfy_env._clear(nest, env.pos, env.boxes, env.room):
                around += 1
                assert walk > np.linalg.norm(env.pos - nest)
    assert far_side > 20 and around > 5


def layout_of(seed, level):
    home = homes.make_home(seed, level)
    return {"seed": seed, "size": home["size"], "boxes": homes.boxes(home).tolist(), "nest": home["nest"]}


def test_a_training_seed_with_an_exam_home_is_refused():
    for level in range(homes.LEVELS + 1):
        twin = layout_of(homes.EXAM[3], level)
        twin["seed"] = homes.FIRST_TRAIN_SEED
        with pytest.raises(ValueError, match="twin"):
            BlankRoomEnv(homes=[twin]).reset(seed=0)
        BlankRoomEnv(homes=[twin], held_out=True).reset(seed=0)


def test_training_seeds_that_look_like_an_exam_room_at_level_0_are_refused():
    for seed in (10059, 10072, 10638, 10682, 10912):
        twin = layout_of(seed, 0)
        with pytest.raises(ValueError, match="twin"):
            BlankRoomEnv(homes=[twin]).reset(seed=0)


def test_an_ordinary_training_home_gets_in():
    for level in (0, 3, homes.LEVELS):
        BlankRoomEnv(homes=[layout_of(homes.FIRST_TRAIN_SEED + 1, level)]).reset(seed=0)


def test_a_training_seed_with_a_validation_home_is_refused():
    for level in range(homes.LEVELS + 1):
        twin = layout_of(belfy_env.VALIDATION_SEEDS.start + 3, level)
        twin["seed"] = homes.FIRST_TRAIN_SEED
        with pytest.raises(ValueError, match="twin of a validation home"):
            BlankRoomEnv(homes=[twin]).reset(seed=0)
        BlankRoomEnv(homes=[twin], held_out=True).reset(seed=0)
