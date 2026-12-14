"""Teach Belfy with PPO. Run: python train.py [lesson] [steps]. Saves ../models/belfy_ppo.zip"""
import sys
from pathlib import Path

from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.logger import configure
from stable_baselines3.common.vec_env import VecFrameStack

from belfy_env import BlankRoomEnv
from lessons import LESSONS

SIM = Path(__file__).resolve().parent.parent


def train(lesson, seed=0, steps=None, verbose=1, log_dir=None):
    env = make_vec_env(BlankRoomEnv, n_envs=8, seed=seed, env_kwargs={"n_boxes": lesson.n_boxes, **lesson.env_kwargs})
    if lesson.stack > 1:
        env = VecFrameStack(env, n_stack=lesson.stack)
    model = PPO("MlpPolicy", env, seed=seed, device="cpu", n_steps=256, batch_size=512, ent_coef=lesson.ent_coef, verbose=verbose)
    model.set_logger(configure(str(log_dir or SIM / "runs" / f"{lesson.name}_seed{seed}"), ["stdout", "csv"] if verbose else ["csv"]))
    model.learn(steps or lesson.train_steps)
    return model


if __name__ == "__main__":
    lesson = next(l for l in LESSONS if l.name == (sys.argv[1] if len(sys.argv) > 1 else "dodge_boxes"))
    model = train(lesson, steps=int(sys.argv[2]) if len(sys.argv) > 2 else None)
    (SIM / "models").mkdir(exist_ok=True)
    model.save(SIM / "models" / "belfy_ppo")
