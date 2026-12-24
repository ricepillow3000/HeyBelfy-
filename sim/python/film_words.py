"""The line at the bottom of every film: what it is on the left, and the simulator's own clock on the right.

sim/blender/film.py draws it into a single picture. film_day.py puts it on a whole film afterwards, so new words never need new pictures.
"""
STEP = 0.1


def title(trip, kept):
    return f"Simulator, {'one saved' if kept else 'not a committed'} {'day' if 'events' in trip else 'flight'}"


def read_by(trip):
    """What read the faces people had, in the day's own words."""
    return sorted({e["data"]["eyes"]["from"] for e in trip.get("events", []) if e["what"] == "look"})


def pretend(trip):
    return ", pretend eyes" * any("NOT REAL" in said for said in read_by(trip))


def clock(seconds):
    return f"{int(seconds + 1e-6) // 60}:{int(seconds + 1e-6) % 60:02d}"


def told(trip, seconds, speed=1):
    whole = (len(trip["path"]) - 1) * STEP
    now = f"{clock(min(seconds, whole))} of {clock(whole)}"
    if seconds >= whole - 1e-6:
        return f"{now}. {'She made it to her nest' if trip['landed'] else 'She did not reach her nest'}"
    return f"{now}, simulator time" + f" at {speed:g}x" * (speed != 1)
