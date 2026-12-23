"""Small made-up flights in the words trip.py saves, and the repo's own flight, for the beam film tests."""
import json
import math
import pathlib

import beam_camera
import beam_story as story
import numpy as np

TRIP = pathlib.Path(__file__).resolve().parents[2] / "runs" / "real_body" / "parts_trip.json"


def sensors(left=True):
    same = {"part": "VL53L1X", "view_deg": 27, "reach_m": 3.0}
    return [{"name": "front", "on": True, "left_deg": 0, "status": "working", **same}, {"name": "left", "on": left, "left_deg": 28, "status": "planned", **same}]


def made_up(folder, steps=60, **changes):
    trip = {"path": [[1.0 + 0.01 * k, 2.0, 0.0] for k in range(steps)], "speed": [0.1] * steps, "modes": ["forward"] * steps, "heard": [[1.52, 2.0]] * steps,
            "sees_m": 3.0, "radius": 0.349, "boxes": [], "room": [9, 9], "sensors": sensors(), **changes}
    file = folder / "flight.json"
    file.write_text(json.dumps(trip))
    return file


def repo_flight(folder):
    """The repo's own practice house flight. One saved before trip.py told lost and empty apart gets the new words here."""
    trip = json.loads(TRIP.read_text(encoding="utf-8"))
    trip.setdefault("heard", [[m if m <= trip["sees_m"] else "empty" for m in read] for read in trip["reads"]])
    trip.setdefault("sensors", sensors())
    trip.setdefault("radius", 0.3487)
    file = folder / "repo_flight.json"
    file.write_text(json.dumps(trip))
    return story.load(file)


def project(view, point, aspect):
    """Where a point lands in the picture, across and down from 0 to 1."""
    ahead, right, up = beam_camera.basis(np.array(view.aim))
    off = point - np.array(view.eye)
    far = off @ ahead
    return 0.5 + off @ right / far * view.lens / beam_camera.SENSOR, 0.5 + (beam_camera.shift(aspect) - off @ up / far * view.lens / beam_camera.SENSOR) * aspect


def scene_of(flight, stretches, speed, box=(0.4, 0.3, 0.6, 0.5)):
    """What a Blender that tells the truth would say it drew, for tests without Blender."""
    said = []
    for at in (at for stretch in story.pictures(stretches, speed) for at in stretch):
        (x, y, turn), step = beam_camera.spot_of(flight, at), story.step_of(at)
        beams = []
        for sensor in (s for s in flight.sensors if s.on):
            read, aim = story.hit(sensor, step), turn + math.radians(sensor.left_deg)
            way = math.cos(aim), math.sin(aim)
            tip, end = ([x + far * way[0], y + far * way[1], beam_camera.HIGH] for far in (flight.radius, flight.radius + (sensor.reach_m if read is None else read)))
            beams.append({"name": sensor.name, "from": tip, "to": end, "thick_m": 0.12, "gap_m": 0.01 if read is not None else None, "on": "Wall1" if read is not None else None, "hit": read is not None, "dashed": not sensor.works, "color": list(story.glow(read) if read is not None else (0.6, 0.7, 0.9)),
                          "strength": 0.7 if read is not None else 0.3000001, "end_light": end if read is not None and sensor.works else None})
        said.append({"picture": len(said), "at": at, "her": [x, y, beam_camera.HIGH, turn], "her_size_m": 2 * flight.radius, "room_m": 0.6, "beams": beams, "her_box": list(box)})
    return said
