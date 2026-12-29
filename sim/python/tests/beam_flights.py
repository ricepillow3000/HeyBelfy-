"""Small made-up flights in the words trip.py saves, and where the real saved ones are, for the beam film tests."""
import json
import pathlib

KEPT = pathlib.Path(__file__).resolve().parents[2] / "runs" / "real_body" / "beam_film"


def sensors(left=True):
    same = {"part": "VL53L1X", "view_deg": 27, "reach_m": 3.0}
    return [{"name": "front", "on": True, "left_deg": 0, "status": "working", **same}, {"name": "left", "on": left, "left_deg": 28, "status": "planned", **same}]


def made_up(folder, steps=60, **changes):
    trip = {"path": [[1.0 + 0.01 * k, 2.0, 0.0] for k in range(steps)], "speed": [0.1] * steps, "modes": ["forward"] * steps, "heard": [[1.52, 2.0]] * steps,
            "sees_m": 3.0, "radius": 0.349, "boxes": [], "room": [9, 9], "sensors": sensors(), **changes}
    file = folder / "flight.json"
    file.write_text(json.dumps(trip))
    return file
