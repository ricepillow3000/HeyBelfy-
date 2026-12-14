import json
from dataclasses import replace

import numpy as np
import pytest

import gate
import lessons
from belfy_env import (
    EXAM_SEEDS,
    GOAL_RADIUS,
    VALIDATION_SEEDS,
    BlankRoomEnv,
    path_distance_map,
)
from lessons import LESSONS
from tests.test_gate import EASY, Idle, Steer, models_in_a_temp_folder

pytestmark = pytest.mark.usefixtures(models_in_a_temp_folder.__name__)


def stub_home(seed, level):
    return {"seed": seed, "level": level, "size": [4.0, 4.0], "boxes": [], "nest": [3.0, 2.0]}


@pytest.fixture
def seen_homes(monkeypatch):
    seen = []
    monkeypatch.setattr(gate, "home", lambda seed, level: seen.append((seed, level)) or stub_home(seed, level))
    return seen


PREV, CUR = replace(EASY, name="prev"), replace(EASY, name="cur", start_from="prev", home_level=1)


def home_lesson(level=1, **kw):
    return replace(EASY, name="homey", home_level=level, **kw)


def test_the_five_bedroom_lessons_follow_many_rooms_with_its_gate():
    names = [l.name for l in LESSONS]
    assert names[3:] == ["many_rooms"] + [f"bedroom_{i}" for i in range(1, 6)]
    many = LESSONS[3]
    for i, lesson in enumerate(LESSONS[4:], 1):
        assert lesson.home_level == i and lesson.n_boxes == 0 and not lesson.passed
        assert (lesson.min_success, lesson.max_hits, lesson.max_steps) == (many.min_success, many.max_hits, many.max_steps)
        assert (lesson.stack, lesson.ent_coef, lesson.train_steps) == (many.stack, many.ent_coef, many.train_steps)
        assert lesson.env_kwargs == {k: v for k, v in many.env_kwargs.items() if k != "room_sizes"}
        assert lesson.start_from == LESSONS[3 + i - 1].name
    assert [l.home_level for l in LESSONS[:4]] == [0, 0, 0, 0]


def test_the_pool_is_all_training_homes_with_about_a_fifth_from_earlier_levels(monkeypatch):
    monkeypatch.setattr(lessons, "home", stub_home)
    pool = lessons.pool(3, seed=0)
    assert len(pool) == 1000
    assert all(h["seed"] >= 10_000 for h in pool)
    earlier = [h["level"] for h in pool if h["level"] != 3]
    assert 150 <= len(earlier) <= 250 and set(earlier) == {0, 1, 2}
    assert [h["seed"] for h in pool] == [h["seed"] for h in lessons.pool(3, seed=0)]
    assert [h["seed"] for h in pool] != [h["seed"] for h in lessons.pool(3, seed=1)]


def test_a_home_carries_the_boxes_the_env_reads():
    h = lessons.home(10_001, 2)
    assert {"seed", "size", "nest", "boxes"} <= set(h) and np.asarray(h["boxes"]).shape[1] == 4
    BlankRoomEnv(homes=[h], senses="v2").reset(seed=0)


def test_train_builds_one_pool_and_gives_it_to_the_vec_env(monkeypatch):
    train = pytest.importorskip("train", reason="CI has no training library")
    calls, made = [], []
    monkeypatch.setattr(train, "pool", lambda level, seed: calls.append((level, seed)) or [stub_home(10_000, level)])

    class Stop(Exception):
        pass

    def fake_vec_env(env_class, n_envs, seed, env_kwargs):
        made.append((n_envs, env_kwargs))
        raise Stop

    monkeypatch.setattr(train, "make_vec_env", fake_vec_env)
    with pytest.raises(Stop):
        train.train(LESSONS[5], seed=2, steps=1)
    assert calls == [(2, 2)]
    n_envs, kwargs = made[0]
    assert n_envs == 8 and kwargs["homes"] == [stub_home(10_000, 2)] and kwargs["n_boxes"] == 0
    with pytest.raises(Stop):
        train.train(LESSONS[3], seed=2, steps=1)
    assert "homes" not in made[1][1] and len(calls) == 1


def test_all_eight_training_envs_share_the_one_pool_list():
    make_vec_env = pytest.importorskip("stable_baselines3.common.env_util", reason="CI has no training library").make_vec_env
    pool = [stub_home(10_000, 1)]
    vec = make_vec_env(BlankRoomEnv, n_envs=8, seed=0, env_kwargs={"homes": pool})
    assert all(e.unwrapped.homes is pool for e in vec.envs)


def test_a_home_exam_plays_homes_1000_to_1099_in_order_and_never_a_pool_seed(monkeypatch, seen_homes):
    trip = (False, 0, 10, np.zeros((1, 2)), np.zeros(2), np.zeros((0, 4)))
    played = []
    monkeypatch.setattr(gate, "run_episode", lambda env, pick, seed, stack=1: played.append((seed, [h["seed"] for h in env.homes], env.held_out)) or trip)
    gate.exam(Idle(), home_lesson(level=3))
    assert [s for s, _, _ in played] == list(EXAM_SEEDS)
    assert [h for _, h, _ in played] == [[s] for s in EXAM_SEEDS]
    assert all(held for _, _, held in played)
    assert seen_homes == [(s, 3) for s in EXAM_SEEDS]
    assert not {s for s, _ in seen_homes} & {h["seed"] for h in lessons.pool(3, seed=0, size=5)}


def test_a_real_home_exam_runs_on_real_homes():
    result = gate.exam(Idle(), home_lesson(level=2), rooms=2)
    assert result.success == 0.0 and result.steps > 0


def test_a_plain_lessons_exam_gives_the_same_numbers_as_before():
    result = gate.exam(Steer(), EASY, rooms=5)
    assert (result.success, result.hits, result.steps, result.passed) == (100.0, 0.0, 58.0, True)
    idle = gate.exam(Idle(), EASY, rooms=3)
    assert (idle.success, idle.hits, idle.steps) == (0.0, 0.0, 667.0)


def test_spl_is_zero_when_she_never_lands():
    assert gate.exam(Idle(), EASY, rooms=3).spl == 0.0


def test_spl_is_about_one_for_a_straight_pilot_on_an_empty_home(seen_homes):
    result = gate.exam(Steer(), home_lesson(), rooms=20)
    assert result.success == 100.0
    assert 0.6 < result.spl <= 1.0


def test_spl_is_never_above_one_and_never_judges(seen_homes):
    lesson = home_lesson(min_success=0.0, max_hits=9.0, max_steps=9999.0)
    steer = gate.exam(Steer(), lesson, rooms=5)
    assert 0.0 < steer.spl <= 1.0
    idle = gate.exam(Idle(), lesson, rooms=2)
    assert idle.passed and idle.spl == 0.0


def start_trip(env, far=100.0):
    start = env.pos.copy()
    return (True, 0, 1, np.array([start, start + [far, 0.0]]), env.goal.copy(), env.boxes.copy())


def test_shortest_is_the_map_value_at_her_exact_start_less_the_nest_ring():
    lesson = home_lesson(level=5)
    detours = 0
    for seed in range(10_000, 10_012):
        env = BlankRoomEnv(homes=[lessons.home(seed, 5)], held_out=True)
        env.reset(seed=seed)
        d, rep = env._dmap
        here = d[(rep == env.pos).all(-1)].min()
        shortest = gate.trip_spl(env, start_trip(env), lesson) * 100.0
        assert shortest == pytest.approx(max(here - GOAL_RADIUS, 0.0), abs=1e-9)
        detours += here - np.linalg.norm(env.goal - env.pos) > 0.3
    assert detours >= 1


def test_a_start_shared_by_two_map_cells_still_scores_on_the_nearest_of_them():
    env = BlankRoomEnv(homes=[lessons.home(10000, 1)], held_out=True)
    env.reset(seed=10016)
    d, rep = env._dmap
    here = (rep == env.pos).all(-1)
    assert here.sum() >= 2
    shortest = gate.trip_spl(env, start_trip(env), home_lesson()) * 100.0
    assert shortest == pytest.approx(max(d[here].min() - GOAL_RADIUS, 0.0), abs=1e-9)


def test_a_detour_scores_under_one_and_a_straight_walk_does_not_beat_one(seen_homes):
    env = BlankRoomEnv(homes=[stub_home(1000, 1)], held_out=True)
    env.reset(seed=1000)
    d, rep = env._dmap
    best = d[(rep == env.pos).all(-1)].min() - GOAL_RADIUS
    side = np.array([0.0, 0.2])
    walk = np.array([env.pos, (env.pos + env.goal) / 2 + side, env.goal])
    walked = float(np.hypot(*np.diff(walk, axis=0).T).sum())
    assert walked > best
    trip = (True, 0, 1, walk, env.goal.copy(), env.boxes.copy())
    assert gate.trip_spl(env, trip, home_lesson()) == pytest.approx(best / walked)
    assert gate.trip_spl(env, (True, 0, 1, walk[[0, 2]], env.goal.copy(), env.boxes.copy()), home_lesson()) <= 1.0
    assert gate.trip_spl(env, (False, 0, 1, walk, env.goal.copy(), env.boxes.copy()), home_lesson()) == 0.0


def test_a_plain_lessons_shortest_is_the_nearest_cell_plus_the_gap_to_it():
    env = BlankRoomEnv(n_boxes=3, held_out=True)
    env.reset(seed=1000)
    trip = start_trip(env)
    d, rep = path_distance_map(trip[4], trip[5], env.room)
    near = np.hypot(*(rep - env.pos).transpose(2, 0, 1))
    near[~np.isfinite(d)] = np.inf
    i, j = np.unravel_index(near.argmin(), near.shape)
    want = max(d[i, j] + near[i, j] - GOAL_RADIUS, 0.0)
    assert gate.trip_spl(env, trip, EASY) * 100.0 == pytest.approx(want, abs=1e-9)


def test_a_plain_lessons_exam_means_are_the_old_ones_to_the_last_digit():
    lesson = replace(EASY, n_boxes=3, min_success=0.0, max_hits=9.0, max_steps=9999.0, env_kwargs={"room_sizes": True, "path_progress": True})
    result = gate.exam(Steer(), lesson, rooms=25)
    assert result.steps == 67.08968944147394


def test_the_exam_divides_steps_by_the_rooms_size(monkeypatch):
    monkeypatch.setattr(gate, "home", lambda seed, level: {**stub_home(seed, level), "size": [6.0, 5.0]})
    result = gate.exam(Idle(), home_lesson(max_steps=9999.0), rooms=2)
    assert result.steps == pytest.approx(667, rel=0.01)


@pytest.fixture
def precheck_world(tmp_path, monkeypatch, seen_homes):
    models = tmp_path / "models"
    models.mkdir()
    for seed in range(3):
        (models / f"prev_seed{seed}.zip").write_text("x")
    monkeypatch.setattr(gate, "MODELS", models)
    monkeypatch.setattr(gate, "LESSONS", [PREV, CUR])
    monkeypatch.setattr(gate, "load_model", lambda path: Steer())
    return seen_homes


def test_the_precheck_plays_only_validation_homes_and_never_touches_the_exam_log(precheck_world, capsys):
    assert gate.main(["cur", "--precheck", "--seeds", "0", "1", "2"]) == 0
    out = capsys.readouterr().out
    assert out.strip().splitlines()[-1] == "GO"
    seeds = {s for s, _ in precheck_world}
    assert seeds == set(range(VALIDATION_SEEDS.start, VALIDATION_SEEDS.start + 100)) and seeds <= set(VALIDATION_SEEDS)
    assert not (gate.RUNS / "exams.jsonl").exists()
    assert "spl" in out and "landed" in out


def test_the_precheck_loads_each_seeds_start_brain(precheck_world, monkeypatch):
    loaded = []
    monkeypatch.setattr(gate, "load_model", lambda path: loaded.append(path.name) or Steer())
    gate.main(["cur", "--precheck", "--seeds", "2", "0"])
    assert loaded == ["prev_seed2.zip", "prev_seed0.zip"]


def test_the_precheck_says_split_when_a_brain_lands_under_90(precheck_world, monkeypatch, capsys):
    monkeypatch.setattr(gate, "load_model", lambda path: Idle())
    assert gate.main(["cur", "--precheck", "--seeds", "0", "1"]) == 1
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("SPLIT: ") and "landed" in last and "seed 0" in last


def test_the_precheck_says_split_when_the_steps_hit_the_trip_cap(precheck_world, monkeypatch, capsys):
    monkeypatch.setattr(gate, "LESSONS", [PREV, replace(CUR, max_steps=50.0)])
    assert gate.main(["cur", "--precheck", "--seeds", "0"]) == 1
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("SPLIT: ") and "steps" in last and "cap" in last


def test_the_precheck_is_refused_for_a_lesson_with_no_start_brain(precheck_world):
    with pytest.raises(SystemExit, match="start_from"):
        gate.main(["prev", "--precheck"])


def test_the_exam_log_line_has_the_spl(monkeypatch):
    monkeypatch.setattr(gate, "LESSONS", [EASY])
    monkeypatch.setattr(gate, "train_model", lambda lesson, seed, steps: Steer())
    gate.main(["easy", "--seeds", "0", "--no-tb"])
    lines = [l for l in map(json.loads, (gate.RUNS / "exams.jsonl").read_text().splitlines()) if "started" not in l]
    assert 0.0 < lines[0]["spl"] <= 1.0


def stub_exam(success, steps):
    return lambda model, lesson, rooms=100, senses=None, first=None: gate.Result(success, 0.0, steps, 1.0, True, "")


@pytest.mark.parametrize("success,steps,verdict", [(89.9, 50.0, "SPLIT"), (90.0, 50.0, "GO"), (100.0, 200.0, "SPLIT"), (100.0, 199.9, "GO")])
def test_the_precheck_edges_are_exact(precheck_world, monkeypatch, capsys, success, steps, verdict):
    monkeypatch.setattr(gate, "exam", stub_exam(success, steps))
    gate.main(["cur", "--precheck", "--seeds", "0"])
    assert capsys.readouterr().out.strip().splitlines()[-1].split(":")[0] == verdict


def test_the_precheck_names_a_missing_start_brain(precheck_world):
    (gate.MODELS / "prev_seed1.zip").unlink()
    with pytest.raises(SystemExit, match="prev_seed1.zip"):
        gate.main(["cur", "--precheck", "--seeds", "0", "1"])
