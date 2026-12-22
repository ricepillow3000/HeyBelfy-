"""Makes the ESP32-CAM timing sketch from a trained brain. Run from sim/chip:
python esp32/make_sketch.py brain.zip
It writes belfy_weights.h and belfy_probe.h into esp32/belfy_timing and copies belfy_brain.c and belfy_brain.h there.
The probe holds 8 real looks, plus what the PC's C brain answers for each one (float and int8)."""
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

import numpy as np

CHIP = Path(__file__).resolve().parents[1]
SKETCH = Path(__file__).resolve().parent / "belfy_timing"
ZIG = [sys.executable, "-m", "ziglang"]
LOOKS = 8
LOOK_OF_TRIP = 6


def record_looks(model):
    from belfy_env import VALIDATION_SEEDS, BlankRoomEnv
    env = BlankRoomEnv(n_boxes=3, senses="v2", held_out=True)
    looks = []
    for seed in list(VALIDATION_SEEDS)[:LOOKS]:
        obs, _ = env.reset(seed=seed)
        stack = deque([np.zeros_like(obs)] * 3 + [obs], maxlen=4)
        for _ in range(LOOK_OF_TRIP):
            look = np.concatenate(stack)
            obs, *_ = env.step(int(model.predict(look, deterministic=True)[0]))
            stack.append(obs)
        looks.append(look)
    return np.array(looks, dtype=np.float32)


def pc_answers(looks, folder, *flags):
    wasm = folder / "pc.wasm"
    subprocess.run([*ZIG, "cc", "-target", "wasm32-wasi", "-std=c99", "-O2", *flags, f"-I{SKETCH}", str(SKETCH / "belfy_brain.c"),
                    str(CHIP / "tests" / "run_brain.c"), "-o", str(wasm), "-lm"], check=True)
    looks.astype("<f4").tofile(folder / "looks.bin")
    runner = ["node", "--no-warnings", str(CHIP / "tests" / "run_brain.mjs"), str(wasm), str(folder), "looks.bin"]
    rows = np.array([line.split() for line in subprocess.run(runner, check=True, capture_output=True, text=True).stdout.splitlines()], dtype=float)
    return rows[:, 0].astype(int), rows[:, 1:]


def table(name, matrix):
    real = lambda v: f"{float(v):.9e}f"
    rows = ",\n".join("{" + ", ".join(real(v) for v in row) + "}" for row in matrix)
    return f"static const float {name}[{len(matrix)}][{len(matrix[0])}] = {{\n{rows}\n}};\n"


def probe_header(looks, answers):
    parts = ["#ifndef BELFY_PROBE_H", "#define BELFY_PROBE_H", '#include "belfy_weights.h"', f"#define PROBE_LOOKS {len(looks)}",
             table("probe_obs", looks)]
    for kind, (moves, scores) in answers.items():
        parts.append(f"static const int probe_{kind}_move[PROBE_LOOKS] = {{{', '.join(str(m) for m in moves)}}};")
        parts.append(table(f"probe_{kind}_scores", scores))
    return "\n".join([*parts, "#endif", ""])


def main(zip_path):
    import export
    from stable_baselines3 import PPO
    model = PPO.load(zip_path, device="cpu")
    SKETCH.mkdir(parents=True, exist_ok=True)
    for name in ("belfy_brain.c", "belfy_brain.h"):
        shutil.copy(CHIP / name, SKETCH / name)
    (SKETCH / "belfy_weights.h").write_text(export.header(export.layers(model)), encoding="utf-8", newline="\n")
    looks = record_looks(model)
    with tempfile.TemporaryDirectory() as tmp:
        answers = {"float": pc_answers(looks, Path(tmp)), "int8": pc_answers(looks, Path(tmp), "-DBELFY_INT8")}
    if answers["float"][0].tolist() != model.predict(looks, deterministic=True)[0].tolist():
        sys.exit("the PC's C brain and SB3 pick different moves on these looks, so the probe would be wrong")
    (SKETCH / "belfy_probe.h").write_text(probe_header(looks, answers), encoding="utf-8", newline="\n")
    print("wrote", SKETCH)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("use: python esp32/make_sketch.py brain.zip")
    if not Path(sys.argv[1]).is_file():
        sys.exit(f"no brain at {sys.argv[1]}: run `python train.py` in sim/python first, or pass the path to a trained brain zip")
    sys.path[:0] = [str(CHIP), str(CHIP.parent / "python")]
    main(sys.argv[1])
