"""Belfy's pout meter: the Python twin of ../godot/belfy_mood.gd. Keep the numbers in sync!

Ignoring her never makes her sick or sad. She just gets more tsundere, and warms back up when you say hi.
"""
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
    return "nest" if pout >= 50.0 else "you"
