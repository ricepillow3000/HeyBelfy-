import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import split, homes
from stable_baselines3 import PPO
m = PPO.load(sys.argv[1], device="cpu")
lv = int(os.environ.get("LV", "9"))
logs = [split.fly(m, homes.make_home(s, lv)) for s in range(10000, 10040)]
ends = [split.why(l) for l in logs]
print(os.environ.get("TAG"), "L", lv, "landed", ends.count("landed"), "/40 stuck", ends.count("stuck"), "clock", ends.count("clock"), "hard", ends.count("hard hit"), "bumps", round(float(np.mean([l["bumps"] for l in logs])), 1), flush=True)
