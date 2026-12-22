import dataclasses
import pathlib
import re
import subprocess
import sys
import types

import export
import numpy as np
import pytest
from check_brain import (
    STRICT,
    ZIG,
    averaged,
    build,
    check,
    collect,
    dequantized,
    fly,
    flying,
    run,
    stage,
)
from gate import judge

CHIP = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def brain(tmp_path_factory):
    pytest.importorskip("stable_baselines3", reason="CI has no training library")
    pytest.importorskip("ziglang", reason="the C compiler: python -m pip install ziglang==0.17.1")
    from lessons import Lesson
    from train import train
    lesson = Lesson("chip", n_boxes=3, train_steps=1, min_success=0, max_hits=9, max_steps=999, stack=4, env_kwargs={"senses": "v2"})
    model = train(lesson, seed=0, steps=2048, verbose=0, log_dir=tmp_path_factory.mktemp("log"))
    looks = collect(model, lesson)
    return export.layers(model), looks, model.predict(looks, deterministic=True)[0], model, lesson


@pytest.fixture(scope="module")
def built(brain, tmp_path_factory):
    layers, looks, *_ = brain
    folder = tmp_path_factory.mktemp("built")
    return run(build(layers, folder, "brain_float.wasm"), looks, folder), run(build(layers, folder, "brain_int8.wasm", "-DBELFY_INT8"), looks, folder)


def test_an_arduino_sketch_in_cpp_can_call_the_c_brain(brain, tmp_path):
    stage(brain[0], tmp_path)
    (tmp_path / "sketch.cpp").write_text('#include "belfy_brain.h"\nint main() { float obs[BELFY_INPUTS] = {0}, s[BELFY_MOVES]; return belfy_pick(obs, s) < 0; }\n', encoding="utf-8")
    subprocess.run([*ZIG, "cc", *STRICT, "-std=c99", "-c", str(tmp_path / "belfy_brain.c"), "-o", str(tmp_path / "brain.o")], check=True)
    linked = subprocess.run([*ZIG, "c++", *STRICT, str(tmp_path / "sketch.cpp"), str(tmp_path / "brain.o"), "-o", str(tmp_path / "sketch.wasm")], capture_output=True, text=True)
    assert linked.returncode == 0, linked.stderr


def test_a_missing_brain_gets_a_plain_message(tmp_path):
    done = subprocess.run([sys.executable, str(CHIP / "export.py"), str(tmp_path / "nope.zip"), str(tmp_path / "out.h")], capture_output=True, text=True)
    assert done.returncode == 1 and f"no brain at {tmp_path / 'nope.zip'}" in done.stderr and "Traceback" not in done.stderr
    assert not (tmp_path / "out.h").exists()


def test_the_brain_is_the_real_v2_shape(brain):
    layers, looks, *_ = brain
    assert looks.shape == (2000, 124)
    assert [w.shape for w, _, _ in layers] == [(64, 124), (64, 64), (5, 64)]


def test_the_float_c_brain_picks_what_sb3_picks_every_time(brain, built):
    layers, looks, wanted, *_ = brain
    moves, scores = built[0]
    assert moves.tolist() == wanted.tolist()
    assert np.abs(scores - export.scores(layers, looks)).max() < 1e-5
    print(f"\nfloat, 2,048-step test brain: {(moves == wanted).sum()}/{len(wanted)} same moves as SB3, worst score gap {np.abs(scores - export.scores(layers, looks)).max():.2e}")


def test_the_int8_c_brain_runs_the_int8_math_and_says_how_close_it_is(brain, built):
    layers, looks, wanted, *_ = brain
    for w, _, _ in layers:
        q, s = export.quantize(w)
        assert s.shape == (len(w), 1) and ((np.abs(q).max(axis=1) == 127) | ~w.any(axis=1)).all()
        assert (np.abs(q * s - w) <= s / 2 * (1 + 1e-6)).all()
    moves, scores = built[1]
    int8_layers = [(q * s, b, t) for (w, b, t) in layers for q, s in [export.quantize(w)]]
    assert np.abs(scores - export.scores(int8_layers, looks)).max() < 1e-4
    best = np.sort(export.scores(layers, looks), axis=1)
    print(f"\nint8, 2,048-step test brain: {(moves == wanted).sum()}/{len(wanted)} same moves as SB3, "
          f"worst score gap {np.abs(scores - export.scores(layers, looks)).max():.6f}, "
          f"smallest float gap between the top two moves {(best[:, -1] - best[:, -2]).min():.6f}")


def test_the_check_passes_a_good_build_and_names_the_rule_a_broken_one_fails(brain, tmp_path):
    _, _, _, model, lesson = brain
    (tmp_path / "good").mkdir()
    (tmp_path / "bad").mkdir()
    assert check(model, lesson, tmp_path / "good")[1] == []
    failures = check(model, lesson, tmp_path / "bad", "-Dtanhf=sinf")[1]
    assert all(any(rule in f for f in failures) for rule in ("float moves", "float scores", "int8 scores", "int8 moves"))


def test_a_trip_that_ends_at_once_starts_the_next_look_with_a_fresh_zero_stack(brain):
    looks = brain[1]
    assert not looks[(2011 - 2000) * 10:(2011 - 2000) * 10 + 10, :93].any()


def test_the_looks_are_stacked_the_way_training_stacks_them(brain):
    from belfy_env import BlankRoomEnv
    from stable_baselines3.common.vec_env import DummyVecEnv, VecFrameStack
    _, looks, _, model, _ = brain
    venv = VecFrameStack(DummyVecEnv([lambda: BlankRoomEnv(n_boxes=3, senses="v2", held_out=True)]), n_stack=4)
    trained = []
    for seed in range(2000, 2010):
        venv.seed(seed)
        look = venv.reset()
        for _ in range(10):
            trained.append(look[0])
            look, *_ = venv.step(model.predict(look, deterministic=True)[0])
    assert np.array_equal(looks[:100], np.array(trained))


def test_one_neuron_with_huge_weights_does_not_squash_the_others_in_int8(tmp_path):
    pytest.importorskip("ziglang", reason="the C compiler: python -m pip install ziglang==0.17.1")
    rng = np.random.default_rng(0)
    w1, w2 = rng.normal(0, 0.5, (16, 8)), rng.normal(0, 0.5, (5, 16))
    w2[0] *= 50
    layers = [(w1.astype(np.float32), rng.normal(0, 0.2, 16).astype(np.float32), True), (w2.astype(np.float32), np.array([-300, 0, 0, 0, 0], dtype=np.float32), False)]
    looks = rng.normal(0, 1, (2000, 8)).astype(np.float32)
    wanted = export.scores(layers, looks).argmax(axis=1)
    one_scale = [(np.round(w / (np.abs(w).max() / 127)) * (np.abs(w).max() / 127), b, t) for w, b, t in layers]
    assert (export.scores(one_scale, looks).argmax(axis=1) == wanted).sum() < 0.99 * len(looks)
    assert export.footprint(layers)["int8"][0] == 16 * 8 + 5 * 16 + 4 * 21 + 4 * 21 + 4 * 3
    moves, scores = run(build(layers, tmp_path, "tiny_int8.wasm", "-DBELFY_INT8"), looks, tmp_path)
    int8_layers = [(q * s, b, t) for (w, b, t) in layers for q, s in [export.quantize(w)]]
    assert np.abs(scores - export.scores(int8_layers, looks)).max() < 1e-4
    assert (moves == wanted).sum() >= 0.99 * len(looks), f"{(moves == wanted).sum()}/{len(looks)} int8 moves match float"


def test_a_row_of_zeros_gets_scale_one():
    assert export.quantize(np.zeros((2, 3), np.float32))[1].tolist() == [[1.0], [1.0]]


@pytest.fixture(scope="module")
def flown(brain):
    model, lesson = brain[3:]
    bars, trips, fly_for_real = types.SimpleNamespace(**dataclasses.asdict(lesson)), [], fly

    def fly_and_keep(pick, lesson):
        trips.append(fly_for_real(pick, lesson))
        if len(trips) == 1:
            bars.min_success, bars.max_hits, bars.max_steps = averaged(trips[0])
        return trips[-1]

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("belfy_env.MAX_STEPS", 100)
        patch.setattr("check_brain.fly", fly_and_keep)
        patch.setattr("check_brain.dequantized", lambda layers: dequantized(layers, bits=2))
        return bars, trips, *flying(model, bars)


def test_flying_visits_the_200_validation_rooms_and_averages_the_way_the_gate_does(monkeypatch):
    from belfy_env import VALIDATION_SEEDS, room_scale
    from lessons import LESSONS
    seen, rooms = [], []

    def fake_episode(env, pick, seed, stack):
        env.reset(seed=seed)
        seen.append(seed)
        rooms.append(env.room)
        return seed < 2007, 0, 50, None

    monkeypatch.setattr("gate.run_episode", fake_episode)
    success, hits, steps = averaged(fly(None, LESSONS[3]))
    assert seen == list(VALIDATION_SEEDS)
    assert len({tuple(room) for room in rooms}) > 1
    assert (success, hits) == (100 * np.mean([seed < 2007 for seed in VALIDATION_SEEDS]), 0)
    assert steps == np.mean([50 / room_scale(room) for room in rooms])


def test_a_brain_squeezed_to_2_bits_fails_the_bars_its_float_self_sets(brain, flown):
    layers = brain[0]
    bars, (float_trips, squeezed_trips, *_), *_ = flown
    assert judge(bars, *averaged(float_trips)) == ""
    squeezed = dequantized(layers, bits=2)
    assert all(len(np.unique(row)) <= 3 for w, _, _ in squeezed for row in w)
    assert judge(bars, *averaged(squeezed_trips)) != ""


def test_the_flying_lines_judge_the_int8_brain_against_the_bars(flown):
    _, (float_trips, *_), report, failures = flown
    assert report[0] == "flying float: success {:.1f}%, hits {:.3f}, steps {:.1f}".format(*averaged(float_trips))
    assert report[1].startswith("flying int8:  success ")
    assert len(failures) == 1 and failures[0].startswith("int8 flying: ")
    different, moves = map(int, re.search(r"(\d+) of (\d+)", report[2]).groups())
    changed, trips = map(int, re.search(r"(\d+) of (\d+)", report[3]).groups())
    assert 0 < different <= moves
    assert 0 < changed <= trips == 200
