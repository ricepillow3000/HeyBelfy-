"""Fly one trip with her real body numbers and save it for Godot, where her true-size parts fly it again (sim/godot/replay.gd).

Run: python trip.py --out FILE.json [--seed 10201]   (practice houses 10000 and up)
     python trip.py --sensors both --replace   (parts_trip.json here is the default, and a saved trip is only written over with --replace)
     python trip.py --plan site85_10aa8e7b --sensors both --seconds 240 --brain pilot.py:Pilot --out FILE.json
     (a real apartment, both sensors on, a longer trip, and any brain class with reset(), observe(look) and pick(looks))
Watch: godot --path sim/godot -- --replay=FILE.json

The flight is score.py's judged one: real_body_brain.json, the middle body, a 0.05 m/s draft and the firmware's reflex, at
level 9 with room for 4 people. Every DT seconds it saves her spot and heading, speed, both flap powers (left, right), both
readings in meters (front, left; over sees_m means nothing seen), the speed of any touch (0 for none) and her mode: the brain's
move, or "reflex" while the firmware backs her off.
reads is for Godot. heard is what each sensor told her: meters after noise, "lost" (something was in reach and she got nothing),
"empty" (nothing in reach) or "off" (the sensor isn't there). true_m beside it is the true distance, 4.0 for 4 m or more and null for
a sensor that's off. Her firmware gets every reading, her brain every third one, starting with the first. sensors says what was on,
where it points, how wide the real one sees (the sim flies one thin line down the middle) and if we have it working or it's planned.
lies(trip) flies the saved moves again from the saved seed and lists what comes out different.
"""
import argparse
import functools
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import body
import export_replay
import homes
import numpy as np
import real_home
from brain import Brain
from real_body import DT, GENTLE, MOVES, SLOTS, SUBSTEPS, TICK, TRIP_S, RealBodyEnv, check_brain, clean, pool

BRAIN = HERE / "real_body_brain.json"
KEPT = HERE / "parts_trip.json"
LEVEL, PEOPLE, AIR = 9, 4, 0.05
BUMP = 0.01
SLACK = 2e-4
PER_STEP = {"path": "she wasn't there", "speed": "her speed isn't what the path says", "powers": "her flaps weren't at that power",
            "reads": "Godot can't have got that reading", "hits": "the touch isn't what the path says", "modes": "she did something else",
            "heard": "her sensors can't have told her that", "true_m": "the true distance is another one"}


class Recorded(RealBodyEnv):
    def __init__(self, sensors=None, **kwargs):
        super().__init__(**kwargs)
        if sensors:
            self.body["left_present"] = sensors == "both"
        self.fitted = (self.body["front_present"], self.body["left_present"])

    def reset(self, seed=None, options=None):
        self.rows, self.move, self.touch = [], E.IDLE, 0.0
        return super().reset(seed=seed, options=options)

    def step(self, action):
        self.move = int(action)
        return super().step(action)

    def _fly(self, power):
        self.touch = super()._fly(power)
        return self.touch

    def gaps(self, wobble=0.0):
        self.true = super().gaps(wobble)
        return self.true

    def _read(self):
        read, far = super()._read(), self.body["sensor_max_m"]
        true = [t if on else None for t, on in zip(self.true, self.fitted)]
        reflex = self.move != E.IDLE and self.firmware.escape > -DT
        self.rows.append({"path": _short(*self.pos, self.heading), "speed": _short(np.linalg.norm(self.vel))[0], "powers": _short(*self.firmware.power),
                          "reads": _short(*(clean(m, far) for m in read)), "hits": _short(self.touch)[0], "modes": "reflex" if reflex else MOVES[self.move],
                          "heard": [_heard(m, t, far) for m, t in zip(read, true)], "true_m": [t if t is None else _short(t)[0] for t in true]})
        return read


def _short(*values):
    return [round(float(v), 4) for v in values]


def _heard(read, true, far):
    if true is None:
        return "off"
    if read > far:
        return "lost" if true <= far else "empty"
    return _short(max(read, 0.0))[0]


def sensors(flown):
    """Her two sensors as they flew, and if today's body.json says we have each one working."""
    have = body.load()
    return [{"name": name, "part": "VL53L1X", "on": flown[f"{name}_present"], "left_deg": left, "view_deg": flown["sensor_fov_deg"], "reach_m": flown["sensor_max_m"],
             "status": "working" if have[f"{name}_present"] else "planned", "flown_as": "one thin line down the middle of its view"}
            for name, left in (("front", 0), ("left", flown["sensor2_left_deg"]))]


def load_brain(where):
    """A brain file (.json), or FILE.py:Class for any class with reset(), observe(look) and pick(looks). Gives it and its name."""
    file, _, name = str(where).rpartition(":")
    if not file.endswith(".py"):
        check_brain(where)
        return Brain(where), pathlib.Path(where).name
    spec = importlib.util.spec_from_file_location(pathlib.Path(file).stem, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)(), f"{pathlib.Path(file).name} {name}"


@functools.cache
def apartment(plan):
    house, home, _ = real_home.build(real_home.PLANS / f"{plan}.json")
    return house, {**home, "boxes": homes.boxes(home).tolist()}


def fly(seed, plan=None, sensors_on=None, brain=BRAIN, seconds=TRIP_S, moves=None):
    """moves, one a look, fly her instead of the brain."""
    if seed in E.VALIDATION_SEEDS or seed in E.EXAM_SEEDS:
        raise ValueError(f"house {seed} is for judging, so no trip may use it")
    house, home = apartment(plan) if plan else (None, pool([seed], [LEVEL], PEOPLE)[0])
    env, (pilot, name) = Recorded(sensors_on, homes=[home], air=AIR), (None, brain) if moves else load_brain(brain)
    obs, _ = env.reset(seed=seed)
    if pilot:
        pilot.reset()
    for k in range(len(moves) if moves else round(seconds / TICK)):
        obs, *_ = env.step(moves[k] if moves else pilot.pick(pilot.observe(obs[-len(SLOTS):])))
    rows = {key: [row[key] for row in env.rows] for key in env.rows[0]}
    log = {"seed": seed, "level": 0 if plan else LEVEL, "landed": False}
    trip = ({**log, "room": home["size"], "boxes": home["boxes"], "nest": home["nest"], "real": house} if plan else
            export_replay.replay({**log, "size": home["size"], "steps": rows["path"], "people": home["people"]}))
    return {**trip, **rows, "brain": name, "radius": _short(env.radius)[0], "sensors": sensors(env.body), "sees_m": env.body["sensor_max_m"],
            "floor_seen_m2": round(env.floor_seen(), 2)}


def _same(said, flown):
    if isinstance(said, list) and isinstance(flown, list):
        return len(said) == len(flown) and all(map(_same, said, flown))
    if isinstance(said, dict) and isinstance(flown, dict):
        return all(key in flown and _same(said[key], flown[key]) for key in said)
    return said == flown or type(said) is type(flown) is float and abs(said - flown) <= SLACK


def lies(trip):
    """What in the file didn't happen. It flies the saved moves again, from the saved seed in the same house, and lists what comes out different.
    So a trip from before the sim, the house or body.json changed has to be flown again. The one thing it can't check is the brain's name.
    While the reflex hides a whole look, any flapping move flies the same."""
    try:
        steps, modes = len(trip["path"]), trip["modes"]
        moves = [next((MOVES.index(mode) for mode in modes[k:k + SUBSTEPS] if mode != "reflex"), E.FORWARD) for k in range(1, len(modes), SUBSTEPS)]
        flown = json.loads(json.dumps(fly(trip["seed"], trip["real"]["name"] if "real" in trip else None,
                                          "both" if trip["sensors"][1]["on"] else "nose", trip["brain"], moves=moves)))
    except Exception as why:
        return [f"she can't fly it again: {why!r}"]
    for now, then in zip(flown["sensors"], trip["sensors"]):
        now["status"] = "planned" if then.get("status") == "planned" else now["status"]
    found = []
    for key in {**flown, **trip}:
        said, new = trip.get(key), flown.get(key)
        if key in PER_STEP and isinstance(said, list) and len(said) == len(new) == steps:
            found += [f"step {k}: {PER_STEP[key]}" for k in range(steps) if not _same(said[k], new[k])][:1]
        elif not _same(said, new):
            found.append(f"{key} isn't what this trip gives")
    return found


def told(trip):
    """What she did, in words, worked out from the saved trip alone."""
    path, hits = np.array(trip["path"])[:, :2], np.array(trip["hits"])
    real = trip.get("real")
    all_rooms = [room["rects"] for room in real["rooms"]] if real else [[room] for room in trip["rooms"]]
    inside = [next((k for k, rects in enumerate(all_rooms) for x0, y0, x1, y1 in rects if x0 <= x <= x1 and y0 <= y <= y1), None) for x, y in path]
    rooms = list(dict.fromkeys(k for k in inside if k is not None))
    share = {mode: round(100 * trip["modes"].count(mode) / len(path)) for mode in (*MOVES, "reflex")}
    return "\n".join([
        f"home {real['name'] if real else trip['seed']} level {trip['level']}, seed {trip['seed']}, {len((real or trip)['people'])} people, {(len(path) - 1) * DT:.0f} s, "
        f"brain {trip['brain']}, sensors on: {', '.join(s['name'] for s in trip['sensors'] if s['on'])}",
        f"flew {np.linalg.norm(np.diff(path, axis=0), axis=1).sum():.2f} m, ended {np.linalg.norm(path[-1] - path[0]):.2f} m from her start, "
        f"top speed {max(trip['speed']):.3f} m/s, floor seen {trip['floor_seen_m2']} m2",
        f"bumps over {BUMP} m/s {(hits > BUMP).sum()}, hardest {hits.max():.3f} m/s, hard ones (over {GENTLE} m/s) {(hits > GENTLE).sum()}, "
        f"leaning on something for {(hits > 0).sum() * DT:.0f} s",
        f"rooms she was in {rooms} of {len(all_rooms)}, " + ("she left her first room" if len(rooms) > 1 else "she never left her first room"),
        f"share of the time {share}"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=10_201)
    ap.add_argument("--out", default=str(KEPT))
    ap.add_argument("--plan")
    ap.add_argument("--sensors", choices=("nose", "both"), help="which sensors fly, or what body.json says")
    ap.add_argument("--brain", default=str(BRAIN))
    ap.add_argument("--seconds", type=float, default=TRIP_S)
    ap.add_argument("--replace", action="store_true", help="write over a trip that is already saved there")
    args = ap.parse_args()
    if pathlib.Path(args.out).exists() and not args.replace:
        ap.error(f"{args.out} is a saved trip already. Give another --out, or --replace to write over it")
    flown = fly(args.seed, args.plan, args.sensors, args.brain, args.seconds)
    with open(args.out, "w" if args.replace else "x", encoding="utf-8", newline="\n") as file:
        file.write(json.dumps(flown, separators=(",", ":")) + "\n")
    print(told(flown))
    print("lies:", lies(flown) or "none")
    print("wrote", args.out)
