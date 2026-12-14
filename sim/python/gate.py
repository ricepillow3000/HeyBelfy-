"""The exam: grade a brain on rooms it never saw. Run: python gate.py <lesson> --seeds 0 1 2 [--steps N]
Trains one brain per seed, grades each, prints PASS only if every seed passes. Exit code 0 = PASS, 1 = FAIL."""
import argparse
import json
import subprocess
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from belfy_env import BlankRoomEnv, room_scale
from lessons import LESSONS, refusal

FIRST_SEED = 1000
CHECK_SEED = 2000
RUNS = Path(__file__).resolve().parents[1] / "runs"
MODELS = Path(__file__).resolve().parents[1] / "models"


@dataclass(frozen=True)
class Result:
    success: float
    hits: float
    steps: float
    passed: bool
    why: str


def run_episode(env, pick, seed, stack=1):
    """A brain with stack > 1 sees her last looks side by side, oldest first, zeros at the start of a trip (like VecFrameStack)."""
    obs, _ = env.reset(seed=seed)
    looks = deque([np.zeros_like(obs)] * (stack - 1) + [obs], maxlen=stack)
    path, hits, done = [env.pos.copy()], 0, False
    while not done:
        obs, _, terminated, truncated, info = env.step(pick(np.concatenate(list(looks))))
        looks.append(obs)
        path.append(env.pos.copy())
        hits += info["wall_hit"]
        done = terminated or truncated
    return info["reached_goal"], hits, env.steps, np.array(path), env.goal.copy(), env.boxes.copy()


def stack_of(model):
    """How many looks a trained model sees at once: its input size over one look."""
    return model.observation_space.shape[0] // BlankRoomEnv.observation_space.shape[0]


def judge(lesson, success, hits, steps):
    misses = [
        f"success {success:.1f}% is below {lesson.min_success}%" if success < lesson.min_success else "",
        f"hits {hits:.2f} per trip is above {lesson.max_hits}" if hits > lesson.max_hits else "",
        f"steps {steps:.1f} is above {lesson.max_steps}" if steps > lesson.max_steps else "",
    ]
    return "; ".join(m for m in misses if m)


def exam(model, lesson, rooms=100, first_seed=FIRST_SEED):
    env = BlankRoomEnv(n_boxes=lesson.n_boxes, room_sizes=lesson.env_kwargs.get("room_sizes", False))
    pick = lambda obs: int(model.predict(obs, deterministic=True)[0])
    runs = []
    for i in range(rooms):
        r = run_episode(env, pick, first_seed + i, lesson.stack)
        runs.append((r[0], r[1], r[2] / room_scale(env.room)))
    success, hits, steps = (float(v) for v in (100 * np.mean([r[0] for r in runs]), np.mean([r[1] for r in runs]), np.mean([r[2] for r in runs])))
    why = judge(lesson, success, hits, steps)
    return Result(success, hits, steps, not why, why)


def train_model(lesson, seed, steps):
    from train import train

    commit, passes = commit_label(Path(__file__).parent), []

    def check(model):
        result = exam(model, lesson, rooms=200, first_seed=CHECK_SEED)
        passes.append(result.passed)
        log_result("checks", lesson, seed, commit, result, training_steps=model.num_timesteps)
        return passes[-2:] != [True, True]

    return train(lesson, seed, steps, verbose=0, log_dir=RUNS / f"{lesson.name}_seed{seed}", check=check)


def log_result(name, lesson, seed, commit, result, **extra):
    line = {"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lesson": lesson.name, "seed": seed, "commit": commit, **extra, **asdict(result)}
    with open(RUNS / f"{name}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")


def commit_label(folder):
    return subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True, text=True, cwd=folder).stdout.strip()


def log_tensorboard(lesson, seed, result):
    from torch.utils.tensorboard import SummaryWriter

    with SummaryWriter(RUNS / "tb" / lesson.name / f"seed{seed}") as tb:
        for tag, value in (("success", result.success), ("hits", result.hits), ("steps", result.steps), ("passed", float(result.passed))):
            tb.add_scalar(f"exam/{tag}", value, 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lesson", choices=[l.name for l in LESSONS])
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--steps", type=int, help="training steps (default: the lesson's own)")
    ap.add_argument("--no-tb", action="store_true", help="skip TensorBoard (it needs torch)")
    args = ap.parse_args(argv)
    lesson = next(l for l in LESSONS if l.name == args.lesson)
    if why_not := refusal(lesson, LESSONS, MODELS, args.seeds):
        raise SystemExit(why_not)
    commit = commit_label(Path(__file__).parent)
    RUNS.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)

    print(f"{lesson.name}: need success >= {lesson.min_success}%, hits <= {lesson.max_hits}, steps <= {lesson.max_steps}")
    print("seed  success  hits  steps  result")
    results = []
    for seed in args.seeds:
        model = train_model(lesson, seed, args.steps)
        keep = MODELS / f"{lesson.name}_seed{seed}.zip"
        try_zip = MODELS / f"{lesson.name}_seed{seed}_try.zip"
        model.save(try_zip)
        result = exam(model, lesson)
        if result.passed:
            try_zip.replace(keep)
        results.append(result)
        print(f"{seed:4d}  {result.success:6.1f}%  {result.hits:4.2f}  {result.steps:5.1f}  {'PASS' if result.passed else 'FAIL: ' + result.why}")
        log_result("exams", lesson, seed, commit, result)
        if not args.no_tb:
            log_tensorboard(lesson, seed, result)
    ok = all(r.passed for r in results)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
