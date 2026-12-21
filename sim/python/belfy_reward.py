"""Belfy's flying reward as one table, so the sim and the Raspberry Pi score a step the same way.

Five levels: GOAL +2, ON_TRACK +1, NEUTRAL 0, TRYING_WRONG -1 (she tried something wrong), DOING_WRONG -2 (she did it).
A step's reward is every row's amount added up, in the order of TABLE, which is the order the old reward used,
so the numbers stay the same to the last bit. Its level and reason come from the strongest row that paid or
charged something. When a wrong row and a right row are equally strong, the wrong one names the step, and between
two rows of the same level, the one lower in the table does.
"""
from typing import Callable, NamedTuple

GOAL, ON_TRACK, NEUTRAL, TRYING_WRONG, DOING_WRONG = 2, 1, 0, -1, -2
LANDING = 10.0
PROGRESS = 2.0
FLOOR = 0.02


class Events(NamedTuple):
    """What happened in one step that lasted dt seconds.
    progress is how many meters closer to the nest she got along the walk. It is below 0 when she flew away.
    new_floor is the square meters of floor she saw for the first time.
    closed_in is how many meters she closed on a wall or box inside the warning zone.
    nearness is how deep in that zone she is, 0 at its edge and 1 touching.
    hit means she pushed into a wall or box. hard means that push was a bump faster than a soft landing.
    repeats is how many earlier hard hits this trip were near this one.
    landed means she settled softly on the nest."""
    dt: float
    progress: float = 0.0
    new_floor: float = 0.0
    closed_in: float = 0.0
    nearness: float = 0.0
    hit: bool = False
    hard: bool = False
    repeats: int = 0
    landed: bool = False


class Knobs(NamedTuple):
    step_cost: float = 0.01
    hit_penalty: float = 1.0
    zone_k: float = 0.0


class Row(NamedTuple):
    reason: str
    level: int
    amount: Callable[[Events, Knobs], float]


TABLE = (
    Row("new_floor", ON_TRACK, lambda e, k: FLOOR * e.new_floor),
    Row("closer", ON_TRACK, lambda e, k: PROGRESS * max(e.progress, 0.0)),
    Row("flying_away", TRYING_WRONG, lambda e, k: PROGRESS * min(e.progress, 0.0)),
    Row("idle", NEUTRAL, lambda e, k: -k.step_cost),
    Row("pushing", TRYING_WRONG, lambda e, k: -k.hit_penalty if e.hit and not e.hard else 0.0),
    Row("hard_hit", DOING_WRONG, lambda e, k: -k.hit_penalty * (1 + e.repeats) if e.hit and e.hard else 0.0),
    Row("rushing", TRYING_WRONG, lambda e, k: -(k.zone_k * e.closed_in / e.dt * e.nearness)),
    Row("landed", GOAL, lambda e, k: LANDING if e.landed else 0.0),
)
IDLE_ROW = TABLE[3]


def judge(events, knobs):
    """One step's (reward, level, reason)."""
    reward, fired = 0.0, []
    for row in TABLE:
        amount = row.amount(events, knobs)
        reward += amount
        if amount and row.level:
            fired.append(row)
    top = max(reversed(fired), key=lambda row: (abs(row.level), row.level < 0), default=IDLE_ROW)
    return float(reward), top.level, top.reason
