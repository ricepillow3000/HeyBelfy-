"""Flies saved brains on the exam trips in Newton, as many brains in one run as you name. python score3d.py mega-still_1 mega-still_2 --trim -0.1 --label heavy"""

import argparse
import json
import math
import time

import numpy as np

from belfy3d import HERE, Belfys, Brain

ask = argparse.ArgumentParser()
ask.add_argument("brain", nargs="+")
ask.add_argument("--label", default="still", help="names the score file")
ask.add_argument("--trips", type=int, default=1200)
ask.add_argument("--flat", action="store_true")
ask.add_argument("--trim", type=float, default=0.0)
ask.add_argument("--layers", type=float, default=0.5)
ask.add_argument("--down", type=float, default=0.0)
ask.add_argument("--air", type=float, default=0.0)
ask.add_argument("--height", type=float, default=1.4)
ask.add_argument("--body", nargs="*", default=[], help="name=value, the same for every trip")
said = ask.parse_args()

began = time.perf_counter()
many = len(said.brain)
minds = [Brain(HERE / f"p_{name}.json", said.trips) for name in said.brain]
crew = Belfys(np.tile(np.arange(said.trips), many), parts=many, flat=said.flat, air=said.air, height=said.height, **{k: float(v) for k, v in (one.split("=") for one in said.body)})
crew.set(said.trim, said.layers, said.down)
heights = []
for _ in range(500):
    crew.fly(np.concatenate([mind.think(looks) for mind, looks in zip(minds, np.split(crew.looks, many), strict=True)]))
    heights.append(crew.places()[:, 2])
heights = np.array(heights)
(HERE / "scores").mkdir(exist_ok=True)
for k, name in enumerate(said.brain):
    rooms, mine = crew.rooms[k * said.trips : (k + 1) * said.trips], heights[:, k * said.trips : (k + 1) * said.trips]
    out = vars(said) | {
        "brain": name,
        "rooms": float(rooms.mean()),
        "reach": float(1.96 * rooms.reshape(-1, 3).mean(1).std(ddof=1) / math.sqrt(said.trips // 3)),
        "none_found": int((rooms == 0).sum()),
        "level_share": float((np.abs(mine - said.height) < 0.4).mean()),
        "lost": int((~np.isfinite(mine)).any(0).sum()),
        "minutes": (time.perf_counter() - began) / 60,
        "brains": many,
    }
    (HERE / "scores" / f"{name}_{said.label}.json").write_text(json.dumps(out | {"trips_rooms": rooms.tolist()}))
    print(json.dumps(out))
