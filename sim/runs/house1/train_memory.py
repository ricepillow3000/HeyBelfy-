import os, sys, pathlib
os.environ["PLANNER"] = "map"
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import train_plan
from sb3_contrib import RecurrentPPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv
from stable_baselines3.common.logger import configure


def make_env(n_envs=8, vec_env_cls=SubprocVecEnv):
    return make_vec_env(train_plan.PlannedEnv, n_envs=n_envs, seed=0, env_kwargs=train_plan.env_kwargs(), vec_env_cls=vec_env_cls)


if __name__ == "__main__":
    model = RecurrentPPO("MlpLstmPolicy", make_env(), seed=0, device="cpu", n_steps=256, batch_size=512, ent_coef=0.01)
    model.set_logger(configure(str(train_plan.OUT / "log_memory"), ["csv"]))
    model.learn(int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000, callback=train_plan.SaveLatest("memory"))
    model.save(train_plan.OUT / "memory_final.zip")
