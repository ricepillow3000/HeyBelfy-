"""Flies a saved brain on the exam trips in Newton. python score3d.py mega-still_1 --trim -0.1 --label heavy"""

import argparse
import json
import math
import time

import numpy as np

from belfy3d import HERE, Belfys, Brain

ask = argparse.ArgumentParser()
ask.add_argument("brain")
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
crew = Belfys(np.arange(said.trips), flat=said.flat, air=said.air, height=said.height, **{k: float(v) for k, v in (one.split("=") for one in said.body)})
crew.set(said.trim, said.layers, said.down)
brain = Brain(HERE / f"p_{said.brain}.json", crew.n)
heights = []
for _ in range(500):
    crew.fly(brain.think(crew.looks))
    heights.append(crew.places()[:, 2])
rooms, heights = crew.rooms, np.array(heights)
out = vars(said) | {
    "rooms": float(rooms.mean()),
    "reach": float(1.96 * rooms.reshape(-1, 3).mean(1).std(ddof=1) / math.sqrt(crew.n // 3)),
    "none_found": int((rooms == 0).sum()),
    "level_share": float((np.abs(heights - said.height) < 0.4).mean()),
    "lost": int((~np.isfinite(heights)).any(0).sum()),
    "minutes": (time.perf_counter() - began) / 60,
}
(HERE / "scores").mkdir(exist_ok=True)
(HERE / "scores" / f"{said.brain}_{said.label}.json").write_text(json.dumps(out | {"trips_rooms": rooms.tolist()}))
print(json.dumps(out))
