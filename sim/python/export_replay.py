"""Turn a fly log into the trip file Godot replays: the home's walls, its furniture and decor kept apart, the nest and her path.

Run: python export_replay.py --log FILE.json --out FILE.json, or python export_replay.py --fixture to rewrite the Godot test's house
"""
import argparse
import json
import pathlib

import numpy as np

import belfy_env as E
import homes
import people

FIXTURE = pathlib.Path(__file__).resolve().parents[1] / "godot" / "fixtures" / "replay_home.json"
FIXTURE_HOME = (2001, 9)
PEOPLE_FIXTURE = FIXTURE.with_name("replay_people.json")
PEOPLE_HOME = (2001, 10)
WALK_FIXTURE = FIXTURE.with_name("replay_walk.json")
WALK_STEPS = 200
THIN = 0.01
WALL_HEIGHT, LOW_WALL = 2.5, 0.45


def _bands(room, t):
    x0, y0, x1, y1 = room
    return [([x0 - t, y0 - t, x1 + t, y0], LOW_WALL), ([x0 - t, y1, x1 + t, y1 + t], WALL_HEIGHT), ([x0 - t, y0, x0, y1], WALL_HEIGHT), ([x1, y0, x1 + t, y1], WALL_HEIGHT)]


def shell(home):
    """The thin walls to paint as [x0, y0, x1, y1, height]: a band around every room, with the rooms, the doors and the bands already made cut out. A room's south band, the side the camera looks from, comes first and stays low."""
    bands = sorted((b for room in home["rooms"] for b in _bands(room, homes.WALL / 100)), key=lambda b: b[1] != LOW_WALL)
    made = []
    for band, height in bands:
        pieces = [[round(v, 6) for v in band]]
        for cut in home["rooms"] + home["doors"] + [m[:4] for m in made]:
            pieces = [p for piece in pieces for p in homes._minus(piece, cut)]
        made += [[*p, height] for p in pieces if min(p[2] - p[0], p[3] - p[1]) > THIN]
    return made


def replay(log):
    home = homes.make_home(log["seed"], log["level"])
    solid, at = homes.boxes(home), np.array(log["steps"], float)[:, None, :2]
    if (np.hypot(*np.moveaxis(at - np.clip(at, solid[:, :2], solid[:, 2:]), 2, 0)) < E.RADIUS - 0.01).any():
        raise ValueError("the log's path goes through a wall or a piece of today's house, so homes.py changed since: fly it again")
    crowd = {"people": log["people"]} if "people" in log else {}
    walk = {"walks": log["walks"]} if log.get("walks") else {}
    home.update(crowd)
    if list(home["size"]) != list(log["size"]):
        raise ValueError(f"the log's house is {log['size']} but homes.py now makes {home['size']}, so fly it again")
    if walk and len(walk["walks"]) != len(log["steps"]):
        raise ValueError(f"the log has {len(walk['walks'])} walker spots for {len(log['steps'])} steps, so save it again")
    if walk and any(len(w) != len(home.get("people", [])) for w in walk["walks"]):
        raise ValueError(f"the log needs {len(home.get('people', []))} walker spots at every step, one per person, so save it again")
    if walk and any(p["pose"] != "stand" for p in home["people"]):
        raise ValueError("only standing people walk, but the log has someone seated in a walking trip")
    return {"seed": log["seed"], "level": log["level"], "landed": log["landed"], "room": home["size"],
            "boxes": homes.boxes(home).tolist(), "walls": home["walls"], "rooms": home["rooms"], "doors": home["doors"],
            "shell": shell(home), "furniture": home["furniture"], "decor": home["decor"], "nest": home["nest"],
            "path": [step[:3] for step in log["steps"]], "levels": log.get("levels", [0] * len(log["steps"])), **crowd, **walk}


def fixture():
    home = homes.make_home(*FIXTURE_HOME)
    return replay({"seed": home["seed"], "level": home["level"], "size": home["size"], "landed": False, "steps": [[*home["start"], 0.0, False]]})


def people_fixture():
    home = people.add(homes.make_home(*PEOPLE_HOME), 4)
    return replay({"seed": home["seed"], "level": home["level"], "size": home["size"], "landed": False, "steps": [[*home["start"], 0.0, False]],
                   "people": home["people"]})


def walk_fixture():
    home = people.walkers(homes.make_home(*PEOPLE_HOME), 4)
    crowd = people.Crowd(home["people"], E.DT)
    walks = [crowd.where()]
    for _ in range(WALK_STEPS):
        crowd.step(np.array(home["start"]))
        walks.append(crowd.where())
    return replay({"seed": home["seed"], "level": home["level"], "size": home["size"], "landed": False, "steps": [[*home["start"], 0.0, False]] * len(walks),
                   "people": home["people"], "walks": walks})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log")
    ap.add_argument("--out")
    ap.add_argument("--fixture", action="store_true")
    args = ap.parse_args()
    if args.fixture:
        FIXTURE.write_text(json.dumps(fixture()) + "\n", encoding="utf-8", newline="\n")
        PEOPLE_FIXTURE.write_text(json.dumps(people_fixture()) + "\n", encoding="utf-8", newline="\n")
        WALK_FIXTURE.write_text(json.dumps(walk_fixture()) + "\n", encoding="utf-8", newline="\n")
        return print("wrote", FIXTURE, PEOPLE_FIXTURE, WALK_FIXTURE)
    trip = replay(json.loads(pathlib.Path(args.log).read_text()))
    pathlib.Path(args.out).write_text(json.dumps(trip))


if __name__ == "__main__":
    main()
