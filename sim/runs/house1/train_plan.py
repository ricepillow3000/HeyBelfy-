import os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
os.environ["GOVERN"] = "1"
import split, homes, mapper, belfy_env as E
OWN_MAP = os.environ.get("PLANNER") == "map"
TAG = "own" if OWN_MAP else "safe"
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv, VecFrameStack
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.logger import configure

OUT = pathlib.Path(__file__).parent


class PlannedEnv(split.SafeEnv):
    plan = None

    def reset(self, seed=None, options=None):
        super().reset(seed=seed, options=options)
        self.plan = mapper.FeelerMap(self.room) if OWN_MAP else split.Planner(self.goal, self.boxes, self.room)
        return self._obs(), {}

    def _obs(self):
        if self.plan is None:
            return super()._obs()
        real = self.goal, self.nest_seen_at, self.nest_since
        if OWN_MAP:
            self.plan.see(self.pos, self.heading, self._feelers() * E.FEELER_RANGE)
            self.goal = self.plan.next_stop(self.pos, self.goal if not E._blocked(self.pos, self.goal, self.boxes) else self.nest_seen_at)
        else:
            self.goal = self.plan.next_stop(self.pos)
        obs = super()._obs()
        self.goal, self.nest_seen_at, self.nest_since = real
        return obs


def env_kwargs(levels=(7, 8, 9)):
    pool = [{**h, "boxes": homes.boxes(h).tolist()} for h in (homes.make_home(s, l) for s in range(10000, 10300) for l in levels)]
    return {"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0, "homes": pool}


class SaveLatest(BaseCallback):
    def __init__(self, tag=TAG):
        super().__init__()
        self.tag = tag

    def _on_rollout_end(self):
        if self.num_timesteps % 250_000 < self.model.n_steps * self.model.n_envs:
            self.model.save(OUT / f"{self.tag}_latest.zip")

    def _on_step(self):
        return True


if __name__ == "__main__":
    env = VecFrameStack(make_vec_env(PlannedEnv, n_envs=8, seed=0, env_kwargs=env_kwargs(), vec_env_cls=SubprocVecEnv), n_stack=4)
    model = PPO.load("C:/Users/john4/Claude/Projects/HeyBelfy/sim/models/" + ("house_safe_seed0.zip" if OWN_MAP else "passed-backup/dodge_boxes_seed0.zip"), env=env, device="cpu", ent_coef=0.01)
    model.set_logger(configure(str(OUT / f"log_{TAG}"), ["csv"]))
    model.learn(1_000_000, callback=SaveLatest())
    model.save(OUT / f"{TAG}_seed0_final.zip")
