import os, sys, time, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import torch
import split, homes, mapper
from lidar import lidar
from stable_baselines3 import DQN, PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_util import make_vec_env
from stable_baselines3.common.vec_env import SubprocVecEnv, VecFrameStack
from stable_baselines3.common.logger import configure

MODELS = pathlib.Path(os.environ.get("MODELS", HERE.parents[1] / "models"))
PRACTICE = range(10000, 10040)
TRAIN = range(PRACTICE.stop, PRACTICE.stop + 300)
CHUNK = 100_000
EVERY = 25_000
CURIOUS = 0.1


class FlyEnv(split.SafeEnv):
    plan = None

    def reset(self, seed=None, options=None):
        self.plan, self.felt = None, np.zeros((0, 2))
        super().reset(seed=seed, options=options)
        self.plan, self.eye = mapper.FeelerMap(self.pos), split.NestEye(split.LIDAR_RANGE)
        return self._obs(), {}

    def _obs(self):
        if self.plan is None:
            return super()._obs()
        real = self.goal, self.nest_seen_at, self.nest_since
        reach = split.LIDAR_RANGE
        self.plan.see(self.pos, self.heading, lidar(self.pos, self.heading, self.room, self.boxes, split.LIDAR_RAYS, reach) * reach, reach)
        self.eye.look(self.pos, self.goal, self.boxes)
        self.goal = self.plan.next_stop(self.pos, self.eye.seen_at)
        self.nest_seen_at, self.nest_since, self.sight = self.eye.seen_at, self.eye.since, np.inf
        obs = super()._obs()
        self.goal, self.nest_seen_at, self.nest_since = real
        del self.sight
        return obs


def twin(ppo, env, warm=True, **kw):
    pi, act = ppo.policy.mlp_extractor.policy_net, ppo.policy.action_net
    dqn = DQN("MlpPolicy", env, policy_kwargs={"net_arch": [pi[0].out_features, pi[2].out_features], "activation_fn": type(pi[1])},
              device="cpu", gamma=ppo.gamma, **kw)
    if not warm:
        return dqn
    q = dqn.q_net.q_net
    with torch.no_grad():
        for i in (0, 2):
            q[i].weight.copy_(pi[i].weight)
            q[i].bias.copy_(pi[i].bias)
        q[4].weight.copy_(act.weight - act.weight.mean(0))
        q[4].bias.copy_(act.bias - act.bias.mean())
    dqn.q_net_target.load_state_dict(dqn.q_net.state_dict())
    return dqn


class Curve(BaseCallback):
    def __init__(self, path):
        super().__init__()
        self.path, self.rewards, self.landed, self.next = path, [], [], EVERY

    def _on_step(self):
        for info in self.locals["infos"]:
            if "episode" in info:
                self.rewards.append(info["episode"]["r"])
                self.landed.append(info["reached_goal"])
        if self.num_timesteps >= self.next:
            self.next += EVERY
            n = len(self.landed)
            print(f"curve steps={self.num_timesteps} trips={n} mean_reward={np.mean(self.rewards) if n else float('nan'):.2f} "
                  f"landed={sum(self.landed)}/{n} eps={self.model.exploration_rate:.3f}", flush=True)
            self.rewards, self.landed = [], []
            if self.num_timesteps % CHUNK < EVERY:
                self.model.save(self.path)
                print(f"saved {self.path.name}", flush=True)
        return True


if __name__ == "__main__":
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
    scratch = os.environ.get("START") == "scratch"
    path = MODELS / ("house_dqn_scratch_seed0.zip" if scratch else "house_dqn_seed0.zip")
    pool = [{**h, "boxes": homes.boxes(h).tolist()} for h in (homes.make_home(s, l) for s in TRAIN for l in (7, 8, 9))]
    kw = {"senses": "v2", "path_progress": True, "zone_k": 1.5, "step_cost": 0.03, "hit_penalty": 3.0, "homes": pool}
    env = VecFrameStack(make_vec_env(FlyEnv, n_envs=8, seed=0, env_kwargs=kw, vec_env_cls=SubprocVecEnv), n_stack=4)
    ppo = PPO.load(MODELS / "house_safe_seed0.zip", device="cpu")
    model = twin(ppo, env, not scratch, seed=0, buffer_size=200_000, learning_starts=20_000, batch_size=256, learning_rate=1e-4,
                 train_freq=4, gradient_steps=4, target_update_interval=8_000, exploration_fraction=0.1,
                 exploration_initial_eps=1.0 if scratch else CURIOUS, exploration_final_eps=CURIOUS)
    model.set_logger(configure(str(HERE / f"log_{path.stem}"), ["csv"]))
    print(f"settings: start={'scratch' if scratch else 'ppo'} GOVERN={split.SafeEnv.govern} LIDAR_RAYS={split.LIDAR_RAYS} LIDAR_RANGE={split.LIDAR_RANGE} "
          f"homes={TRAIN.start}-{TRAIN.stop - 1} levels=7,8,9 steps={steps} eps={model.exploration_initial_eps}->{model.exploration_final_eps}", flush=True)
    start = time.time()
    model.learn(steps, callback=Curve(path))
    model.save(path)
    print(f"done steps={model.num_timesteps} saved {path.name} after {time.time() - start:.0f}s", flush=True)
