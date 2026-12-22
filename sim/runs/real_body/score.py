"""Score the real body brain against a random mover and always forward, all with the firmware reflex on.
Run: python score.py practice [judged|still|shaken ...] [brain.json or checkpoint.zip]   (practice houses 10200 to 10239)
     python score.py valid [judged|still|shaken ...]                                      (VALID 2000 to 2199, see PREREG.md)
Only "judged" on VALID counts for the bar. The others are printed for John to see.
The bar (PREREG.md, the 28 inch and two 28 inch lines): on each level, no hard hits at all, and at least the floor per trip that the 36 inch
brain saw on the same judged VALID houses (valid_judged.txt: 7.59 m2 on level 0, 4.30 m2 on level 9)."""
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import numpy as np
from brain import Brain
from real_body import RealBodyEnv, pool

BRAIN = HERE / "real_body_brain.json"
LEVELS = (0, 9)
FLOOR_BAR = {0: 7.59, 9: 4.30}
CONDITIONS = {"judged": ("middle body, 0.05 m/s draft", {"air": 0.05}),
              "still": ("middle body, still air", {}),
              "shaken": ("body and draft from the training ranges", {"shake": True})}


def trip(home, pick, held_out, room):
    env, rng = RealBodyEnv(homes=[home], held_out=held_out, **room), np.random.default_rng(home["seed"])
    obs, _ = env.reset(seed=home["seed"])
    hits, flaps, late = 0, 0, False
    while not late:
        move = pick(obs, rng)
        obs, _, _, late, info = env.step(move)
        hits, flaps = hits + info["hard"], flaps + (move != E.IDLE)
    return env.floor_seen(), hits, flaps / env.ticks


def load(path):
    path = pathlib.Path(path)
    if path.suffix != ".zip":
        return Brain(path)
    from real_body import export_brain
    from stable_baselines3 import PPO
    out = pathlib.Path(tempfile.mkdtemp()) / "brain.json"
    export_brain(PPO.load(path, device="cpu"), out)
    return Brain(out)


if __name__ == "__main__":
    valid = sys.argv[1] == "valid"
    seeds = range(2000, 2200) if valid else range(10_200, 10_240)
    paths = [a for a in sys.argv[2:] if a.endswith((".zip", ".json"))]
    picked = [a for a in sys.argv[2:] if a in CONDITIONS] or list(CONDITIONS)
    brain = load(BRAIN if valid or not paths else paths[0])
    players = {"brain": lambda obs, rng: brain.pick(obs), "random": lambda obs, rng: int(rng.integers(5)),
               "always_forward": lambda obs, rng: E.FORWARD}
    for key in picked:
        label, room = CONDITIONS[key]
        for level in LEVELS:
            houses = pool(seeds, [level])
            result = {}
            for name, pick in players.items():
                trips = np.array([trip(h, pick, valid, room) for h in houses])
                result[name] = trips.mean(axis=0)
                floor, hits, flaps = result[name]
                print(f"{label} L{level} {name}: {len(trips)} trips, floor seen {floor:.2f} m2 per trip, hard hits {hits:.3f} per trip, flapping {flaps:.0%} of moves", flush=True)
            floor, hits, _ = result["brain"]
            verdict = "PASS" if hits == 0 and floor >= FLOOR_BAR[level] else "FAIL"
            judged = "" if key == "judged" and valid else " (not judged)"
            print(f"{label} L{level} bar{judged}: hard hits {hits:.3f} = 0, floor {floor:.2f} >= 36 inch brain's {FLOOR_BAR[level]:.2f}: {verdict}", flush=True)
