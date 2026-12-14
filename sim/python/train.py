"""Teach Belfy with PPO. Run: python train.py [lesson] [steps], or python train.py steps. Saves ../models/belfy_ppo.zip"""
import sys
from pathlib import Path

import torch
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.logger import configure
from stable_baselines3.common.vec_env import VecFrameStack

from belfy_env import LOOK, RESERVED, BlankRoomEnv
from gate import MODELS
from lessons import LESSONS, pool, refusal

SIM = Path(__file__).resolve().parent.parent
torch.set_num_threads(1)


def zero_reserved(model, stack):
    """Zero the first-layer weights that read reserved slots, in every stacked look, in both nets."""
    cols = [k * LOOK["v2"] + i for k in range(stack) for i in sorted(RESERVED)]
    for net in (model.policy.mlp_extractor.policy_net, model.policy.mlp_extractor.value_net):
        net[0].weight.data[:, cols] = 0.0


def train(lesson, seed=0, steps=None, verbose=1, log_dir=None):
    homes = {"homes": pool(lesson.home_level, seed)} if lesson.home_level else {}
    env = make_vec_env(BlankRoomEnv, n_envs=8, seed=seed, env_kwargs={"n_boxes": lesson.n_boxes, **lesson.env_kwargs, **homes})
    if lesson.stack > 1:
        env = VecFrameStack(env, n_stack=lesson.stack)
    if lesson.start_from:
        model = PPO.load(MODELS / f"{lesson.start_from}_seed{seed}.zip", env=env, device="cpu", ent_coef=lesson.ent_coef)
    else:
        model = PPO("MlpPolicy", env, seed=seed, device="cpu", n_steps=256, batch_size=512, ent_coef=lesson.ent_coef, verbose=verbose)
        if lesson.env_kwargs.get("senses") == "v2":
            zero_reserved(model, lesson.stack)
    model.set_logger(configure(str(log_dir or SIM / "runs" / f"{lesson.name}_seed{seed}"), ["stdout", "csv"] if verbose else ["csv"]))
    model.learn(steps or lesson.train_steps)
    return model


def step_count(word):
    """A whole number above 0, like 300000 or 300_000, else None."""
    try:
        steps = int(word)
    except ValueError:
        return None
    return steps if steps > 0 else None


if __name__ == "__main__":
    args = sys.argv[1:] or ["dodge_boxes"]
    if step_count(args[0]):
        args = ["dodge_boxes", *args]
    lesson = next((l for l in LESSONS if l.name == args[0]), None)
    steps = step_count(args[1]) if len(args) > 1 else None
    if lesson is None or (len(args) > 1 and steps is None):
        sys.exit(f"can't read {' '.join(sys.argv[1:])!r}. Use: python train.py [lesson] [steps], or python train.py steps. "
                 f"Lessons: {', '.join(l.name for l in LESSONS)}. Steps: a whole number above 0, like 300000")
    if why_not := refusal(lesson, LESSONS, MODELS, [0]):
        sys.exit(why_not)
    model = train(lesson, steps=steps)
    MODELS.mkdir(exist_ok=True)
    model.save(MODELS / "belfy_ppo")
