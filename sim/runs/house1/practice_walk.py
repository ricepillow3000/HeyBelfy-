"""Walkers on practice houses only (10000 and up, never VALID): how many walk in each house, and, with FLY=1, a trip in each.
Run: WALKERS=4 LV=10 FROM=10000 N=40 FLY=0 python practice_walk.py BRAIN.zip"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split
from stable_baselines3 import PPO

if __name__ == "__main__":
    model = PPO.load(sys.argv[1], device="cpu")
    lv, n, fly = int(os.environ.get("LV", "10")), int(os.environ.get("N", "40")), os.environ.get("FLY") == "1"
    first = max(int(os.environ.get("FROM", "10000")), 10000)
    counts = []
    for seed in range(first, first + n):
        t = time.time()
        home = split.house(seed, lv)
        made = time.time() - t
        counts.append(len(home.get("people", [])))
        line = split.trip_line(seed, split.fly(model, home)) if fly else f"house seed={seed}"
        print(f"{line} walkers={counts[-1]} speeds={[p["speed"] for p in home.get("people", [])]} made_in={made:.1f}s took={time.time() - t:.0f}s", flush=True)
    print(f"practice level {lv}: walkers per house {min(counts)} to {max(counts)}, mean {sum(counts) / len(counts):.2f} over {n} houses", flush=True)
