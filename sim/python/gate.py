"""The exam: grade a brain on rooms it never saw. Run: python gate.py <lesson> --seeds 0 1 2 [--steps N]
Trains one brain per seed, grades each, prints PASS only if every seed passes. Exit code 0 = PASS, 1 = FAIL."""
import argparse
import json
import subprocess
import sys
from collections import deque
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from belfy_env import EXAM_SEEDS, LOOK, VALIDATION_SEEDS, BlankRoomEnv, room_scale
from lessons import LESSONS, refusal

CHECK_EVERY = 500_000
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


def stack_of(model, senses="v1"):
    """How many looks a trained model sees at once: its input size over one look."""
    return model.observation_space.shape[0] // LOOK[senses]


def judge(lesson, success, hits, steps):
    misses = [
        f"success {success:.1f}% is below {lesson.min_success}%" if success < lesson.min_success else "",
        f"hits {hits:.2f} per trip is above {lesson.max_hits}" if hits > lesson.max_hits else "",
        f"steps {steps:.1f} is above {lesson.max_steps}" if steps > lesson.max_steps else "",
    ]
    return "; ".join(m for m in misses if m)


def exam(model, lesson, rooms=100, senses=None, first=EXAM_SEEDS.start):
    env = BlankRoomEnv(n_boxes=lesson.n_boxes, held_out=True, **{**lesson.env_kwargs, **({"senses": senses} if senses else {})})
    stack = stack_of(model, env.senses)
    pick = lambda obs: int(model.predict(obs, deterministic=True)[0])
    runs = []
    for i in range(rooms):
        r = run_episode(env, pick, first + i, stack)
        runs.append((r[0], r[1], r[2] / room_scale(env.room)))
    success, hits, steps = (float(v) for v in (100 * np.mean([r[0] for r in runs]), np.mean([r[1] for r in runs]), np.mean([r[2] for r in runs])))
    why = judge(lesson, success, hits, steps)
    return Result(success, hits, steps, not why, why)


def train_model(lesson, seed, steps):
    from train import train

    return train(lesson, seed, steps, verbose=0, log_dir=RUNS / f"{lesson.name}_seed{seed}")


def load_model(path):
    from stable_baselines3 import PPO

    return PPO.load(path, device="cpu")


def train_best(lesson, seed, total, keep):
    """Trains in chunks, grades each on validation rooms, and returns the best checkpoint (saved at keep) and its step count."""
    model, best = train_model(lesson, seed, min(CHECK_EVERY, total)), None
    while True:
        check = exam(model, lesson, first=VALIDATION_SEEDS.start)
        rank = (check.passed, check.success, -check.hits, -check.steps)
        if best is None or rank > best[0]:
            best = rank, model.num_timesteps
            model.save(keep)
        if model.num_timesteps >= total:
            break
        model.learn(min(CHECK_EVERY, total - model.num_timesteps), reset_num_timesteps=False)
    return (model if best[1] == model.num_timesteps else load_model(keep)), best[1]


def git_out(folder, *args):
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=folder, check=True).stdout.strip()


def changed_files(folder):
    """Edited or new files under this folder that are not committed (ignored files don't count)."""
    return git_out(folder, "status", "--porcelain", "--untracked-files=normal", "--", ".").splitlines()


def exams_path(folder):
    """One exam log for every worktree of the repo: the main checkout's sim/runs."""
    common = Path(git_out(folder, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    return common.parent / "sim" / "runs" / "exams.jsonl"


def lock(f, on):
    """Byte 0 of a side lock file, so seed processes take turns writing and readers never get blocked."""
    f.seek(0)
    if sys.platform == "win32":
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK if on else msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f, fcntl.LOCK_EX if on else fcntl.LOCK_UN)


def log_line(path, **fields):
    with open(Path(path).with_name(Path(path).name + ".lock"), "a") as guard:
        lock(guard, True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), **fields}) + "\n")
        lock(guard, False)


def commit_sha(folder):
    return git_out(folder, "rev-parse", "--short", "HEAD")


def tree_hash(folder):
    """Names this folder's exact contents: a commit elsewhere in the repo leaves it the same."""
    return git_out(folder, "rev-parse", "HEAD:./")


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
    if len(set(args.seeds)) != len(args.seeds) or not set(args.seeds) <= {0, 1, 2}:
        raise SystemExit("seeds must be 0, 1 or 2, each once")
    lesson = next(l for l in LESSONS if l.name == args.lesson)
    if why_not := refusal(lesson, LESSONS, MODELS, args.seeds):
        raise SystemExit(why_not)
    folder = Path(__file__).parent
    if changed_files(folder):
        raise SystemExit("commit your changes first: an official attempt runs on one clean commit")
    attempt = f"{lesson.name}@{tree_hash(folder)}"
    exams = exams_path(folder)
    history = [json.loads(l) for l in exams.read_text(encoding="utf-8").splitlines()] if exams.exists() else []
    official = [h for h in history if h["lesson"] == lesson.name and "attempt_id" in h]
    if attempt not in {h["attempt_id"] for h in official} and len({h["attempt_id"] for h in official}) >= 3:
        raise SystemExit(f"BLOCKED: {lesson.name} used its 3 official attempts")
    mine = [h for h in official if h["attempt_id"] == attempt]
    if again := {h["seed"] for h in mine} & set(args.seeds):
        raise SystemExit(f"seed {min(again)} already ran in attempt {attempt}: no reruns on the same code")
    passed_seeds = {h["seed"] for h in mine if h["passed"]}
    commit = commit_sha(folder)
    RUNS.mkdir(parents=True, exist_ok=True)
    exams.parent.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)

    for seed in args.seeds:
        log_line(exams, lesson=lesson.name, seed=seed, commit=commit, attempt_id=attempt, steps=args.steps or lesson.train_steps, passed=False, started=True)

    print(f"{lesson.name}: need success >= {lesson.min_success}%, hits <= {lesson.max_hits}, steps <= {lesson.max_steps}")
    print("seed  success  hits  steps  result")
    results = []
    for seed in args.seeds:
        keep = MODELS / f"{lesson.name}_seed{seed}.zip"
        try_zip = MODELS / f"{lesson.name}_seed{seed}_try.zip"
        model, kept_at = train_best(lesson, seed, args.steps or lesson.train_steps, try_zip)
        confirm = exam(model, lesson, first=VALIDATION_SEEDS.start + 100)
        result = exam(model, lesson)
        senses = lesson.env_kwargs.get("senses")
        retests = {earlier.name: exam(model, earlier, senses=senses) for earlier in LESSONS[:LESSONS.index(lesson)]}
        failed = "; ".join(f"re-test {name}: {r.why}" for name, r in retests.items() if not r.passed)
        result = replace(result, passed=result.passed and not failed, why="; ".join(w for w in (result.why, failed) if w))
        results.append(result)
        print(f"{seed:4d}  {result.success:6.1f}%  {result.hits:4.2f}  {result.steps:5.1f}  {'PASS' if result.passed else 'FAIL: ' + result.why}")
        log_line(exams, lesson=lesson.name, seed=seed, commit=commit, attempt_id=attempt, **asdict(result),
                 confirm={k: v for k, v in asdict(confirm).items() if k != "why"}, kept_at=kept_at,
                 retests=[{"lesson": name, **{k: v for k, v in asdict(r).items() if k != "why"}} for name, r in retests.items()])
        passed_seeds |= {seed} if result.passed else set()
        if result.passed:
            try_zip.replace(keep)
        if not args.no_tb:
            log_tensorboard(lesson, seed, result)
    ok = all(r.passed for r in results)
    print("PASS" if ok else "FAIL")
    print(f"attempt {attempt}: seeds passed so far {sorted(passed_seeds)}")
    if {0, 1, 2} <= passed_seeds:
        print(f"RUNG PASSED: {lesson.name} attempt {attempt}, set passed=True in lessons.py")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
