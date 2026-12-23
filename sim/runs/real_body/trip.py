"""Fly one trip with her real body numbers and save it for Godot, where her true-size parts fly it again (sim/godot/replay.gd).

Run: python trip.py [--seed 10201] [--out FILE.json]   (practice houses 10000 and up, writes parts_trip.json here by default)
     (parts_trip.json was flown with --sensors both)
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
lies(trip) works the speed, distances and touches out again from the saved path and boxes, and lists what doesn't match.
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
from lidar import lidar
from real_body import BODY, DT, GENTLE, MAX_M, MOVES, SLOTS, TICK, TRIP_S, RealBodyEnv, check_brain, clean, pool

BRAIN = HERE / "real_body_brain.json"
KEPT = HERE / "parts_trip.json"
LEVEL, PEOPLE, AIR = 9, 4, 0.05
BUMP = 0.01
SPEED_SLACK = 0.0016
SKIN = 2e-4
WIGGLES = [(0, 0, 0), *((x, y, h) for x in (-SKIN, SKIN) for y in (-SKIN, SKIN) for h in (-SKIN, SKIN))]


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
        true = [t if on else None for t, on in zip(_short(*self.true), self.fitted)]
        reflex = self.move != E.IDLE and self.firmware.escape > -DT
        self.rows.append({"path": _short(*self.pos, self.heading), "speed": _short(np.linalg.norm(self.vel))[0], "powers": _short(*self.firmware.power),
                          "reads": _short(*(clean(m, far) for m in read)), "hits": _short(self.touch)[0], "modes": "reflex" if reflex else MOVES[self.move],
                          "heard": [_heard(m, t, far) for m, t in zip(_short(*read), true)], "true_m": true})
        return read


def _short(*values):
    return [round(float(v), 4) for v in values]


def _heard(read, true, far):
    if true is None:
        return "off"
    if read > far:
        return "lost" if true <= far else "empty"
    return max(read, 0.0)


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


def fly(seed, plan=None, sensors_on=None, brain=BRAIN, seconds=TRIP_S):
    if seed in E.VALIDATION_SEEDS or seed in E.EXAM_SEEDS:
        raise ValueError(f"house {seed} is for judging, so no trip may use it")
    house, home = apartment(plan) if plan else (None, pool([seed], [LEVEL], PEOPLE)[0])
    env, (pilot, name) = Recorded(sensors_on, homes=[home], air=AIR), load_brain(brain)
    obs, _ = env.reset(seed=seed)
    pilot.reset()
    for _ in range(round(seconds / TICK)):
        obs, *_ = env.step(pilot.pick(pilot.observe(obs[-len(SLOTS):])))
    rows = {key: [row[key] for row in env.rows] for key in env.rows[0]}
    log = {"seed": seed, "level": 0 if plan else LEVEL, "landed": False}
    trip = ({**log, "room": home["size"], "boxes": home["boxes"], "nest": home["nest"], "real": house} if plan else
            export_replay.replay({**log, "size": home["size"], "steps": rows["path"], "people": home["people"]}))
    return {**trip, **rows, "brain": name, "radius": _short(env.radius)[0], "sensors": sensors(env.body), "sees_m": env.body["sensor_max_m"],
            "floor_seen_m2": round(env.floor_seen(), 2)}


def lies(trip):
    """What in the file can't be true, worked out from its path and boxes alone. A touch takes away the part of her speed that
    goes into the wall. Without one, her speed can only change by what her flaps and the air add in one step.
    It can't catch a made-up flight whose numbers all agree, or a noisy reading swapped for another close one."""
    steps, found = len(trip["path"]), []
    if any(len(trip[key]) != steps for key in ("speed", "powers", "reads", "hits", "modes", "heard", "true_m")):
        return ["the lists don't have one entry for every step"]

    def flag(bad, words):
        found.extend(f"step {k}: {words}" for k in np.flatnonzero(bad)[:1])

    path, speed, hits, (wide, deep), out = np.array(trip["path"], float), np.array(trip["speed"], float), np.array(trip["hits"], float), trip["room"], 99.0
    solid = np.array([*trip["boxes"], [-out, -out, 0, out], [wide, -out, out, out], [-out, -out, out, 0], [-out, deep, out, out]], float)
    at, r = path[:, None, :2], trip["radius"]
    away = at - np.clip(at, solid[:, :2], solid[:, 2:])
    gap = np.hypot(*np.moveaxis(away, 2, 0))
    flag(gap.min(1) < r - SKIN, "she is inside something solid")
    moved = np.diff(path[:, :2], axis=0, prepend=path[:1, :2]) / DT
    push = SPEED_SLACK + (BODY["thrust_m_s2"] + BODY["drag_per_m"] * (speed.max() + AIR) ** 2) * DT
    own, wrong = np.zeros(2), {}
    for k in range(steps):
        before, own = own, moved[k]
        if np.hypot(*(own - before)) <= push + SPEED_SLACK and hits[k] == 0 and abs(np.hypot(*own) - speed[k]) <= SPEED_SLACK:
            continue
        stuck = not own.any()
        near = gap[k] < r + SKIN + stuck * np.hypot(*before) * DT
        normals = away[k, near] / np.maximum(gap[k, near], SKIN)[:, None]
        for normal in normals:
            own = own - min(own @ normal, 0.0) * normal
        if not near.any() and hits[k] > 0:
            wrong.setdefault("she touches nothing here", k)
        elif abs(np.hypot(*own) - speed[k]) > SPEED_SLACK:
            wrong.setdefault("her speed isn't what the path says", k)
        elif abs(hits[k] - max(-(normals @ before), default=0.0)) > push:
            wrong.setdefault("the touch isn't what the path says", k)
        elif not near.any():
            wrong.setdefault("she changes speed with nothing there", k)
    found += [f"step {k}: {words}" for words, k in wrong.items()]

    far, room, boxes = trip["sees_m"], np.array(trip["room"], float), np.array(trip["boxes"], float)
    for i, sensor in enumerate(trip["sensors"]):
        heard, true, reads = ([row[i] for row in trip[key]] for key in ("heard", "true_m", "reads"))
        if not sensor["on"]:
            flag([h != "off" or t is not None for h, t in zip(heard, true)], f"the {sensor['name']} sensor is off, and it reads something")
            continue
        aim, reach = np.radians(sensor["left_deg"]), MAX_M + r

        def seen(k, wiggles):
            return [lidar(path[k, :2] + (x, y), path[k, 2] + aim + h, room, boxes, 1, reach)[0] * reach - r for x, y, h in wiggles]
        flag([t is None or (abs(seen(k, WIGGLES[:1])[0] - t) > SKIN and not min(near := seen(k, WIGGLES)) - 5 * SKIN <= t <= max(near) + 5 * SKIN)
              for k, t in enumerate(true)], f"the true distance in front of the {sensor['name']} sensor is another one")
        if None in true:
            continue
        flag([h != ("lost" if t <= far else "empty") if isinstance(h, str) else not (0 <= h <= far and abs(h - t) <= 6 * BODY["sensor_noise_m"])
              for h, t in zip(heard, true)], f"the {sensor['name']} sensor can't have told her that")
        flag([m <= far if isinstance(h, str) else m != h for h, m in zip(heard, reads)], f"the {sensor['name']} reads and heard don't agree")
    close = np.array([min((h for h in row if not isinstance(h, str)), default=MAX_M) < BODY["stop_mm"] / 1000 for row in trip["heard"]])
    back_off = round(BODY["escape_ms"] / 1000 / DT) + 1
    flag([mode == "reflex" and not close[max(k - back_off, 0):k].any() for k, mode in enumerate(trip["modes"])], "her firmware backs off with nothing near")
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
    args = ap.parse_args()
    flown = fly(args.seed, args.plan, args.sensors, args.brain, args.seconds)
    pathlib.Path(args.out).write_text(json.dumps(flown, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(told(flown))
    print("lies:", lies(flown) or "none")
    print("wrote", args.out)
