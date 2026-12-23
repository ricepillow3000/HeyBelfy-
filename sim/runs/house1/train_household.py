"""More practice for the film brain in the household homes, paid for closing in on the stop her own map picks.
Run: PLANNER=map GOVERN=ahead LIDAR_RAYS=36 LIDAR_RANGE=6 SIGHT_RANGE=6 python train_household.py START.zip STEPS OUT_FOLDER"""
import sys
import numpy as np
from train_honest import HonestEnv, PPO, SubprocVecEnv, VecFrameStack, configure, homes, make_vec_env
from stable_baselines3.common.callbacks import CheckpointCallback

SEEDS = range(10100, 10400)
WORKERS = 4


class FollowEnv(HonestEnv):
    def _stop(self):
        return self.goal if self.plan is None or self.plan.stop is None else self.plan.stop

    def _distance_key(self):
        return self.pos.tobytes(), self._stop().tobytes()

    def _goal_distance(self):
        return float(np.linalg.norm(self._stop() - self.pos))


def pool():
    made = []
    for s in SEEDS:
        big, small = ({**h, "boxes": homes.boxes(h).tolist()} for h in (homes.make_home(s, homes.HOUSEHOLD), homes.make_home(s, homes.HALL + s % 3)))
        made += [big, big, small]
    return made


if __name__ == "__main__":
    start, steps, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    kw = {"senses": "v2", "zone_k": 1.5, "step_cost": 0.05, "hit_penalty": 3.0, "homes": pool()}
    print(f"homes ready {len(kw['homes'])}", flush=True)
    env = VecFrameStack(make_vec_env(FollowEnv, n_envs=WORKERS, seed=0, env_kwargs=kw, vec_env_cls=SubprocVecEnv), n_stack=4)
    model = PPO.load(start, env=env, device="cpu", learning_rate=1e-4, n_steps=512)
    model.set_logger(configure(out, ["csv"]))
    model.learn(steps, callback=CheckpointCallback(100_000 // WORKERS, out, "brain"))
