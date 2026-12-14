import pathlib
import shutil
import subprocess
import sys
from collections import deque

import numpy as np
import pytest

import export

CHIP = pathlib.Path(__file__).resolve().parents[1]
LOOKS_PER_HOME = 10
ZIG = [sys.executable, "-m", "ziglang"]
STRICT = ["-target", "wasm32-wasi", "-Wall", "-Wextra", "-Werror", "-pedantic"]


def stage(layers, folder):
    pytest.importorskip("ziglang", reason="the C compiler: python -m pip install ziglang==0.17.1")
    (folder / "belfy_weights.h").write_text(export.header(layers), encoding="utf-8")
    for name in ("belfy_brain.c", "belfy_brain.h"):
        shutil.copy(CHIP / name, folder / name)


def build(layers, folder, out, *flags):
    stage(layers, folder)
    subprocess.run([*ZIG, "cc", *STRICT, "-std=c99", "-O2", *flags, f"-I{folder}", str(folder / "belfy_brain.c"),
                    str(CHIP / "tests" / "run_brain.c"), "-o", str(folder / out), "-lm"], check=True)
    return folder / out


def run(wasm, looks, tmp_path):
    looks.astype("<f4").tofile(tmp_path / "looks.bin")
    runner = ["node", "--no-warnings", str(CHIP / "tests" / "run_brain.mjs"), str(wasm), str(tmp_path), "looks.bin"]
    lines = subprocess.run(runner, check=True, capture_output=True, text=True).stdout.splitlines()
    rows = np.array([line.split() for line in lines], dtype=float)
    return rows[:, 0].astype(int), rows[:, 1:]


@pytest.fixture(scope="module")
def brain(tmp_path_factory):
    pytest.importorskip("stable_baselines3", reason="CI has no training library")
    from belfy_env import VALIDATION_SEEDS, BlankRoomEnv
    from lessons import Lesson
    from train import train
    lesson = Lesson("chip", n_boxes=3, train_steps=1, min_success=0, max_hits=9, max_steps=999, stack=4, env_kwargs={"senses": "v2"})
    model = train(lesson, seed=0, steps=2048, verbose=0, log_dir=tmp_path_factory.mktemp("log"))
    env = BlankRoomEnv(n_boxes=3, senses="v2", held_out=True)
    looks = []
    for seed in VALIDATION_SEEDS:
        obs, _ = env.reset(seed=seed)
        stack = deque([np.zeros_like(obs)] * 3 + [obs], maxlen=4)
        for _ in range(LOOKS_PER_HOME):
            looks.append(np.concatenate(stack))
            obs, *_ = env.step(int(model.predict(looks[-1], deterministic=True)[0]))
            stack.append(obs)
    looks = np.array(looks, dtype=np.float32)
    return export.layers(model), looks, model.predict(looks, deterministic=True)[0]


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
    layers, looks, _ = brain
    assert looks.shape == (2000, 124)
    assert [w.shape for w, _, _ in layers] == [(64, 124), (64, 64), (5, 64)]


def test_the_float_c_brain_picks_what_sb3_picks_every_time(brain, tmp_path):
    layers, looks, wanted = brain
    moves, scores = run(build(layers, tmp_path, "brain_float.wasm"), looks, tmp_path)
    assert moves.tolist() == wanted.tolist()
    assert np.abs(scores - export.scores(layers, looks)).max() < 1e-5
    print(f"\nfloat, 2,048-step test brain: {(moves == wanted).sum()}/{len(wanted)} same moves as SB3, worst score gap {np.abs(scores - export.scores(layers, looks)).max():.2e}")


def test_the_int8_c_brain_runs_the_int8_math_and_says_how_close_it_is(brain, tmp_path):
    layers, looks, wanted = brain
    for w, _, _ in layers:
        q, s = export.quantize(w)
        assert np.abs(q).max() == 127 and np.abs(q * s - w).max() <= s / 2 * (1 + 1e-6)
    moves, scores = run(build(layers, tmp_path, "brain_int8.wasm", "-DBELFY_INT8"), looks, tmp_path)
    int8_layers = [(q * s, b, t) for (w, b, t) in layers for q, s in [export.quantize(w)]]
    assert np.abs(scores - export.scores(int8_layers, looks)).max() < 1e-4
    best = np.sort(export.scores(layers, looks), axis=1)
    print(f"\nint8, 2,048-step test brain: {(moves == wanted).sum()}/{len(wanted)} same moves as SB3, "
          f"worst score gap {np.abs(scores - export.scores(layers, looks)).max():.6f}, "
          f"smallest float gap between the top two moves {(best[:, -1] - best[:, -2]).min():.6f}")
