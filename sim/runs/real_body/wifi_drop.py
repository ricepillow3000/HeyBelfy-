"""Wifi trouble between the laptop and her real Pico code, and what her own firmware does about it (HB-394).

PREREG.md's Wifi drops line is the plan and the pass marks. Her code is belfy_pico.ino built to WebAssembly by
wasm_pico.py and stepped 10 ms at a time on a sim clock. pretend_pico.py's World flies her body down an empty hall on
her real flap power, and her sensors read that hall. The laptop is belfy_remote.py's own Belfy, pressed and ticked every
0.15 s, through a Link that loses or holds back messages. The trouble lives only here, never in belfy_remote.py or the firmware.

    python wifi_drop.py --body proof/wifi/body_36in.json --out proof/wifi
"""
import argparse
import json
import pathlib
import sys
import tempfile

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "hardware" / "prototype-1" / "laptop")]

from belfy_remote import Belfy
from lidar import lidar

import pretend_pico
import wasm_pico
from real_body import MAX_M, RealBodyEnv

STEP_MS, ASK_MS, HOLD_MS, LAPTOP_WAIT_MS = 10, 100, 150, 1000
HALL_M, START_GAP_M, TRIGGER_M, REST = (8.0, 4.0), 2.0, 1.2, 0.02
LATEST_MS, AFTER_MS, BACK_MS, STOP_LIMIT_S, GAP_SLACK_M = 40_000, 20_000, 1000, 1.4, 0.05
TROUBLES = {"none": ("none", 0), "silent 1 s": ("silent", 1000), "silent 3 s": ("silent", 3000),
            "silent 10 s": ("silent", 10_000), "radio off 3 s": ("radio", 3000), "delay 500 ms": ("delay", 10_000),
            "jitter 50-500 ms": ("jitter", 10_000), "loss bursts": ("bursts", 10_000)}
PILOTS = {"held forward": "manual", "wander then stop": "idle"}
SENSORS = {"one sensor": (1,), "two sensors": ()}
STOP_CHECKED = ("silent 3 s", "silent 10 s", "radio off 3 s")


class Link:
    """The laptop's wifi to her: body.json's delay and losses on every message, plus one trouble from begin() for its length."""

    def __init__(self, seed, trouble, mess):
        self.kind, self.length = TROUBLES[trouble]
        self.base, self.odd = np.random.default_rng([seed, 1]), np.random.default_rng([seed, 2])
        self.one_way, self.loss = round(mess["wifi_delay_ms"] / 2), mess["wifi_loss_rate"]
        self.start = self.end = None
        self.bursts = []

    def begin(self, ms):
        self.start, self.end = ms, ms + self.length
        at = ms
        while self.kind == "bursts" and at < self.end:
            length = self.odd.uniform(300, 1000)
            self.bursts.append((at, at + length))
            at += length + self.odd.uniform(500, 2000)

    def troubled(self, ms):
        return self.start is not None and self.start <= ms < self.end

    def send(self, ms):
        lost = self.base.random() < self.loss
        if lost or not self.troubled(ms):
            return None if lost else self.one_way
        if self.kind in ("silent", "radio") or any(a <= ms < b for a, b in self.bursts):
            return None
        return {"delay": 500, "jitter": round(self.odd.uniform(50, 500))}.get(self.kind, self.one_way)


def hall_world(body_path, seed):
    mess = {**pretend_pico.settings(body_path), "balloons_present": True, "flap_motors_present": True, "sensor_broken_rate": 0.0}
    home = {"seed": 1, "size": list(HALL_M), "boxes": [], "nest": [0.5, HALL_M[1] / 2]}
    env = RealBodyEnv(homes=[home], air=mess["draft_m_s"], body_path=body_path)
    env.reset(seed=seed)
    front = env.offsets[0] + env.radius
    env.pos, env.heading, env.vel, env.spin = np.array([HALL_M[0] - START_GAP_M - front, HALL_M[1] / 2]), 0.0, np.zeros(2), 0.0
    return mess, env, pretend_pico.World(env, mess, np.random.default_rng([seed, 3]))


def gap_ahead(env):
    reach = MAX_M + env.radius
    return float(lidar(env._balloons(env.pos, env.heading)[0], env.heading, env.room, env.boxes, 8, reach)[0] * reach - env.radius)


def clearance(env):
    balloons = env._balloons(env.pos, env.heading)
    return float(np.minimum(balloons, env.room - balloons).min() - env.radius)


class Laptop(Belfy):
    """belfy_remote.py's own sender. Its messages wait in out for the Link instead of going over real wifi."""

    def __init__(self):
        super().__init__("her")
        self.out = []

    def deliver(self, number, cmd):
        self.out.append(("/cmd", cmd, number))

    def asks(self, pilot, ms, start):
        """Its requests at ms: a /status every 0.1 s, button presses, then the window's 0.15 s tick."""
        self.out = [("/status", {}, None)] if ms % ASK_MS == 0 else []
        if pilot == "wander then stop" and (ms in (500, 700) or ms == start):
            self.press("stop" if ms == start else "wander")
        if ms >= 500 and (ms - 500) % HOLD_MS == 0:
            self.tick({"w"} if pilot == "held forward" else ())
        return self.out


def flight(wasm, body_path, sensors, pilot, trouble, seed):
    mess, env, world = hall_world(body_path, seed)
    plugged = [i for i in (0, 1) if i not in SENSORS[sensors]]
    firmware = wasm_pico.Firmware(wasm, SENSORS[sensors], mess["battery_v"])
    link, laptop, log, pending, answers, before = Link(seed, trouble, mess), Laptop(), [], [], [], []
    start = end = stop_s = back = None
    closest, top, speed_then, now = float("inf"), 0.0, None, 0
    try:
        while end is None or now <= end:
            speed = float(np.linalg.norm(env.vel))
            if start is None and (gap_ahead(env) < TRIGGER_M or now >= LATEST_MS):
                start, end, speed_then = now, now + AFTER_MS, speed
                link.begin(now)
                if link.kind == "radio":
                    firmware.wifi(False)
            if link.kind == "radio" and now == link.end:
                firmware.wifi(True)
            for at, number, answered in [a for a in answers if a[0] <= now]:
                answers.remove((at, number, answered))
                laptop.landed(number, answered)
            for path, query, number in laptop.asks(pilot, now, start):
                wait = link.send(now)
                if number:
                    answers.append((now + (LAPTOP_WAIT_MS if wait is None else 2 * wait), number, wait is not None))
                if wait is None:
                    log.append({"t": now / 1000, "path": path, "query": query, "status_code": 0, "body": "", "rtt_ms": LAPTOP_WAIT_MS})
                else:
                    pending.append((now + wait, len(log) + len(pending), now, wait, path, query))
            pending.sort()
            for i in plugged:
                firmware.see(i, *world.reading(i))
            while pending and pending[0][0] <= now:
                at, _, sent, wait, path, query = pending.pop(0)
                firmware.until(firmware.woke + at)
                answer = firmware.ask(path, query)
                log.append({"t": sent / 1000, "path": path, "query": query, "status_code": answer["code"], "body": answer["body"], "rtt_ms": 2 * wait})
            firmware.until(firmware.woke + now)
            tap = json.loads(firmware.ask("/status", {})["body"])
            power = (tap["power_left"], tap["power_right"])
            if start is None:
                before.append((now, round(clearance(env), 6)))
            else:
                closest, top = min(closest, clearance(env)), max(top, speed)
                if stop_s is None and tap["mode"] == "idle" and max(map(abs, power)) < REST:
                    stop_s = (now - start) / 1000
                if now == link.end + BACK_MS:
                    back = tap["mode"]
            world.fly(STEP_MS, power if max(map(abs, power)) >= REST else (0.0, 0.0))
            now += STEP_MS
    finally:
        firmware.close()
    return {"sensors": sensors, "pilot": pilot, "trouble": trouble, "seed": seed, "start_s": start / 1000,
            "hits": int(world.hits), "closest_m": round(closest, 4), "stop_s": stop_s, "back": back,
            "speed_at_start": round(speed_then, 4), "top_speed": round(top, 4)}, before, sorted(log, key=lambda r: r["t"])


def judge(rows):
    calm = {(r["sensors"], r["pilot"], r["seed"]): r for r in rows if r["trouble"] == "none"}
    for r in rows:
        c = calm[r["sensors"], r["pilot"], r["seed"]]
        r["ok"] = [r["hits"] <= c["hits"],
                   None if r["pilot"] != "held forward" or r["trouble"] not in STOP_CHECKED else r["stop_s"] is not None and r["stop_s"] <= STOP_LIMIT_S,
                   r["closest_m"] >= c["closest_m"] - GAP_SLACK_M,
                   r["back"] == PILOTS[r["pilot"]]]
    return rows


def table(rows):
    lines = [f"{'sensors':<12}{'pilot':<18}{'trouble':<18}{'hits':>5}{'closest m':>11}{'time to stop s':>16}{'in hand':>9}"
             f"{'start m/s':>11}{'top m/s':>9}   (1) (2) (3) (4)"]
    groups = {}
    for r in rows:
        groups.setdefault((r["sensors"], r["pilot"], r["trouble"]), []).append(r)
    for (sensors, pilot, trouble), rs in groups.items():
        stops = [r["stop_s"] for r in rs if r["stop_s"] is not None]
        never = len(rs) - len(stops)
        stop = ("-" if not stops else f"{max(stops):.2f}") + (f" never {never}/{len(rs)}" if never else "")
        marks = []
        for k in range(4):
            seen = [r["ok"][k] for r in rs if r["ok"][k] is not None]
            marks.append(" -  " if not seen else "yes " if all(seen) else "NO  ")
        lines.append(f"{sensors:<12}{pilot:<18}{trouble:<18}{sum(r['hits'] for r in rs):>5}{min(r['closest_m'] for r in rs):>11.3f}"
                     f"{stop:>16}{sum(r['back'] == PILOTS[pilot] for r in rs):>6}/{len(rs):<2}"
                     f"{max(r['speed_at_start'] for r in rs):>11.3f}{max(r['top_speed'] for r in rs):>9.3f}   {''.join(marks)}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fly her real Pico code through wifi trouble and check PREREG.md's Wifi drops limits")
    parser.add_argument("--body", help="a body.json copy to fly, like proof/wifi/body_36in.json")
    parser.add_argument("--out", required=True, help="a folder for flights.jsonl and the two picture logs")
    parser.add_argument("--seeds", type=int, nargs=2, default=(0, 20), metavar=("FIRST", "COUNT"))
    parser.add_argument("--pilots", nargs="+", choices=PILOTS, default=list(PILOTS), help="which pilots fly, all by default")
    args = parser.parse_args(argv)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = range(args.seeds[0], args.seeds[0] + args.seeds[1])
    picture = {("one sensor", "held forward", "none", seeds[0]): "fine.jsonl", ("one sensor", "held forward", "silent 10 s", seeds[0]): "silent10.jsonl"}
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        wasm = wasm_pico.build(folder)
        for sensors in SENSORS:
            for pilot in args.pilots:
                for trouble in TROUBLES:
                    for seed in seeds:
                        row, _, log = flight(wasm, args.body, sensors, pilot, trouble, seed)
                        rows.append(row)
                        if (name := picture.get((sensors, pilot, trouble, seed))):
                            (out / name).write_text("".join(json.dumps(r) + "\n" for r in log), encoding="utf-8")
                    print(f"flew {sensors}, {pilot}, {trouble}", flush=True)
    judge(rows)
    (out / "flights.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print()
    print(table(rows))
    failed = sorted({(r["sensors"], r["pilot"], r["trouble"], k + 1) for r in rows for k, ok in enumerate(r["ok"]) if ok is False})
    print()
    print("all limits hold: " + ("yes" if not failed else "NO"))
    for sensors, pilot, trouble, k in failed:
        bad = [r["seed"] for r in rows if (r["sensors"], r["pilot"], r["trouble"]) == (sensors, pilot, trouble) and r["ok"][k - 1] is False]
        print(f"  limit ({k}) missed: {sensors}, {pilot}, {trouble}, seeds {bad}")


if __name__ == "__main__":
    main()
