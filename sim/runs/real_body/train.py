"""Teach the real body brain on practice houses. Run: python train.py [steps]
Saves sim/models/real_body_seed0.zip, checkpoints in sim/models/real_body/, and the brain JSON next to this file."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

import torch
from real_body import RealBodyEnv, export_brain, pool
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.logger import configure

MODELS = HERE.parents[1] / "models"
BRAIN = HERE / "real_body_brain.json"
ENVS = 8

if __name__ == "__main__":
    torch.set_num_threads(1)
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 4_000_000
    env = make_vec_env(RealBodyEnv, n_envs=ENVS, seed=0, env_kwargs={"homes": pool(range(10_000, 10_200), (0, 5, 9)), "shake": True})
    model = PPO("MlpPolicy", env, seed=0, device="cpu", n_steps=512, batch_size=512, gamma=0.995, ent_coef=0.01)
    model.set_logger(configure(str(HERE / "log"), ["csv"]))
    model.learn(steps, callback=CheckpointCallback(500_000 // ENVS, str(MODELS / "real_body"), name_prefix="real_body"))
    model.save(MODELS / "real_body_seed0")
    export_brain(model, BRAIN)
    print("wrote", BRAIN)
