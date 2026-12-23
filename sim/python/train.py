"""Teach Belfy with PPO. Run: python train.py [lesson] [steps] [--resume], or python train.py steps. Saves ../models/belfy_ppo.zip
With --resume the run saves itself as it goes, and picking it up again after a kill ends with the same brain as an unbroken run."""
import io
import os
import sqlite3
import sys
from contextlib import closing, nullcontext
from pathlib import Path

import cloudpickle
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.logger import configure
from stable_baselines3.common.vec_env import VecFrameStack

from belfy_env import LOOK, RESERVED, BlankRoomEnv
from gate import MODELS
from lessons import LESSONS, refusal

SIM = Path(__file__).resolve().parent.parent
SAVE_EVERY = 200_000
torch.set_num_threads(1)


def zero_reserved(model, stack):
    """Zero the first-layer weights that read reserved slots, in every stacked look, in both nets."""
    cols = [k * LOOK["v2"] + i for k in range(stack) for i in sorted(RESERVED)]
    for net in (model.policy.mlp_extractor.policy_net, model.policy.mlp_extractor.value_net):
        net[0].weight.data[:, cols] = 0.0


def save_run(model, folder, key):
    """Save the brain, the world it is in and every random-number state in one file, so a kill loses at most one chunk of steps."""
    brain = io.BytesIO()
    model.save(brain)
    env = model.env
    stacked = isinstance(env, VecFrameStack)
    state = {"key": key, "brain": brain.getvalue(), "venv": env.venv if stacked else env,
             "stacked_obs": env.stacked_obs if stacked else None,
             "rng": (torch.get_rng_state(), np.random.get_state())}
    with open(folder / "resume.pkl.tmp", "wb") as f:
        cloudpickle.dump(state, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(folder / "resume.pkl.tmp", folder / "resume.pkl")


def run_dir(lesson, seed):
    return SIM / "runs" / f"{lesson.name}_seed{seed}"


def only_run(folder):
    """Lock folder for this run, or exit if another run has it. The computer lets go when the lock is closed or the run dies."""
    folder.mkdir(parents=True, exist_ok=True)
    lock = sqlite3.connect(folder / "run.lock", timeout=0, isolation_level=None)
    try:
        lock.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as why:
        lock.close()
        if why.sqlite_errorcode != sqlite3.SQLITE_BUSY:
            raise
        sys.exit(f"another run is already training in {folder}. Wait for it to finish, or stop it first")
    return lock


def saved_run(folder, key):
    """The checkpoint in folder if it is for this lesson, seed and step target, None if there is none, an exit if it is another run's."""
    if not (folder / "resume.pkl").exists():
        return None
    with open(folder / "resume.pkl", "rb") as f:
        saved = cloudpickle.load(f)
    if saved["key"] != key:
        lesson, seed, target = saved["key"]
        sys.exit(f"{folder / 'resume.pkl'} is for lesson {lesson.name}, seed {seed}, {target} steps. "
                 f"Rerun with those settings and --resume, or delete resume.pkl to start over")
    return saved


def train(lesson, seed=0, steps=None, verbose=1, log_dir=None, resume=False, save_every=None):
    log_dir = Path(log_dir or run_dir(lesson, seed))
    target = steps or lesson.train_steps
    key = (lesson, seed, target)
    formats = ["stdout", "csv"] if verbose else ["csv"]
    saved = saved_run(log_dir, key) if resume else None
    if saved:
        env = saved["venv"]
        if saved["stacked_obs"] is not None:
            env = VecFrameStack(env, n_stack=lesson.stack)
            env.stacked_obs = saved["stacked_obs"]
        model = PPO.load(io.BytesIO(saved["brain"]), env=env, device="cpu", force_reset=False)
        torch.set_rng_state(saved["rng"][0])
        np.random.set_state(saved["rng"][1])
        print(f"resuming from step {model.num_timesteps} of {target}")
        model.set_logger(configure(str(log_dir / f"resumed_{model.num_timesteps}"), formats))
    else:
        env = make_vec_env(BlankRoomEnv, n_envs=8, seed=seed, env_kwargs={"n_boxes": lesson.n_boxes, **lesson.env_kwargs})
        if lesson.stack > 1:
            env = VecFrameStack(env, n_stack=lesson.stack)
        if lesson.start_from:
            model = PPO.load(MODELS / f"{lesson.start_from}_seed{seed}.zip", env=env, device="cpu", ent_coef=lesson.ent_coef)
        else:
            model = PPO("MlpPolicy", env, seed=seed, device="cpu", n_steps=256, batch_size=512, ent_coef=lesson.ent_coef, verbose=verbose)
            if lesson.env_kwargs.get("senses") == "v2":
                zero_reserved(model, lesson.stack)
        model.set_logger(configure(str(log_dir), formats))
    learn_kw = {"reset_num_timesteps": False} if saved else {}
    done = model.num_timesteps if saved else 0
    while done < target:
        model.learn(min(target - done, save_every or target), **learn_kw)
        learn_kw = {"reset_num_timesteps": False}
        if not save_every:
            break
        done = model.num_timesteps
        if done < target:
            save_run(model, log_dir, key)
    return model


def finish(model, folder=None):
    """Save the finished brain first, then drop the checkpoint, so a failed save never loses it."""
    MODELS.mkdir(exist_ok=True)
    model.save(MODELS / "belfy_ppo")
    if folder:
        (folder / "resume.pkl").unlink(missing_ok=True)


def step_count(word):
    """A whole number above 0, like 300000 or 300_000, else None."""
    try:
        steps = int(word)
    except ValueError:
        return None
    return steps if steps > 0 else None


if __name__ == "__main__":
    resume = "--resume" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--resume"] or ["dodge_boxes"]
    if step_count(args[0]):
        args = ["dodge_boxes", *args]
    lesson = next((l for l in LESSONS if l.name == args[0]), None)
    steps = step_count(args[1]) if len(args) > 1 else None
    if lesson is None or (len(args) > 1 and steps is None):
        sys.exit(f"can't read {' '.join(sys.argv[1:])!r}. Use: python train.py [lesson] [steps] [--resume], or python train.py steps. "
                 f"Lessons: {', '.join(l.name for l in LESSONS)}. Steps: a whole number above 0, like 300000")
    if why_not := refusal(lesson, LESSONS, MODELS, [0]):
        sys.exit(why_not)
    folder = run_dir(lesson, 0) if resume else None
    with closing(only_run(folder)) if resume else nullcontext():
        model = train(lesson, steps=steps, resume=resume, save_every=SAVE_EVERY if resume else None)
        finish(model, folder)
