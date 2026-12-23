"""What the beam film may show, worked out from one saved flight (sim/runs/real_body/trip.py) and nothing else. Plain Python, no Blender.

heard in the flight is what each sensor told her at every step: meters from her skin, "lost", "empty" or "off". Only a number is a hit.
The words and numbers on screen change together CHANGES times a second and all come from one saved step, so people can read them and they always agree. The beam follows every step.
Something is close when the number on screen is CLOSE meters or less. The line never gives a reason: a saved flight can't tell why she turned.
"""
import json
import math
import pathlib
from typing import NamedTuple

FPS, DT, CHANGES, FASTEST, CLOSE = 30, 0.1, 5, 12, 0.9
COLORS = (0.45, (1.0, 0.25, 0.03)), (0.9, (1.0, 0.52, 0.10)), (1.4, (0.30, 0.72, 0.80)), (2.0, (0.07, 0.34, 1.0))
NOT_YET = "The real Belfy hasn't flown yet."


class Sensor(NamedTuple):
    name: str
    left_deg: float
    reach_m: float
    works: bool
    on: bool
    heard: list


class Flight(NamedTuple):
    path: list
    speed: list
    modes: list
    radius: float
    sensors: list
    home: dict


def load(file):
    trip = json.loads(pathlib.Path(file).read_text(encoding="utf-8"))
    try:
        sensors = [Sensor(s["name"], s["left_deg"], s["reach_m"], s["status"] == "working", s["on"], [step[k] for step in trip["heard"]]) for k, s in enumerate(trip["sensors"])]
        return Flight(trip["path"], trip["speed"], trip["modes"], trip["radius"], sensors, trip)
    except KeyError as e:
        raise SystemExit(f"{file} has no {e}. Fly it again with sim/runs/real_body/trip.py") from e


def hit(sensor, step):
    """How far away something is, or None when nothing came back."""
    heard = sensor.heard[step]
    return None if isinstance(heard, str) else heard


def moments(asked):
    """Flight seconds like 97.5-142.5,200-210 as saved steps."""
    return [tuple(round(float(second) / DT) for second in part.split("-")) for part in asked.split(",")]


def pictures(stretches, speed):
    """Where in the flight every film picture is, counted in saved steps, one list for each stretch. At 3x speed every picture is exactly one saved step."""
    each = speed / (FPS * DT)
    return [[first + k * each for k in range(math.ceil((last - first) / each - 1e-6))] for first, last in stretches]


def pace(flight, stretches):
    """The lowest speed-up where anyone sees her move: her nose goes a quarter of her own width in the first 2 seconds of film in every stretch."""
    nose = [(x + flight.radius * math.cos(turn), y + flight.radius * math.sin(turn)) for x, y, turn in flight.path]

    def seen(speed):
        return all(math.dist(nose[first], nose[min(first + round(2 * speed / DT), last)]) >= flight.radius / 2 for first, last in stretches)
    return next(filter(seen, range(1, FASTEST)), FASTEST)


def step_of(at):
    return int(at + 1e-6)


def held(stretches, speed):
    """The moment behind the words and numbers of every film picture."""
    return [stretch[i - i % (FPS // CHANGES)] for stretch in pictures(stretches, speed) for i in range(len(stretch))]


def doing(flight, step):
    if flight.modes[step] == "reflex":
        return "Backing off"
    if flight.sensors[0].heard[step] == "lost":
        return "No reading"
    nose, *others = [round(m, 1) <= CLOSE if (m := hit(s, step)) is not None else False for s in flight.sensors]
    return "Something close" if nose else "Something on her left" if any(others) else "Clear ahead"


def words(flight, at):
    step, nose = step_of(at), flight.sensors[0]
    ahead = hit(nose, step)
    return {"speed": f"{100 * flight.speed[step]:.1f}", "ahead": f"{ahead:.1f} m" if ahead is not None else f"{nose.reach_m:g} m+" if nose.heard[step] == "empty" else "lost", "doing": doing(flight, step)}


def glow(meters):
    """Calm blue from far away, warm orange up close."""
    if meters <= COLORS[0][0]:
        return COLORS[0][1]
    for (a, one), (b, two) in zip(COLORS, COLORS[1:]):
        if meters <= b:
            return tuple(x + (y - x) * (meters - a) / (b - a) for x, y in zip(one, two))
    return COLORS[-1][1]


def steady(speed):
    return f"Simulator, {speed:g}x speed"


def legend(flight):
    return [(True, "Distance sensor", "She has it now") if sensor.works else (False, "Second sensor", "Coming next") for sensor in flight.sensors]


def ending(table):
    """The end card, counted from every flight in the table (sim/runs/real_body/beam_film.py)."""
    flown = [row for setting in json.loads(pathlib.Path(table).read_text(encoding="utf-8")).values() if isinstance(setting, dict) for row in setting["rows"]]
    if not flown:
        raise SystemExit(f"{table} has no flights in it")
    bumped = sum(row["soft_touches"] > 0 for row in flown)
    return [(str(len(flown)), "simulated flight" + "s" * (len(flown) > 1)), ("All" if bumped == len(flown) > 1 else str(bumped), "had soft bumps"), (str(sum(row["hard_hits"] > 0 for row in flown)), "had a hard hit"), ("", NOT_YET)]
