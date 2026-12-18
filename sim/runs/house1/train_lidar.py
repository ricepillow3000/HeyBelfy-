import os, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
os.environ.update(GOVERN="ahead", PLANNER="map", LIDAR_RAYS="36", LIDAR_RANGE="6")
import torch
import split, homes, mapper, belfy_env as E
from lidar import lidar
from stable_baselines3 import PPO
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv, VecFrameStack
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.logger import configure

OUT = pathlib.Path(__file__).parent
START = "C:/Users/john4/Claude/Projects/HeyBelfy/sim/models/house_safe_seed0.zip"
TAG = os.environ.get("TAG", "lidar")


class PlannedEnv(split.SafeEnv):
    plan = None

    def reset(self, seed=None, options=None):
        super().reset(seed=seed, options=options)
        self.plan, self.eye = mapper.FeelerMap(self.pos), split.NestEye(split.LIDAR_RANGE)
        return self._obs(), {}

    def _obs(self):
        if self.plan is None:
            return super()._obs()
        real = self.goal, self.nest_seen_at, self.nest_since
        self.plan.see(self.pos, self.heading, lidar(self.pos, self.heading, self.room, self.boxes, split.LIDAR_RAYS, split.LIDAR_RANGE) * split.LIDAR_RANGE, split.LIDAR_RANGE)
        self.eye.look(self.pos, self.goal, self.boxes)
        self.goal = self.plan.next_stop(self.pos, self.eye.seen_at)
        self.nest_seen_at, self.nest_since = self.eye.seen_at, self.eye.since
        obs = super()._obs()
        self.goal, self.nest_seen_at, self.nest_since = real
        return obs


def env_kwargs(levels=(7, 8, 9)):
    pool = [{**h, "boxes": homes.boxes(h).tolist()} for h in (homes.make_home(s, l) for s in range(10000, 10300) for l in levels)]
    return {"senses": "v3", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0, "homes": pool}


def warm_start(old, new):
    two, three = E.LOOK["v2"], E.LOOK["v3"]
    stack = old.observation_space.shape[0] // two
    state = new.policy.state_dict()
    for name, w in old.policy.state_dict().items():
        if w.shape == state[name].shape:
            state[name] = w.clone()
            continue
        wide = torch.zeros_like(state[name])
        for k in range(stack):
            wide[:, k * three:k * three + two] = w[:, k * two:(k + 1) * two]
        state[name] = wide
    new.policy.load_state_dict(state)


class SaveLatest(BaseCallback):
    def __init__(self, hours):
        super().__init__()
        self.stop_at = time.time() + hours * 3600

    def _on_rollout_end(self):
        if self.num_timesteps % 250_000 < self.model.n_steps * self.model.n_envs:
            self.model.save(OUT / f"{TAG}_latest.zip")

    def _on_step(self):
        return time.time() < self.stop_at


if __name__ == "__main__":
    old = PPO.load(START, device="cpu")
    stack = old.observation_space.shape[0] // E.LOOK["v2"]
    env = VecFrameStack(make_vec_env(PlannedEnv, n_envs=8, seed=0, env_kwargs=env_kwargs(), vec_env_cls=SubprocVecEnv), n_stack=stack)
    model = PPO("MlpPolicy", env, seed=0, device="cuda", n_steps=old.n_steps, batch_size=old.batch_size, n_epochs=old.n_epochs,
                gamma=old.gamma, gae_lambda=old.gae_lambda, learning_rate=old.learning_rate, clip_range=old.clip_range, ent_coef=0.01, policy_kwargs=old.policy_kwargs)
    warm_start(old, model)
    model.set_logger(configure(str(OUT / f"log_{TAG}"), ["csv"]))
    model.learn(int(sys.argv[1]) if len(sys.argv) > 1 else 3_000_000, callback=SaveLatest(float(os.environ.get("HOURS", "2"))))
    model.save(OUT / f"{TAG}_final.zip")
