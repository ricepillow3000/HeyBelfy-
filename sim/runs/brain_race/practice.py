"""Fly today's brain and the simple pilot on the same practice homes, with one eye and with two. Trains nothing.
Run: python practice.py HOMES OUT.csv   (needs rule.py from john/true-sim in sim/runs/real_body)"""
import csv
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parents[1] / "real_body"
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

from brain import Brain
from real_body import RealBodyEnv, pool
from rule import Rule

FIRST = 12_000


def body(folder, left):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw["left_present"]["value"] = left
    path = folder / f"body_left_{left}.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def trip(home, pick, path):
    env = RealBodyEnv(homes=[home], body_path=path, air=0.05)
    obs, _ = env.reset(seed=home["seed"])
    hits, late = 0, False
    while not late:
        obs, _, _, late, info = env.step(pick(obs))
        hits += info["hard"]
    return env.floor_seen(), hits


if __name__ == "__main__":
    homes, out, begin = int(sys.argv[1]), pathlib.Path(sys.argv[2]), time.time()
    players = {"brain": Brain(HERE / "real_body_brain.json").pick, "rule": Rule().pick}
    with open(out, "w", newline="", encoding="utf-8") as f:
        write = csv.writer(f)
        write.writerow(["eyes", "level", "home", "player", "floor_m2", "hard_hits"])
        for eyes, path in (("front", body(out.parent, False)), ("both", body(out.parent, True))):
            for level in (0, 9):
                for home in pool(range(FIRST, FIRST + homes), [level]):
                    for name, pick in players.items():
                        floor, hits = trip(home, pick, path)
                        write.writerow([eyes, level, home["seed"], name, round(floor, 3), hits])
                f.flush()
                print(eyes, level, f"{time.time() - begin:.0f} s", flush=True)
