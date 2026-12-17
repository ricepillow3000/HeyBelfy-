import os, sys, pathlib
os.environ["PLANNER"] = "map"
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import train_plan
from sb3_contrib import RecurrentPPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv
from stable_baselines3.common.logger import configure

NAME = os.environ.get("NAME", "memory")
LEVELS = tuple(int(l) for l in os.environ.get("LEVELS", "7,8,9").split(","))


def make_env(n_envs=8, vec_env_cls=SubprocVecEnv, levels=LEVELS):
    return make_vec_env(train_plan.PlannedEnv, n_envs=n_envs, seed=0, env_kwargs=train_plan.env_kwargs(levels), vec_env_cls=vec_env_cls)


if __name__ == "__main__":
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
    env = make_env()
    start = os.environ.get("START")
    if start:
        model = RecurrentPPO.load(start, env=env, device="cpu")
    else:
        model = RecurrentPPO("MlpLstmPolicy", env, seed=0, device="cpu", n_steps=256, batch_size=512, ent_coef=0.01)
    model.set_logger(configure(str(train_plan.OUT / f"log_{NAME}"), ["csv"]))
    model.learn(steps, callback=train_plan.SaveLatest(NAME), reset_num_timesteps=not start)
    model.save(train_plan.OUT / f"{NAME}_final.zip")
