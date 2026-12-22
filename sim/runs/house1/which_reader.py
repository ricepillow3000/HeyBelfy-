import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import split, homes
from stable_baselines3 import PPO
noisy = split.scan
kinds = {"_feelers": "feel", "look": "map", "_room_ahead": "slow"}
only = os.environ["ONLY"]
def scan(env, n, r):
    if kinds.get(sys._getframe(1).f_code.co_name) == only:
        return noisy(env, n, r)
    return split.lidar(env.pos, env.heading, env.room, env.boxes, n, r) * r
split.scan = scan
m = PPO.load(sys.argv[1], device="cpu")
logs = [split.fly(m, homes.make_home(s, 9)) for s in range(10000, 10040)]
ends = [split.why(l) for l in logs]
print(only, "landed", ends.count("landed"), "/40 stuck", ends.count("stuck"), "clock", ends.count("clock"), "hard", ends.count("hard hit"), "mean bumps", round(float(np.mean([l["bumps"] for l in logs])), 1), flush=True)
