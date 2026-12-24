"""How fast would other flaps make her? Every number is worked out, none is measured (sources and results: FLIGHT.md).

A flap is cut into strips that each feel the air they move through. A folding flap is a row of film panes. Each pane swings on a rod like a
door, rests on the next rod during the push and trails behind on the way back. The film's weight and the air it drags along slow a pane down.
python flap_ideas.py prints the table. A stiff flap here pushes like flight.py's, which was written first and works in one lump.
"""
import math
from typing import NamedTuple

import numpy as np
from flight import AIR, BELFY

DT, STARTS, MOTOR_DEG_S = 0.001, 0.015, 621
FILM_KG_M2, OPENS = 0.027, 100
SIDE, ARM_AT = np.radians([50, 130]), np.radians([90, 90])


class Flap(NamedTuple):
    hz: float = 1.2
    fast: float = 0.35
    swing: float = 40
    long: float = 0.17
    tall: float = 0.10
    panes: int = 0
    opens: float = OPENS


TODAY = Flap()
BUILD_FIRST = TODAY._replace(long=0.20)


def motor_share(flap):
    """How much of the motor's top speed (the maker's, at 5.2 V) the fast push asks for."""
    return 2 * flap.swing * flap.hz / flap.fast / MOTOR_DEG_S


def row(flap, speeds, at=SIDE, way=1, mass=math.inf, seconds=None):
    """Row one side's front and rear flap at each speed. Gives the times, the push of all 4 flaps and the speed at each time.
    With a mass (kilograms for all 4 flaps) the speed changes as they push. at says where each flap points, from her nose."""
    seconds = seconds or 4 / flap.hz
    speed = np.array(speeds, float)[:, None]
    count = max(flap.panes, 1)
    wide = flap.long / count
    hinge = STARTS + wide * np.arange(count)
    parts = (np.arange(12) + 0.5) / 12 * wide
    sheet = FILM_KG_M2 * flap.tall
    heft = sheet * wide**3 / 3 + 9 / 128 * math.pi * AIR * wide**4 * flap.tall
    tug = (sheet * wide + math.pi / 4 * AIR * wide**2 * flap.tall) * wide / 2
    swing, lag = math.radians(flap.swing), np.array([0, 0.25])
    fold, rate = np.zeros((2, len(speed), 2, count))
    times, pushes, went, before = np.arange(0, seconds, DT), [], [], None
    for t in times:
        phase = (flap.hz * t - lag) % 1
        fast = phase < flap.fast
        place = np.where(fast, 2 * phase / flap.fast - 1, 1 - 2 * (phase - flap.fast) / (1 - flap.fast))
        turn = way * swing * flap.hz * np.where(fast, 2 / flap.fast, -2 / (1 - flap.fast))
        angle, turn = (at + way * swing * place)[None, :, None], turn[None, :, None]
        speeding = 0 * turn if before is None else np.clip((turn - before) / DT, -400, 400)
        before = turn if before is None else before + speeding * DT
        face = angle + fold
        across = hinge * before * np.cos(fold) - speed[..., None] * np.sin(face)
        flow = across[..., None] + parts * (before + rate)[..., None]
        press = -0.5 * AIR * BELFY["plate"] * flap.tall * wide / 12 * np.abs(flow) * flow
        if flap.panes:
            faster = ((press * parts).sum(-1) - tug * hinge * (speeding * np.cos(fold) + before**2 * np.sin(fold))) / heft - speeding
            rate = rate + DT * faster
            fold = fold + DT * rate
            stop = (fold <= 0) | (fold >= math.radians(flap.opens))
            fold, rate = np.clip(fold, 0, math.radians(flap.opens)), np.where(stop, 0, rate)
        ahead = 2 * (-press.sum(-1) * np.sin(face)).sum((1, 2))
        speed = speed + DT * ahead[:, None] / mass
        pushes.append(ahead)
        went.append(speed[:, 0])
    return times, np.array(pushes), np.array(went)


def push(flap, speed, way=1, at=SIDE):
    """The average push of 4 flaps at a steady speed, in newtons. way=-1 is the chip's stroke for backing up."""
    times, pushes, _ = row(flap, np.atleast_1d(speed), at, way)
    settled = pushes[times >= 2 / flap.hz].mean(0)
    return settled if np.ndim(speed) else settled[0]


def top_speed(flap):
    """Where the push has faded to her drag, Georgia Tech's fit for a blimp her size."""
    speeds = np.linspace(0, 0.4, 41)
    spare = push(flap, speeds) - BELFY["drag"][0] * speeds
    k = np.argmax(spare < 0)
    return speeds[k - 1] + 0.01 * spare[k - 1] / (spare[k - 1] - spare[k])


IDEAS = {"today's flap": TODAY,
         "chip: flap 1.8 times a second": TODAY._replace(hz=1.8),
         "chip: push for 25% of the stroke": TODAY._replace(fast=0.25),
         "chip: both, at 1.4 a second": TODAY._replace(hz=1.4, fast=0.25),
         "chip: swing 55 degrees each way": TODAY._replace(swing=55),
         "flap: 15 cm tall": TODAY._replace(tall=0.15),
         "flap: 20 cm long, build this first": BUILD_FIRST,
         "flap: 25 cm long, hides sensor 2": TODAY._replace(long=0.25),
         "flap: 1 folding pane": TODAY._replace(panes=1),
         "flap: 2 folding panes": TODAY._replace(panes=2),
         "flap: 3 folding panes": TODAY._replace(panes=3),
         "flap: 4 folding panes": TODAY._replace(panes=4),
         "20 cm long, and push for 25%": BUILD_FIRST._replace(fast=0.25),
         "20 cm long, 3 panes": BUILD_FIRST._replace(panes=3),
         "3 panes, and an even stroke": TODAY._replace(panes=3, fast=0.5),
         "3 panes, 1.8 a second": TODAY._replace(panes=3, hz=1.8)}


def main():
    print(f"{'':34} {'top speed':>9} {'push at':>8} {'ends at':>8} {'backing':>8} {'motor':>6}\n{'':34} {'cm/s':>9} {'0, mN':>8} {'cm/s':>8} {'up, mN':>8} {'speed':>6}")
    for name, flap in IDEAS.items():
        speeds = np.linspace(0, 0.4, 41)
        ends = speeds[np.argmax(push(flap, speeds) < 0)]
        print(f"{name:34} {100 * top_speed(flap):9.1f} {1000 * push(flap, 0):8.2f} {100 * ends:8.0f} {1000 * push(flap, 0, way=-1):8.2f} {motor_share(flap):6.0%}", flush=True)


if __name__ == "__main__":
    main()
