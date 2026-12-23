"""Flies one brain through practice houses and names every household thing she touches or hits hard.
Run: PLANNER=map GOVERN=ahead LIDAR_RAYS=36 LIDAR_RANGE=6 python house_things.py BRAIN.zip LEVEL FIRST_SEED HOUSES OUT.jsonl"""
import json, os, sys, time
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import clock_why, split, touches
from split import E, homes
from stable_baselines3 import PPO


def watch(model, home):
    label = touches.names(home)
    new, steps, hard = Counter(), Counter(), Counter()
    real = split.SafeEnv.step

    def step(self, action):
        before = set(self.in_contact)
        out = real(self, action)
        fresh = self.in_contact - before
        new.update(label[k] for k in fresh)
        steps.update(label[k] for k in self.in_contact)
        if self.bump and self.hit_speed > E.GENTLE_SPEED:
            hard.update(label[k] for k in fresh)
        return out

    split.SafeEnv.step = step
    try:
        log, seen = clock_why.trace(model, home)
    finally:
        split.SafeEnv.step = real
    row = clock_why.explain(home, log, seen)
    where = clock_why.place(home, seen["pos"][-1])
    kinds = home.get("kinds", [])
    return {**row, "level": home["level"], "landed": log["landed"], "touches": dict(new), "touch_steps": dict(steps), "hard_things": dict(hard),
            "hard": sum(h > E.GENTLE_SPEED for h in log["hits"]), "ended_in": kinds[where] if isinstance(where, int) and where < len(kinds) else str(where),
            "ended_at": [round(float(v), 2) for v in seen["pos"][-1]], "ended_touching": sorted(set(seen_labels(label, home, seen["pos"][-1])))}


def seen_labels(label, home, pos):
    env = split.SafeEnv(held_out=True, senses="v2")
    env.room, env.boxes = np.array(home["size"], float), homes.boxes(home)
    return [label[k] for k in env._contacts(pos)]


def total(rows, key):
    return dict(sum((Counter(r[key]) for r in rows), Counter()).most_common())


def report(rows):
    ends = Counter(r["end"] for r in rows)
    landed = [r["steps"] * E.DT for r in rows if r["landed"]]
    return "\n".join((
        f"level {rows[0]['level']}: landed {sum(r['landed'] for r in rows)}/{len(rows)}, ends {dict(ends)}, touches/trip {np.mean([sum(r['touches'].values()) for r in rows]):.2f}, "
        f"touching steps/trip {np.mean([sum(r['touch_steps'].values()) for r in rows]):.1f}, hard hits {sum(r['hard'] for r in rows)}, seconds to land {np.mean(landed) if landed else 0:.0f}, "
        f"never saw nest {sum(r['first_seen'] is None for r in rows)}",
        f"touches by thing: {total(rows, 'touches')}", f"touching steps by thing: {total(rows, 'touch_steps')}", f"hard hits by thing: {total(rows, 'hard_things')}"))


if __name__ == "__main__":
    model = PPO.load(sys.argv[1], device="cpu")
    level, first, n = map(int, sys.argv[2:5])
    assert first >= homes.FIRST_TRAIN_SEED
    rows = []
    with open(sys.argv[5], "w", encoding="utf-8") as out:
        for seed in range(first, first + n):
            t = time.time()
            rows.append(watch(model, homes.make_home(seed, level)))
            out.write(json.dumps(rows[-1], default=float) + "\n")
            out.flush()
            r = rows[-1]
            print(f"{clock_why.row(r)} hard={r['hard']} touches={sum(r['touches'].values())} ended_in={r['ended_in']} ended_touching={r['ended_touching']} took={time.time() - t:.0f}s", flush=True)
    print(report(rows), flush=True)
