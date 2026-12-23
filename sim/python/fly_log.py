"""Fly a trained brain through a home and log every step, so a film can show what really happened.

Run: python fly_log.py --brain FILE.zip --seed S --level L --out FILE.json, or python fly_log.py --brain FILE.zip --scan
"""
import argparse
import hashlib
import json
import pathlib
from collections import deque

import numpy as np

import belfy_env as E
import gate
import homes


def fly(model, home):
    numbers = model.observation_space.shape[0]
    fits = [name for name, size in gate.LOOK.items() if numbers % size == 0]
    if len(fits) != 1:
        raise ValueError(f"this brain takes {numbers} numbers, so I can't tell which senses it learned with: {gate.LOOK}")
    senses = fits[0]
    env = E.BlankRoomEnv(n_boxes=0, held_out=True, senses=senses)
    env.reset(seed=home["seed"])
    env.room, env.boxes = np.array(home["size"]), homes.boxes(home)
    env.pos, env.goal = np.array(home["start"], dtype=float), np.array(home["nest"], dtype=float)
    env.vel, env.steps = np.zeros(2), 0
    obs = env._obs()
    stack = gate.stack_of(model, senses)
    looks = deque([np.zeros_like(obs)] * (stack - 1) + [obs], maxlen=stack)
    steps, levels, landed = [[*map(float, env.pos), float(env.heading), False]], [0], False
    while True:
        action = model.predict(np.concatenate(list(looks)), deterministic=True)[0]
        obs, _, landed, truncated, info = env.step(action)
        looks.append(obs)
        steps.append([*map(float, env.pos), float(env.heading), bool(info["wall_hit"])])
        levels.append(int(info.get("level", 0)))
        if landed or truncated:
            break
    return {"seed": home["seed"], "level": home["level"], "dt": E.DT, "size": home["size"], "steps": steps, "levels": levels,
            "landed": bool(landed), "bumps": sum(s[3] for s in steps)}


def scan(model):
    for level in range(homes.LEVELS + 1):
        logs = [fly(model, homes.make_home(seed, level)) for seed in homes.VALID]
        landed = sum(log["landed"] for log in logs)
        print(f"level {level}: landed {landed}/{len(logs)}, mean bumps {np.mean([log['bumps'] for log in logs]):.2f}, "
              f"mean steps {np.mean([len(log['steps']) - 1 for log in logs]):.1f}", flush=True)


def main():
    from stable_baselines3 import PPO
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--level", type=int)
    ap.add_argument("--out")
    ap.add_argument("--scan", action="store_true")
    args = ap.parse_args()
    brain = pathlib.Path(args.brain)
    model = PPO.load(brain, device="cpu")
    if args.scan:
        return scan(model)
    log = fly(model, homes.make_home(args.seed, args.level))
    exams = brain.with_name("exams.jsonl")
    lines = [json.loads(x) for x in exams.read_text().splitlines()] if exams.exists() else []
    log["brain"] = brain.name
    log["brain_sha256"] = hashlib.sha256(brain.read_bytes()).hexdigest()
    log["exam"] = next((x for x in lines if f"{x['lesson']}_seed{x['seed']}" == brain.stem), None)
    pathlib.Path(args.out).write_text(json.dumps(log))


if __name__ == "__main__":
    main()
