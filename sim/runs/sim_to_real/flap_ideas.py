"""How fast would other flaps make her? Every number is worked out, none is measured (sources and results: FLIGHT.md).

A flap is a stiff board cut into strips that each feel the air they move through. It pushes like flight.py's flaps, which work in one lump.
sim/.venv/Scripts/python.exe sim/runs/sim_to_real/flap_ideas.py prints the table, then what the hanging stick of the table test should do.
"""
import math
from typing import NamedTuple

import numpy as np
from flight import AIR, BELFY, FAST_SHARE, FLAP_HZ, REAR_LAG, SWING

DT, STARTS, MOTOR_DEG_S = 0.001, 0.015, 621
SIDE, ARM_AT = np.radians([50, 130]), np.radians([90, 90])
STICK, CLIP = 0.80, 60


class Flap(NamedTuple):
    hz: float = FLAP_HZ
    fast: float = FAST_SHARE
    swing: float = math.degrees(SWING)
    long: float = 0.17
    tall: float = 0.10


TODAY = Flap()
BUILD_FIRST = TODAY._replace(long=0.20)
IDEAS = {"today's flap": TODAY,
         "flap: 15 cm tall": TODAY._replace(tall=0.15),
         "flap: 20 cm long, build this first": BUILD_FIRST,
         "flap: 25 cm long, hides sensor 2": TODAY._replace(long=0.25),
         "old push, swing 55 degrees each way": TODAY._replace(swing=55, fast=0.35),
         "old push, flap 1.8 times a second": TODAY._replace(hz=1.8, fast=0.35),
         "old push, 35% of the stroke": TODAY._replace(fast=0.35),
         "20 cm long, and push for 35%": BUILD_FIRST._replace(fast=0.35)}


def motor_share(flap):
    """How much of the motor's top speed (the maker's, at 5.2 V) the fast push asks for."""
    return 2 * flap.swing * flap.hz / flap.fast / MOTOR_DEG_S


def row(flap, speeds, at=SIDE, way=1, mass=math.inf, seconds=None):
    """Row one side's front and rear flap at each speed. Gives the times, the push of all 4 flaps and the speed at each time.
    With a mass (kilograms for all 4 flaps) the speed changes as they push. at says where each flap points, from her nose."""
    speed = np.array(speeds, float)[:, None]
    strips = STARTS + (np.arange(12) + 0.5) / 12 * flap.long
    swing, lag = math.radians(flap.swing), np.array([0, REAR_LAG])
    times, pushes, went = np.arange(0, seconds or 4 / flap.hz, DT), [], []
    for t in times:
        phase = (flap.hz * t - lag) % 1
        fast = phase < flap.fast
        place = np.where(fast, 2 * phase / flap.fast - 1, 1 - 2 * (phase - flap.fast) / (1 - flap.fast))
        turn = way * swing * flap.hz * np.where(fast, 2 / flap.fast, -2 / (1 - flap.fast))
        across = np.sin(at + way * swing * place)
        flow = strips * turn[:, None] - (speed * across)[..., None]
        press = 0.5 * AIR * BELFY["plate"] * flap.tall * flap.long / 12 * np.abs(flow) * flow
        ahead = 2 * (press.sum(-1) * across).sum(1)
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


def stick(flap, mass=0.09):
    """The table test at her normal 60% power: the steady speed of the flaps' middles, and the seconds from still to half a turn.
    mass is twice what the stick and its 2 motors feel like at the flaps, because row counts 4 flaps."""
    times, _, speeds = row(flap._replace(swing=0.6 * flap.swing), np.zeros(1), at=ARM_AT, mass=mass, seconds=CLIP)
    around = STICK / 2 + STARTS + flap.long / 2
    return speeds[times > CLIP - 5].mean(), times[np.argmax(np.cumsum(speeds) * DT > math.pi * around)]


def main():
    print(f"{'':34} {'top speed':>9} {'push at':>8} {'backing':>8} {'motor':>6}\n{'':34} {'cm/s':>9} {'0, mN':>8} {'up, mN':>8} {'speed':>6}")
    for name, flap in {**IDEAS, "today's flap at 60% power": TODAY._replace(swing=0.6 * TODAY.swing)}.items():
        print(f"{name:34} {100 * top_speed(flap):9.1f} {1000 * push(flap, 0):8.2f} {1000 * push(flap, 0, way=-1):8.2f} {motor_share(flap):6.0%}", flush=True)
    for flap in (TODAY, BUILD_FIRST):
        for mass in (0.06, 0.09, 0.12):
            speed, half_turn = stick(flap, mass)
            print(f"stick with {100 * flap.long:.0f} cm flaps, {500 * mass:.0f} g at its flaps: {100 * speed:.1f} cm/s, half a turn after {half_turn:.0f} s", flush=True)


if __name__ == "__main__":
    main()
