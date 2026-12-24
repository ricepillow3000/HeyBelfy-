import os, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "house1"))
import split
from split import E, PPO, homes, houses, why


class DraftEnv(split.SafeEnv):
    draft = float(os.environ.get("DRAFT", "0"))

    def reset(self, seed=None, options=None):
        rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(1)[0])
        self.start, self.periods, self.phases = rng.uniform(-np.pi, np.pi), rng.uniform(30, 120, 2), rng.uniform(-np.pi, np.pi, 2)
        return super().reset(seed=seed, options=options)

    def step(self, action):
        angle = self.start + np.sin(2 * np.pi * self.steps * E.DT / self.periods + self.phases).sum()
        self.air = self.draft * np.array([np.cos(angle), np.sin(angle)])
        return super().step(action)

    def _cap(self, vel):
        return super()._cap(vel + (E.DRAG * E.DT - 1) * self.air) + self.air


split.SafeEnv = DraftEnv


if __name__ == "__main__":
    m = PPO.load(sys.argv[1], device="cpu")
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    print(f"settings: DRAFT={DraftEnv.draft} PLANNER={os.environ.get('PLANNER', '')} GOVERN={DraftEnv.govern} LIDAR_RAYS={split.LIDAR_RAYS} LIDAR_RANGE={split.LIDAR_RANGE} "
          f"SIGHT_RANGE={E.SIGHT_RANGE} TIME={os.environ.get('TIME', '1')} LEAD={os.environ.get('LEAD', '0')} GAPS={os.environ.get('GAPS', '')} TOL={split.TOL} "
          f"LEVELS={os.environ.get('LEVELS', '9')} SEEDS={os.environ.get('SEEDS', 'VALID')} houses={n} brain={sys.argv[1]}", flush=True)
    for level in map(int, os.environ.get("LEVELS", "9").split(",")):
        t = time.time()
        logs = []
        for s in houses(n):
            logs.append(split.fly(m, homes.make_home(s, level)))
            l = logs[-1]
            print(f"trip seed={s} end={why(l)} steps={l['steps']}/{l['clock']} hard={l['hard']} slid={l['slid']} left={l['left']:.2f}m", flush=True)
        ends = [why(l) for l in logs]
        print(f"trips recorded {len(logs)}; miss split: " + ", ".join(f"{k} {ends.count(k)}" for k in ("landed", "hard hit", "stuck", "clock")), flush=True)
        print(f"level {level}: landed {sum(l['landed'] for l in logs)}/{len(logs)}, mean bumps {np.mean([l['bumps'] for l in logs]):.2f}, "
              f"mean steps {np.mean([l['steps'] for l in logs]):.1f}, hard hits/trip {np.mean([l['hard'] for l in logs]):.2f}, slides/trip {np.mean([l['slid'] for l in logs]):.2f}, "
              f"fastest hit {max([max(l['hits'], default=0) for l in logs]):.3f} m/s  ({time.time() - t:.0f}s)", flush=True)
