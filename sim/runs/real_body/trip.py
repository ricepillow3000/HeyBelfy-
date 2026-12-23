"""Fly one trip with her real body numbers and save it for Godot, where her true-size parts fly it again (sim/godot/replay.gd).

Run: python trip.py [--seed 10201] [--out FILE.json]   (practice houses 10000 and up, writes parts_trip.json here by default)
Watch: godot --path sim/godot -- --replay=FILE.json

The flight is score.py's judged one: real_body_brain.json, the middle body, a 0.05 m/s draft and the firmware's reflex, at
level 9 with room for 4 people. Every DT seconds it saves her spot and heading, speed, both flap powers (left, right), both
readings in meters (front, left; over sees_m means nothing seen), the speed of any touch (0 for none) and her mode: the brain's
move, or "reflex" while the firmware backs her off.
"""
import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import export_replay
import numpy as np
from brain import Brain
from real_body import DT, GENTLE, MOVES, RealBodyEnv, clean, pool

BRAIN = HERE / "real_body_brain.json"
KEPT = HERE / "parts_trip.json"
LEVEL, PEOPLE, AIR = 9, 4, 0.05
BUMP = 0.01


class Recorded(RealBodyEnv):
    def reset(self, seed=None, options=None):
        self.rows, self.move, self.touch = [], E.IDLE, 0.0
        return super().reset(seed=seed, options=options)

    def step(self, action):
        self.move = int(action)
        return super().step(action)

    def _fly(self, power):
        self.touch = super()._fly(power)
        return self.touch

    def _read(self):
        read, far = super()._read(), self.body["sensor_max_m"]
        reflex = self.move != E.IDLE and self.firmware.escape > -DT
        self.rows.append({"path": _short(*self.pos, self.heading), "speed": _short(np.linalg.norm(self.vel))[0], "powers": _short(*self.firmware.power),
                          "reads": _short(*(clean(m, far) for m in read)), "hits": _short(self.touch)[0], "modes": "reflex" if reflex else MOVES[self.move]})
        return read


def _short(*values):
    return [round(float(v), 4) for v in values]


def fly(seed):
    home = pool([seed], [LEVEL], PEOPLE)[0]
    env, brain, late = Recorded(homes=[home], air=AIR), Brain(BRAIN), False
    obs, _ = env.reset(seed=seed)
    while not late:
        obs, _, _, late, _ = env.step(brain.pick(obs))
    rows = {key: [row[key] for row in env.rows] for key in env.rows[0]}
    trip = export_replay.replay({"seed": seed, "level": LEVEL, "size": home["size"], "landed": False, "steps": rows["path"], "people": home["people"]})
    return {**trip, **rows, "sees_m": env.body["sensor_max_m"], "floor_seen_m2": round(env.floor_seen(), 2)}


def told(trip):
    """What she did, in words, worked out from the saved trip alone."""
    path, hits = np.array(trip["path"])[:, :2], np.array(trip["hits"])
    inside = [next((k for k, (x0, y0, x1, y1) in enumerate(trip["rooms"]) if x0 <= x <= x1 and y0 <= y <= y1), None) for x, y in path]
    rooms = list(dict.fromkeys(k for k in inside if k is not None))
    share = {mode: round(100 * trip["modes"].count(mode) / len(path)) for mode in (*MOVES, "reflex")}
    return "\n".join([
        f"home {trip['seed']} level {trip['level']}, {len(trip['people'])} people, {(len(path) - 1) * DT:.0f} s",
        f"flew {np.linalg.norm(np.diff(path, axis=0), axis=1).sum():.2f} m, ended {np.linalg.norm(path[-1] - path[0]):.2f} m from her start, "
        f"top speed {max(trip['speed']):.3f} m/s, floor seen {trip['floor_seen_m2']} m2",
        f"bumps over {BUMP} m/s {(hits > BUMP).sum()}, hardest {hits.max():.3f} m/s, hard ones (over {GENTLE} m/s) {(hits > GENTLE).sum()}, "
        f"leaning on something for {(hits > 0).sum() * DT:.0f} s",
        f"rooms she was in {rooms} of {len(trip['rooms'])}, " + ("she left her first room" if len(rooms) > 1 else "she never left her first room"),
        f"share of the time {share}"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=10_201)
    ap.add_argument("--out", default=str(KEPT))
    args = ap.parse_args()
    flown = fly(args.seed)
    pathlib.Path(args.out).write_text(json.dumps(flown, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(told(flown))
    print("wrote", args.out)
