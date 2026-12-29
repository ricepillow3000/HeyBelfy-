"""How often a bad sensor reading makes Belfy back away from nothing, over the same practice houses each time.

Her own laptop loop (sim_brain.py's Pilot, 0.3 s a look) flies each house for 180 s in the pretend Pico's test time, so
nothing waits for a real clock. Wi-Fi delay and lost messages come from body.json, counted in that same test time.

--code pretend is pretend_pico.py. --code ino is the real belfy_pico.ino built with wasm_pico.py, in a scratch copy.
--code fixed is that scratch copy with two-in-a-row.patch on top. The scratch copy's random() really picks a side.

Every 0.1 s it asks /status. Awake is any mode but idle. "backing" is the % of her awake looks that say escaping, and
"backing, nothing near" is the % that say it when no good reading was under STOP_MM in the last 1.3 s. A touch is any balloon contact after 1 s without one. A hard hit is over 0.06 m/s.

Run: python measure.py --code pretend --rates 0 0.001 0.01 --houses 20
"""
import argparse
import contextlib
import json
import math
import os
import pathlib
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from urllib.parse import parse_qsl, urlsplit

HERE = pathlib.Path(__file__).resolve().parent
REAL_BODY = HERE.parents[1]
LAPTOP = REAL_BODY.parents[2] / "hardware" / "prototype-1" / "laptop"
sys.path[:0] = [str(REAL_BODY), str(LAPTOP)]

import numpy as np
import sim_brain
import wasm_pico
from pretend_pico import CLIPPED, ESCAPE_MS, STOP_MM, VALID, Pico, World, settings
from real_body import GENTLE, TRIP_S, RealBodyEnv, pool

FITTED = dict.fromkeys(("front_present", "left_present", "flap_motors_present", "balloons_present"), True)
COLUMNS = ("awake %", "backing", "backing, nothing near", "touches", "touches going backward", "hard hits", "floor m2", "bad readings")


class Env(RealBodyEnv):
    def _fly(self, power):
        going = self.vel @ [np.cos(self.heading), np.sin(self.heading)]
        speed = super()._fly(power)
        self.bumps.append((speed, going < 0))
        return speed


class Eyes(World):
    def reading(self, i):
        mm, status = super().reading(i)
        self.bad += status not in (0, 1, 2, 3, 4, 6, 7, 10)
        self.close |= status in (VALID, CLIPPED) and mm < STOP_MM
        return mm, status


class Pretend:
    def __init__(self, world, mess, rng):
        self.ms = 530
        self.pico = Pico(lambda: self.ms, world, rng, mess)

    def step(self):
        self.pico.loop()
        self.ms += 10

    def answer(self, path, args):
        return self.pico.answer(path, args)[2]


class RealCode:
    def __init__(self, wasm, world):
        self.firmware, self.world = wasm_pico.Firmware(wasm), world
        self.ms = self.woke = self.firmware.woke

    def step(self):
        if (self.ms - self.woke) % 40 == 0:
            for i in (0, 1):
                self.firmware.see(i, *self.world.reading(i))
        self.ms += 10
        self.firmware.until(self.ms)
        if (self.ms - self.woke) % 100 == 0:
            look = json.loads(self.answer("/status", {}))
            power = look["power_left"], look["power_right"]
            self.world.fly(100, power if max(map(abs, power)) >= 0.02 else (0.0, 0.0))

    def answer(self, path, args):
        return self.firmware.ask(path, args)["body"]


class Flight(sim_brain.Body):
    def __init__(self, code, world, rng):
        super().__init__("test time")
        self.code, self.world, self.rng = code, world, rng
        self.start = self.at = self.due = code.ms
        self.near_at, self.looks, self.pilot = -math.inf, [], None

    def fly_to(self, at):
        self.at = max(self.at, at)
        while self.code.ms < self.at:
            self.world.close = False
            self.code.step()
            if self.world.close:
                self.near_at = self.code.ms
            if (self.code.ms - self.start) % 100 == 0:
                look = json.loads(self.code.answer("/status", {}))
                self.looks.append((look["mode"], look["escaping"], self.code.ms - self.near_at > ESCAPE_MS + 100))
        if self.at - self.start >= TRIP_S * 1000:
            self.pilot.closing.set()

    def poll(self):
        self.fly_to(self.due)
        self.due = self.at + self.tick_ms
        super().poll()

    def _get(self, path, still_wanted=lambda: True):
        half = self.world.mess["wifi_delay_ms"] / 2
        lost = self.rng.random() < self.world.mess["wifi_loss_rate"]
        self.fly_to(self.at + half)
        if lost:
            raise ConnectionError("lost")
        url = urlsplit(path)
        text = self.code.answer(url.path, dict(parse_qsl(url.query)))
        self.fly_to(self.at + half)
        return text


def trip(house, level, mess, wasm, brain):
    env = Env(homes=pool([house], [level]), air=mess["draft_m_s"])
    env.bumps = []
    env.reset(seed=house)
    rng = np.random.default_rng(house)
    world = Eyes(env, mess, rng)
    world.bad, world.close = 0, False
    code = RealCode(wasm, world) if wasm else Pretend(world, mess, rng)
    flight = Flight(code, world, np.random.default_rng([house, 1]))
    flight.tick_ms = sim_brain.TICK * 1000
    flight.pilot = sim_brain.Pilot(flight, flaps=True, tick=0)
    with open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet):
        flight.pilot.fly_until_closed(brain, os.devnull)
    if wasm:
        code.firmware.close()
    touches = [k for k, (speed, _) in enumerate(env.bumps) if speed > 0 and not any(s > 0 for s, _ in env.bumps[max(k - 10, 0):k])]
    awake = [(escaping, far) for mode, escaping, far in flight.looks if mode != "idle"]
    return (100 * len(awake) / len(flight.looks), 100 * sum(e for e, _ in awake) / len(awake),
            100 * sum(e and far for e, far in awake) / len(awake), len(touches), sum(env.bumps[k][1] for k in touches), world.hits, env.floor_seen(), world.bad)


def scratch(folder, fixed):
    firmware = pathlib.Path(folder) / "firmware"
    shutil.copytree(wasm_pico.FIRMWARE, firmware)
    board = firmware / "tests" / "pretend" / "Arduino.h"
    before = board.read_text(encoding="utf-8")
    after = before.replace("inline long random(long) { return 0; }", "inline long random(long n) { return std::rand() / 7 % n; }")
    assert after != before
    board.write_text("#include <cstdlib>\n" + after, encoding="utf-8")
    if fixed:
        subprocess.run(["git", "apply", "-p4", str(HERE / "two-in-a-row.patch")], cwd=firmware, check=True)
    wasm_pico.FIRMWARE = firmware
    return wasm_pico.build(pathlib.Path(folder) / "build")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", choices=("pretend", "ino", "fixed"), default="pretend")
    parser.add_argument("--rates", type=float, nargs="+", default=[0, 0.001, 0.01])
    parser.add_argument("--houses", type=int, default=20)
    parser.add_argument("--first", type=int, default=10_000)
    parser.add_argument("--level", type=int, default=9)
    parser.add_argument("--draft", type=float, help="room draft in m/s, body.json's when left out")
    parser.add_argument("--save", help="a JSON lines file for every trip")
    args = parser.parse_args()
    assert args.first >= 10_000
    mess = {**settings(), **FITTED}
    if args.draft is not None:
        mess["draft_m_s"] = args.draft
    houses, brain = range(args.first, args.first + args.houses), sim_brain.Brain(sim_brain.BRAIN)
    with tempfile.TemporaryDirectory() as folder:
        wasm = None if args.code == "pretend" else scratch(folder, args.code == "fixed")
        print(f"{args.code}: houses {houses[0]} to {houses[-1]}, level {args.level}, {TRIP_S} s each, draft {mess['draft_m_s']} m/s, hard is over {GENTLE} m/s", flush=True)
        for rate in args.rates:
            began, trips = time.monotonic(), []
            for house in houses:
                trips.append(tuple(map(float, trip(house, args.level, {**mess, "sensor_broken_rate": rate}, wasm, brain))))
                if args.save:
                    with open(args.save, "a", encoding="utf-8") as out:
                        out.write(json.dumps({"code": args.code, "rate": rate, "house": house, **dict(zip(COLUMNS, trips[-1]))}) + "\n")
            means = [f"{name} {statistics.mean(got):.2f} (+-{statistics.stdev(got) / len(got) ** 0.5:.2f})" for name, got in zip(COLUMNS, zip(*trips))]
            print(f"  bad rate {rate:g}: " + ", ".join(means) + f"  [{time.monotonic() - began:.0f} s]", flush=True)


if __name__ == "__main__":
    main()
