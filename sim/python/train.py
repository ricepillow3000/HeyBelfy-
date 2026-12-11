"""Teach Belfy with PPO. Run: python train.py [steps]. Saves ../models/belfy_ppo.zip"""
import sys
from pathlib import Path

from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.logger import configure

from belfy_env import LEVEL2_BOXES, BlankRoomEnv

SIM = Path(__file__).resolve().parent.parent
STEPS = int(sys.argv[1]) if len(sys.argv) > 1 else 300_000

env = make_vec_env(BlankRoomEnv, n_envs=8, seed=0, env_kwargs={"n_boxes": LEVEL2_BOXES})
model = PPO("MlpPolicy", env, seed=0, device="cpu", n_steps=256, batch_size=512, verbose=1)
model.set_logger(configure(str(SIM / "runs"), ["stdout", "csv"]))
model.learn(STEPS)
(SIM / "models").mkdir(exist_ok=True)
model.save(SIM / "models" / "belfy_ppo")
