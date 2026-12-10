"""Belfy's pout meter: the Python twin of ../godot/belfy_mood.gd. Keep the numbers in sync!

Ignoring her never makes her sick or sad. She just gets more tsundere, and warms back up when you say hi.
"""
import json
import math

POUT_PER_DAY = 12.0
POUT_MAX = 100.0
FORGIVE_START = 15.0
FORGIVE_STEP = 2.0
FORGIVE_MAX = 40.0
CAME_BACK_DAYS = 1.0

MOODS = ((80.0, "max tsundere"), (50.0, "very tsundere"), (20.0, "a little tsundere"), (0.0, "cheerful"))


def pout_after(pout, days_away):
    return min(POUT_MAX, pout + POUT_PER_DAY * max(0.0, days_away))


def say_hi(pout, forgive, days_away):
    if days_away >= CAME_BACK_DAYS:
        forgive = min(FORGIVE_MAX, forgive + FORGIVE_STEP)
    return max(0.0, pout_after(pout, days_away) - forgive), forgive


def mood_name(pout):
    return next(name for floor, name in MOODS if pout >= floor)


def target_for(vibe, pout):
    if vibe in ("tired", "frustrated"):
        return "you"
    if vibe == "focused":
        return "desk"
    return "nest" if 50.0 <= pout < 80.0 else "you"


def turn_away(pout):
    """How far (radians) she turns her face away: a peek at a little tsundere, more at very, none at max (she comes over)."""
    if 20.0 <= pout < 50.0:
        return 0.3
    if 50.0 <= pout < 80.0:
        return 0.6
    return 0.0


DAY = 86400.0


def days_between(then, now):
    return max(0.0, (now - then) / DAY)


def _number(data, key):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(key)
    return float(value)


def load_state(text, now):
    """Read the save file text. Anything missing or broken means a fresh, cheerful start."""
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("not an object")
        pout, forgive, last_hi = (_number(data, k) for k in ("pout", "forgive", "last_hi"))
    except (TypeError, ValueError, OverflowError, RecursionError):
        return {"pout": 0.0, "forgive": FORGIVE_START, "last_hi": now}
    return {
        "pout": min(POUT_MAX, max(0.0, pout)),
        "forgive": min(FORGIVE_MAX, max(FORGIVE_START, forgive)),
        "last_hi": min(now, last_hi),
    }
