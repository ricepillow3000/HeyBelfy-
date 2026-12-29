"""Score the real body brain against a random mover and always forward, all with the firmware reflex on.
Run: python score.py practice [judged|still|shaken ...] [brain.json or checkpoint.zip]   (practice houses 10200 to 10239)
     python score.py valid [judged|still|shaken ...]                                      (VALID 2000 to 2199, see PREREG.md)
     PEOPLE=4 LEVELS=9,10 python score.py valid judged                                     (people in the houses, see PREREG.md)
     BODY=copy_of_body.json python score.py practice judged                                (flies that body instead of body.json)
Only "judged" on VALID counts for the bar. The others are printed for John to see.
The bar (PREREG.md, the 28 inch, two 28 inch and one 36 inch lines): on each level, no hard hits at all, and at least the floor per trip that the 36 inch
brain saw on the same judged VALID houses (valid_judged.txt: 7.59 m2 on level 0, 4.30 m2 on level 9).
With PEOPLE set, the people line's bar instead: hard hits per trip <= 0.1 and floor >= 1.5 x random's."""
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import numpy as np
from brain import Brain
from real_body import RealBodyEnv, check_brain, pool

BRAIN = HERE / "real_body_brain.json"
LEVELS = tuple(int(v) for v in os.environ.get("LEVELS", "0,9").split(","))
CROWD = int(os.environ.get("PEOPLE", "0"))
BODY = os.environ.get("BODY")
MARGIN = 1.5
MAX_HITS = 0.1
FLOOR_BAR = {0: 7.59, 9: 4.30}
CONDITIONS = {"judged": ("middle body, 0.05 m/s draft", {"air": 0.05}),
              "still": ("middle body, still air", {}),
              "shaken": ("body and draft from the training ranges", {"shake": True})}


def trip(home, pick, held_out, room):
    env, rng = RealBodyEnv(homes=[home], held_out=held_out, body_path=BODY, **room), np.random.default_rng(home["seed"])
    obs, _ = env.reset(seed=home["seed"])
    hits, flaps, late = 0, 0, False
    while not late:
        move = pick(obs, rng)
        obs, _, _, late, info = env.step(move)
        hits, flaps = hits + info["hard"], flaps + (move != E.IDLE)
    return env.floor_seen(), hits, flaps / env.ticks


def asked(args, levels, crowd):
    """Is this the judging run, which conditions and which brain files. A word or level it doesn't know stops it before any flying."""
    paths = [a for a in args[1:] if a.endswith((".zip", ".json"))]
    wrong = [a for a in args[1:] if a not in CONDITIONS and a not in paths]
    if not args or args[0] not in ("practice", "valid") or wrong:
        raise SystemExit(f"{' '.join(wrong or args[:1]) or 'nothing'}? Say practice or valid, then any of {', '.join(CONDITIONS)} and a brain file")
    no_bar = [] if crowd else [level for level in levels if level not in FLOOR_BAR]
    if no_bar:
        raise SystemExit(f"no floor bar for level {', '.join(map(str, no_bar))} without PEOPLE, only for {', '.join(map(str, FLOOR_BAR))}")
    return args[0] == "valid", [a for a in args[1:] if a in CONDITIONS] or list(CONDITIONS), paths


def load(path):
    path = pathlib.Path(path)
    if path.suffix != ".zip":
        check_brain(path)
        return Brain(path)
    from real_body import export_brain
    from stable_baselines3 import PPO
    out = pathlib.Path(tempfile.mkdtemp()) / "brain.json"
    export_brain(PPO.load(path, device="cpu"), out)
    return Brain(out)


if __name__ == "__main__":
    valid, picked, paths = asked(sys.argv[1:], LEVELS, CROWD)
    seeds = range(2000, 2200) if valid else range(10_200, 10_240)
    brain = load(BRAIN if valid or not paths else paths[0])
    players = {"brain": lambda obs, rng: brain.pick(obs), "random": lambda obs, rng: int(rng.integers(5)),
               "always_forward": lambda obs, rng: E.FORWARD}
    print(f"settings: {sys.argv[1]} {' '.join(picked)} PEOPLE={CROWD} LEVELS={','.join(map(str, LEVELS))} BODY={BODY or 'body.json'} brain={BRAIN if valid or not paths else paths[0]}", flush=True)
    for key in picked:
        label, room = CONDITIONS[key]
        for level in LEVELS:
            houses = pool(seeds, [level], CROWD)
            if CROWD:
                crowd = [len(h["people"]) for h in houses]
                print(f"{label} L{level} people: {np.mean(crowd):.2f} per house ({min(crowd)} to {max(crowd)})", flush=True)
            result = {}
            for name, pick in players.items():
                trips = np.array([trip(h, pick, valid, room) for h in houses])
                result[name] = trips.mean(axis=0)
                floor, hits, flaps = result[name]
                print(f"{label} L{level} {name}: {len(trips)} trips, floor seen {floor:.2f} m2 per trip, hard hits {hits:.3f} per trip, flapping {flaps:.0%} of moves", flush=True)
            floor, hits, _ = result["brain"]
            judged = "" if key == "judged" and valid else " (not judged)"
            if CROWD:
                need = MARGIN * result["random"][0]
                verdict = "PASS" if hits <= MAX_HITS and floor >= need else "FAIL"
                print(f"{label} L{level} bar{judged}: hard hits {hits:.3f} <= {MAX_HITS}, floor {floor:.2f} >= {MARGIN} x random {result['random'][0]:.2f} = {need:.2f}: {verdict}", flush=True)
            else:
                verdict = "PASS" if hits == 0 and floor >= FLOOR_BAR[level] else "FAIL"
                print(f"{label} L{level} bar{judged}: hard hits {hits:.3f} = 0, floor {floor:.2f} >= 36 inch brain's {FLOOR_BAR[level]:.2f}: {verdict}", flush=True)
