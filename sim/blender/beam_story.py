"""What the beam film has to show, worked out from one saved flight (sim/runs/real_body/trip.py) and nothing else. The maker draws it and check_beams.py looks for it. Plain Python, no Blender.

heard in the flight is what each sensor told her at every step: meters from her skin, "lost", "empty" or "off". Only a number is a hit.
The words and numbers on screen change together CHANGES times a second and all come from one saved step, so people can read them and they always agree. The beam follows every step.
COLORS holds the light of a beam at some distances, and how that light looks in a finished picture. A beam with a hit is solid. One with no hit is FAINT and fades out at the sensor's full reach. One she doesn't have yet has gaps, DASH meters apart. The soft light around the line reaches GLOW meters out.
Something is close when the number on screen is CLOSE meters or less. The line never gives a reason: a saved flight can't tell why she turned.
"""
import json
import math
import pathlib
from typing import NamedTuple

FPS, DT, CHANGES, FASTEST, CLOSE, HIGH = 30, 0.1, 5, 12, 0.9, 1.0
COLORS = (0.45, (1.0, 0.25, 0.03), (253, 216, 189)), (0.9, (1.0, 0.52, 0.10), (253, 232, 206)), (1.4, (0.30, 0.72, 0.80), (227, 237, 239)), (2.0, (0.07, 0.34, 1.0), (201, 222, 254))
PALE, FAINT, COMING, DASH, GLOW = ((0.62, 0.72, 0.86), (233, 235, 238)), 0.3, 0.6, 0.16, 0.06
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


def moments(asked, flight):
    """Flight seconds like 97.5-142.5,200-210 as saved steps. They only go forward, and no step shows twice."""
    stretches = [tuple(round(float(second) / DT) for second in part.split("-")) for part in asked.split(",")]
    edges = [step for stretch in stretches for step in stretch]
    if edges != sorted(edges) or any(first == last for first, last in stretches) or edges[-1] >= len(flight.path):
        raise SystemExit(f"{asked} has to go forward in time, and stay inside a flight of {(len(flight.path) - 1) * DT:g} seconds")
    return stretches


def pictures(stretches, speed):
    """Where in the flight every film picture is, counted in saved steps, one list for each stretch. At 3x speed every picture is exactly one saved step."""
    if not 1 <= speed <= FASTEST:
        raise SystemExit(f"the film may run 1 to {FASTEST} times as fast as the flight, not {speed}")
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


def spot_of(flight, at):
    k = min(int(at), len(flight.path) - 2)
    (x0, y0, a0), (x1, y1, a1) = flight.path[k], flight.path[k + 1]
    part = at - k
    return x0 + part * (x1 - x0), y0 + part * (y1 - y0), a0 + part * math.remainder(a1 - a0, math.tau)


def way_of(sensor, turn):
    aim = turn + math.radians(sensor.left_deg)
    return math.cos(aim), math.sin(aim), 0.0


def misdrawn(flight, at, her, turn, size, room, gaps):
    """What is wrong with the scene Blender is about to draw: where her middle is, which way she looks, how wide she is, and how far her middle and the end of every hit are from the nearest drawn thing."""
    x, y, true_turn = spot_of(flight, at)
    right = {"she isn't where the flight says": math.dist(her, (x, y, HIGH)) < 0.003 and abs(math.remainder(turn - true_turn, math.tau)) < 0.004,
             "she has the wrong size": abs(size - 2 * flight.radius) < 0.01, "her body cuts into something": room > flight.radius - 0.02, "a beam stops in empty air": all(gap <= 0.06 for gap in gaps)}
    return [wrong for wrong, fine in right.items() if not fine]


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


def glow(meters, seen=False):
    """Calm blue from far away, warm orange up close. seen gives how that light looks in a finished picture."""
    if meters is None:
        return PALE[seen]
    meters = min(max(meters, COLORS[0][0]), COLORS[-1][0])
    (a, *one), (b, *two) = next(pair for pair in zip(COLORS, COLORS[1:]) if meters <= pair[1][0])
    return tuple(x + (y - x) * (meters - a) / (b - a) for x, y in zip(one[seen], two[seen]))


def solid(sensor, step, along):
    """How solid the beam is this many meters from its start, from 0 to 1."""
    strength = FAINT * (1 - min(max(along / sensor.reach_m, 0), 1)) if hit(sensor, step) is None else 1
    return strength if sensor.works else strength * COMING * min(max(math.sin(along * math.tau / DASH) / 0.3 + 0.5, 0), 1)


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
