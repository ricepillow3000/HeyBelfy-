"""Proves a trained brain runs the same on the chip. Run from the repo root:
python sim/chip/check_brain.py sim/models/dodge_boxes_seed0.zip [lesson]
It builds the float and int8 C brains, runs 2,000 validation looks through both in node, and compares them with SB3.
Then it flies the lesson on the 200 validation rooms with the float brain and with the int8 math, and the int8 brain must meet the lesson's bars."""
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

import export
import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1] / "python"))

CHIP = Path(__file__).resolve().parent
LOOKS_PER_HOME = 10
ZIG = [sys.executable, "-m", "ziglang"]
STRICT = ["-target", "wasm32-wasi", "-Wall", "-Wextra", "-Werror", "-pedantic"]


def stage(layers, folder):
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


def collect(model, lesson):
    from belfy_env import VALIDATION_SEEDS, BlankRoomEnv
    env = BlankRoomEnv(n_boxes=lesson.n_boxes, held_out=True, **lesson.env_kwargs)
    size, wanted = lesson.stack * env.observation_space.shape[0], model.observation_space.shape[0]
    if size != wanted:
        raise ValueError(f"this brain takes {wanted} numbers but lesson {lesson.name} gives it {size}: pass the lesson it was trained on")
    looks = []
    for seed in VALIDATION_SEEDS:
        obs, _ = env.reset(seed=seed)
        stack = deque([np.zeros_like(obs)] * (lesson.stack - 1) + [obs], maxlen=lesson.stack)
        for _ in range(LOOKS_PER_HOME):
            looks.append(np.concatenate(stack))
            obs, _, ended, cut, _ = env.step(int(model.predict(looks[-1], deterministic=True)[0]))
            if ended or cut:
                obs, _ = env.reset(seed=seed)
                stack.extend([np.zeros_like(obs)] * (lesson.stack - 1))
            stack.append(obs)
    return np.array(looks, dtype=np.float32)


def dequantized(layers, bits=8):
    return [(q * s, b, t) for (w, b, t) in layers for q, s in [export.quantize(w, bits)]]


def fly(pick, lesson):
    from belfy_env import VALIDATION_SEEDS, BlankRoomEnv, room_scale
    from gate import run_episode
    env = BlankRoomEnv(n_boxes=lesson.n_boxes, held_out=True, **lesson.env_kwargs)
    trips = []
    for seed in VALIDATION_SEEDS:
        won, hits, steps, *_ = run_episode(env, pick, seed, lesson.stack)
        trips.append((won, hits, steps / room_scale(env.room)))
    return np.array(trips, dtype=float)


def averaged(trips):
    won, hits, steps = (column.mean() for column in trips.T)
    return float(100 * won), float(hits), float(steps)


def flying(model, lesson):
    from gate import judge
    int8_layers = dequantized(export.layers(model))
    float_move = lambda look: int(model.predict(look, deterministic=True)[0])
    differ = []

    def int8_move(look):
        move = int(np.argmax(export.scores(int8_layers, look)))
        differ.append(move != float_move(look))
        return move

    float_trips, int8_trips = fly(float_move, lesson), fly(int8_move, lesson)
    report = [f"flying {kind} success {success:.1f}%, hits {hits:.3f}, steps {steps:.1f}"
              for kind, trips in (("float:", float_trips), ("int8: ", int8_trips)) for success, hits, steps in [averaged(trips)]]
    report += [f"moves where int8 chose differently from SB3: {sum(differ)} of {len(differ)}",
               f"trips that ended differently from the float trip in the same room: {(int8_trips != float_trips).any(axis=1).sum()} of {len(float_trips)}"]
    return report, [f"int8 flying: {why}" for why in [judge(lesson, *averaged(int8_trips))] if why]


def check(model, lesson, folder, *flags):
    layers = export.layers(model)
    looks = collect(model, lesson)
    wanted = model.predict(looks, deterministic=True)[0]
    float_moves, float_scores = run(build(layers, folder, "brain_float.wasm", *flags), looks, folder)
    int8_moves, int8_scores = run(build(layers, folder, "brain_int8.wasm", "-DBELFY_INT8", *flags), looks, folder)
    int8_layers = dequantized(layers)
    float_gap = np.abs(float_scores - export.scores(layers, looks)).max()
    int8_gap = np.abs(int8_scores - export.scores(int8_layers, looks)).max()
    n, float_same, int8_same = len(looks), (float_moves == wanted).sum(), (int8_moves == wanted).sum()
    report = [f"float moves matching SB3: {float_same}/{n}", f"float worst score gap vs numpy: {float_gap:.2e}",
              f"int8 moves matching SB3: {int8_same}/{n}", f"int8 worst score gap vs its own numpy math: {int8_gap:.2e}",
              f"int8 worst score gap vs float: {np.abs(int8_scores - export.scores(layers, looks)).max():.2e}"]
    report += [f"{kind}: {flash} bytes in flash, {ram} bytes of RAM" for kind, (flash, ram) in export.footprint(layers).items()]
    rules = [(float_same == n, f"float moves: {float_same}/{n} match SB3, all must"),
             (float_gap < 1e-5, f"float scores: worst gap {float_gap:.2e}, must be under 1e-5"),
             (int8_gap < 1e-4, f"int8 scores: worst gap {int8_gap:.2e} from its own numpy math, must be under 1e-4"),
             (int8_same >= 0.99 * n, f"int8 moves: {int8_same}/{n} match SB3, at least 99% must")]
    return report, [why for ok, why in rules if not ok]


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("use: python check_brain.py brain.zip [lesson]")
    zip_path = Path(sys.argv[1])
    if not zip_path.is_file():
        sys.exit(f"no brain at {zip_path}: run `python train.py` in sim/python first, or pass the path to a trained brain zip")
    from lessons import LESSONS
    name = sys.argv[2] if len(sys.argv) == 3 else zip_path.name.split("_seed")[0]
    lesson = next((x for x in LESSONS if x.name == name), None)
    if lesson is None:
        sys.exit(f"no lesson called {name}: pass one of {', '.join(x.name for x in LESSONS)} as the second argument")
    from stable_baselines3 import PPO
    with tempfile.TemporaryDirectory() as folder:
        try:
            model = PPO.load(zip_path, device="cpu")
            report, failures = check(model, lesson, Path(folder))
        except ValueError as e:
            sys.exit(str(e))
    flown, flying_failures = flying(model, lesson)
    report += flown
    failures += flying_failures
    print("\n".join(report))
    for why in failures:
        print("FAILED", why, file=sys.stderr)
    sys.exit(1 if failures else 0)
