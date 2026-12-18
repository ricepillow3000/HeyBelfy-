import os, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import split, homes, mapper, belfy_env as E
from lidar import lidar
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv, VecFrameStack
from stable_baselines3.common.logger import configure

MODELS = HERE.parents[1] / "models"


class HonestEnv(split.SafeEnv):
    plan = None

    def reset(self, seed=None, options=None):
        self.plan = None
        super().reset(seed=seed, options=options)
        self.plan = mapper.FeelerMap(self.room)
        return self._obs(), {}

    def _obs(self):
        if self.plan is None:
            return super()._obs()
        real = self.goal, self.nest_seen_at, self.nest_since
        reach = split.LIDAR_RANGE
        self.plan.see(self.pos, self.heading, lidar(self.pos, self.heading, self.room, self.boxes, split.LIDAR_RAYS, reach) * reach, reach)
        nest = self.goal if E._sees(self.pos, self.goal, self.boxes, self.sight) else self.nest_seen_at
        self.goal, self.sight = self.plan.next_stop(self.pos, nest), np.inf
        obs = super()._obs()
        self.goal, self.nest_seen_at, self.nest_since = real
        del self.sight
        return obs


if __name__ == "__main__":
    pool = [{**h, "boxes": homes.boxes(h).tolist()} for h in (homes.make_home(s, l) for s in range(10000, 10300) for l in (7, 8, 9))]
    kw = {"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0, "homes": pool}
    env = VecFrameStack(make_vec_env(HonestEnv, n_envs=8, seed=0, env_kwargs=kw, vec_env_cls=SubprocVecEnv), n_stack=4)
    model = PPO.load(MODELS / "house_safe_seed0.zip", env=env, device=os.environ.get("DEVICE", "cpu"), ent_coef=0.01)
    model.set_logger(configure(str(HERE / "log_honest"), ["csv"]))
    model.learn(int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000)
    model.save(MODELS / "house_honest_seed0.zip")
