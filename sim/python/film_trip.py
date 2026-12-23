"""Fly one trip with a split.py's fly() and save it as a Godot replay that also has her speed at every step.

Run: PLANNER=map GOVERN=ahead LIDAR_RAYS=36 LIDAR_RANGE=6 python film_trip.py --split DIR/sim/runs/house1/split.py --model MODEL.zip --out TRIP.json --seed 2003 --level 10
 or: ... --plan site85_10aa8e7b   (flies its starts, farthest first, and keeps the first one she lands from)
"""
import argparse
import importlib.util
import json
import pathlib
import sys

import numpy as np


def load_split(path):
    sys.path[:0] = [str(path.parents[2] / "python"), str(path.parent)]
    spec = importlib.util.spec_from_file_location("split", path)
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    return split


def record(split, model, home):
    path = []
    real_step = split.SafeEnv.step

    def step(self, action):
        out = real_step(self, action)
        path.append([float(self.pos[0]), float(self.pos[1]), float(self.heading), float(np.linalg.norm(self.vel))])
        return out

    split.SafeEnv.step = step
    try:
        log = split.fly(model, home)
    finally:
        split.SafeEnv.step = real_step
    return log, [[*home["start"], path[0][2], 0.0]] + path


def summary(split, where, log):
    hard = sum(h > split.E.GENTLE_SPEED for h in log["hits"])
    return (f"trip {where}: {'landed' if log['landed'] else 'not landed (' + split.why(log) + ')'}, steps {log['steps']}/{log['clock']}, "
            f"bumps {log['bumps']}, hard hits {hard}, fastest hit {max(log['hits'], default=0):.3f} m/s, left {log['left']:.2f} m")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--level", type=int, default=10)
    ap.add_argument("--plan")
    args = ap.parse_args()
    split = load_split(pathlib.Path(args.split).resolve())
    import export_replay
    import homes
    import real_home
    from stable_baselines3 import PPO
    model = PPO.load(args.model, device="cpu")
    if args.plan:
        house, home, _ = real_home.build(real_home.PLANS / f"{args.plan}.json")
        for start in real_home.starts(home):
            log, path = record(split, model, {**home, "start": start})
            print(summary(split, f"{args.plan} start {start}", log), flush=True)
            if log["landed"]:
                break
        trip = {"seed": home["seed"], "level": 0, "landed": log["landed"], "room": home["size"], "boxes": homes.boxes(home).tolist(),
                "nest": home["nest"], "real": {**house, "start": start}, "path": [p[:3] for p in path]}
    else:
        home = homes.make_home(args.seed, args.level)
        log, path = record(split, model, home)
        print(summary(split, f"seed {args.seed} level {args.level}", log), flush=True)
        trip = export_replay.replay({"seed": args.seed, "level": args.level, "size": home["size"], "landed": log["landed"], "steps": path})
    trip.update(brain=pathlib.Path(args.model).stem, speed=[round(p[3], 4) for p in path], lidar_rays=split.LIDAR_RAYS, lidar_range=split.LIDAR_RANGE,
                summary=summary(split, args.plan or f"seed {args.seed} level {args.level}", log))
    pathlib.Path(args.out).write_text(json.dumps(trip))
    print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()
