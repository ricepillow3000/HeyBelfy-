"""Teach Belfy with PPO. Run: python train.py [steps]. Saves ../models/belfy_ppo.zip"""
import sys
from pathlib import Path

from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.logger import configure

from belfy_env import LEVEL2_BOXES, BlankRoomEnv

SIM = Path(__file__).resolve().parent.parent


def train(steps, n_boxes=LEVEL2_BOXES, seed=0, verbose=1, log_dir=SIM / "runs"):
    env = make_vec_env(BlankRoomEnv, n_envs=8, seed=seed, env_kwargs={"n_boxes": n_boxes})
    model = PPO("MlpPolicy", env, seed=seed, device="cpu", n_steps=256, batch_size=512, verbose=verbose)
    model.set_logger(configure(str(log_dir), ["stdout", "csv"] if verbose else ["csv"]))
    model.learn(steps)
    return model


if __name__ == "__main__":
    model = train(int(sys.argv[1]) if len(sys.argv) > 1 else 300_000)
    (SIM / "models").mkdir(exist_ok=True)
    model.save(SIM / "models" / "belfy_ppo")
