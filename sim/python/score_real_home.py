"""Score Belfy once in every real home: real_home.SCORE_TRIPS trips each, from starts spread out by walking distance, flown by a split.py's fly().

Run: LIDAR_RAYS=36 LIDAR_RANGE=6 GOVERN=ahead PLANNER=map python score_real_home.py --split DIR/sim/runs/house1/split.py --model MODEL.zip
"""
import argparse
import importlib.util
import pathlib
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--model", required=True)
    args = ap.parse_args()
    split_path = pathlib.Path(args.split).resolve()
    sys.path[:0] = [str(split_path.parents[2] / "python"), str(split_path.parent)]
    spec = importlib.util.spec_from_file_location("split", split_path)
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    import real_home
    from stable_baselines3 import PPO
    model = PPO.load(args.model, device="cpu")
    for plan in real_home.plans():
        t = time.time()
        _, home, _ = real_home.build(plan)
        logs = [split.fly(model, {**home, "start": s}) for s in real_home.starts(home)]
        hard = [sum(h > split.E.GENTLE_SPEED for h in log["hits"]) for log in logs]
        print(f"{plan.stem}: landed {sum(log['landed'] for log in logs)}/{len(logs)}, hard hits {sum(hard)} ({sum(hard) / len(logs):.2f}/trip), "
              f"bumps {sum(log['bumps'] for log in logs)}, mean steps {sum(log['steps'] for log in logs) / len(logs):.0f}  ({time.time() - t:.0f}s)", flush=True)
        for s, log in zip(real_home.starts(home), logs):
            print(f"  start {s}: {'landed' if log['landed'] else 'not landed'}, steps {log['steps']}, bumps {log['bumps']}, hard hits {sum(h > split.E.GENTLE_SPEED for h in log['hits'])}", flush=True)


if __name__ == "__main__":
    main()
