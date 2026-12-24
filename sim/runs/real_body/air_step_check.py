"""CPU time of one move without and with the home air, and how much it matters that the air is looked up once a look (0.3 s) and not every 0.1 s."""
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]
import belfy_env as E
import home_air
import numpy as np
from fast import FastEnv
from real_body import RealBodyEnv, pool

homes = pool(range(43_200, 43_212), [9])
def cost(real_air):
    env = FastEnv(homes=[homes[0]], air=.05, like_chip=True, real_air=real_air)
    env.reset(seed=1)
    env.step(1)
    t = time.process_time()
    for _ in range(100_000):
        env.step(1)
    return (time.process_time() - t) * 10
for _ in range(2):
    print("microseconds a move, old wind", round(cost(False), 1), "home air", round(cost(True), 1))
class Often(RealBodyEnv):
    def _fly(self, power):
        self.around = np.array(home_air.carry(*self.pos, self.radius, self.clock, self.draft[0], self.waves, self.room, self.boxes))
        return super()._fly(power)
apart = []
for home in homes:
    ends = []
    for Env in (RealBodyEnv, Often):
        env = Env(homes=[home], air=.05, real_air=True)
        env.reset(seed=home["seed"])
        for _ in range(600):
            env.step(E.IDLE)
        ends.append(env.pos.copy())
    apart.append(np.hypot(*np.subtract(*ends)))
print("3 minutes, never moves: how far apart the two ways end, m", np.round(sorted(apart), 3))
