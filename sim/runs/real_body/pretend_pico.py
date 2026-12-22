"""A pretend Belfy Pico on this computer, so her laptop brain can fly the sim with nothing changed but --ip.

It answers /, /cmd and /status like hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino. Every 10 ms it runs that
file's reflex with that file's numbers. It flies real_body.py's balloon body through one of its homes in real time.
Only what the Pico knows leaves it: her two distance readings as the VL53L1X sends them, her mode, flap power and escaping.
Real mess comes from body.json through settings(): sensor noise, dropouts, Wi-Fi delay, lost requests and drafts.
body.json has no broken reading rate or wobble yet, so MISSING guesses those two until it does.

Run:  python pretend_pico.py --port 8080
Then: python hardware/prototype-1/laptop/sim_brain.py --ip 127.0.0.1:8080 --flaps
Today body.json says her left sensor isn't fitted, so that brain stays put. --body takes a copy of body.json with it fitted.
"""
import argparse
import pathlib
import re
import sys
import threading
import time
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

from lidar import lidar

import body
from real_body import GENTLE, MAX_M, RealBodyEnv, pool

INO = (HERE.parents[2] / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino").read_text(encoding="utf-8")
TUNING = {name: float(value) for name, value in re.findall(r"const (?:int|float|uint32_t) (\w+) = (-?[\d.]+)f?;", INO)}
STOP_MM, SLOW_MM, ESCAPE_MS, QUIET_MS, WANDER_MS, HELLO_MS, WANDER_SPEED, RAMP_PER_S, SIDE = (TUNING[name] for name in (
    "STOP_MM", "SLOW_MM", "ESCAPE_MS", "QUIET_MS", "WANDER_MS", "HELLO_MS", "WANDER_SPEED", "RAMP_PER_S", "TOF_ANGLED_SIDE"))
PAGE = "".join(re.findall(r'"([^"]*)"', re.search(r"page\[\] =(.*?);\n", INO, re.DOTALL)[1]))
IDLE, HELLO, WANDER, MANUAL = "idle", "hello", "wander", "manual"
VALID, SIGMA, SIGNAL, CLIPPED, OUT_OF_BOUNDS, HARDWARE, NO_WRAP_CHECK, WRAP, SYNC = 0, 1, 2, 3, 4, 5, 6, 7, 10
READ_EVERY_MS, FLY_MS = 40, 100
MISSING = {"sensor_broken_rate": 0.01, "sensor_wobble_deg": 2.0}
F = np.float32


def settings(path=None):
    return {**MISSING, **body.load(path)}


class Eye:
    def __init__(self):
        self.talking, self.next_at, self.ranging = True, 0, (3000, VALID)


class World:
    """Her home from real_body.py, flown by the Pico's flap power and seen only through two VL53L1X readings."""

    def __init__(self, env, mess, rng):
        self.env, self.mess, self.rng = env, mess, rng
        self.ms, self.hits, self.top_speed = 0, 0, 0.0

    def fly(self, ms, power):
        self.ms += ms
        while self.ms >= FLY_MS:
            self.ms -= FLY_MS
            self.hits += self.env._fly(np.array(power, float)) > GENTLE
            self.env._new_floor()
            self.top_speed = max(self.top_speed, float(np.linalg.norm(self.env.vel)))

    def reading(self, i):
        mess, rng, env = self.mess, self.rng, self.env
        if rng.random() < mess["sensor_broken_rate"]:
            return 0, HARDWARE
        if rng.random() < mess["sensor_dropout"]:
            return 0, SIGNAL
        reach = MAX_M + env.radius
        heading = env.heading + rng.normal(0.0, np.radians(mess["sensor_wobble_deg"]))
        skin = lidar(env._balloons(env.pos, env.heading)[0], heading, env.room, env.boxes, 8, reach)[i] * reach - env.radius
        mm = round((skin + rng.normal(0.0, mess["sensor_noise_m"])) * 1000)
        if mm > mess["sensor_max_m"] * 1000:
            return mm, OUT_OF_BOUNDS
        return (max(mm, 0), CLIPPED) if mm < mess["sensor_min_m"] * 1000 else (mm, VALID)


class Pico:
    """belfy_pico.ino line for line, with millis() from clock. Without a world her sensors report what eyes[i].ranging says."""

    def __init__(self, clock, world, rng, fitted=(True, True)):
        self.clock, self.world, self.rng, self.lock = clock, world, rng, threading.Lock()
        self.eyes, self.tof_ok = [Eye(), Eye()], list(fitted)
        self.mode, self.wish, self.mode_since, self.last_heard, self.last_wifi, self.wifi_up = IDLE, (F(0), F(0)), 0, 0, 0, True
        self.dist, self.tof_seen, self.power = [9999, 9999], [0, 0], [F(0), F(0)]
        self.escape_until, self.escape_turn, self.last, self.last_print = 0, 1, clock(), 0

    def set_mode(self, mode, fwd=0.0, turn=0.0):
        now = self.clock()
        if mode != self.mode:
            self.mode_since = now
        self.mode, self.wish, self.last_heard = mode, tuple(F(np.clip(v, -1, 1)) for v in (fwd, turn)), now

    def quiet(self, i, now):
        return self.tof_ok[i] and now - self.tof_seen[i] > QUIET_MS

    def answer(self, path, args):
        if path == "/":
            return 200, "text/html", PAGE, False
        if path == "/status":
            return 200, "application/json", self.status(), True
        if path == "/cmd":
            return self.cmd(args)
        return 404, "text/plain", f"Not found: {path}", False

    def cmd(self, args):
        go, speed, x = args.get("go", ""), number(args.get("speed", "0.6")), number(args.get("x", "0"))
        moves = {"stop": (IDLE,), "hello": (HELLO,), "wander": (WANDER, F(WANDER_SPEED), 0.0), "forward": (MANUAL, speed, x),
                 "back": (MANUAL, -speed, 0.0), "left": (MANUAL, 0.0, -speed), "right": (MANUAL, 0.0, speed)}
        if go in moves:
            self.set_mode(*moves[go])
        elif go == "ping":
            self.last_heard = self.clock()
        elif go != "chirp":
            return 400, "text/plain", "unknown go", False
        return 200, "text/plain", "ok", True

    def status(self):
        now = self.clock()
        ok = [int(self.tof_ok[i] and not self.quiet(i, now)) for i in (0, 1)]
        return ('{"mode":"%s","forward_mm":%d,"angled_mm":%d,"tof_ok":[%d,%d],"battery_v":%.2f,'
                '"power_left":%.2f,"power_right":%.2f,"escaping":%s,"rssi":%d,"uptime_s":%d}') % (
            self.mode, *self.dist, *ok, 0.0, *self.power, "true" if now < self.escape_until else "false", -50, now // 1000)

    def tof_read(self, now):
        for i, eye in enumerate(self.eyes):
            if not self.tof_ok[i] or not eye.talking or now < eye.next_at:
                continue
            eye.next_at = now + READ_EVERY_MS
            mm, status = self.world.reading(i) if self.world else eye.ranging
            if status == SYNC:
                continue
            self.dist[i] = mm if status in (VALID, CLIPPED, NO_WRAP_CHECK) else 9999 if status in (SIGMA, SIGNAL, OUT_OF_BOUNDS, WRAP) else 0
            if self.dist[i] > 0:
                self.tof_seen[i] = now

    def decide(self, now):
        fwd, turn = map(F, {IDLE: (0, 0), HELLO: (0.2, 0.7 if (now - self.mode_since) // 400 % 2 else -0.7)}.get(self.mode, self.wish))
        front, angled = self.dist
        nearest = min(front, angled)
        if self.mode != IDLE:
            if nearest < STOP_MM and now >= self.escape_until:
                self.escape_until = now + ESCAPE_MS
                self.escape_turn = -SIDE if angled < front else (1 if self.rng.integers(2) else -1)
            if now < self.escape_until:
                fwd, turn = F(-0.6), F(0.5 * self.escape_turn)
            elif fwd > 0 and nearest < SLOW_MM:
                fwd, turn = fwd * 0.3, turn + (-0.4 * SIDE if angled < front else 0.4)
            if not self.tof_ok[0] and fwd > 0:
                fwd = min(fwd, F(0.3))
        turn = np.clip(turn, -1, 1)
        return np.clip(fwd + turn, -1, 1), np.clip(fwd - turn, -1, 1)

    def loop(self):
        now = self.clock()
        ms, self.last = now - self.last, now
        self.tof_read(now)
        if self.wifi_up:
            self.last_wifi = now
        if now - self.last_wifi > QUIET_MS or self.quiet(0, now) or self.quiet(1, now):
            self.set_mode(IDLE)
        if self.mode == MANUAL and now - self.last_heard > QUIET_MS:
            self.set_mode(IDLE)
        if (self.mode == WANDER and now - self.mode_since > WANDER_MS) or (self.mode == HELLO and now - self.mode_since > HELLO_MS):
            self.set_mode(IDLE)
        step = F(RAMP_PER_S) * (F(ms) / F(1000))
        self.power = [p + np.clip(w - p, -step, step) for p, w in zip(self.power, self.decide(now))]
        if self.world:
            self.world.fly(ms, self.power if max(map(abs, self.power)) >= 0.02 else (0.0, 0.0))
        if now - self.last_print > 1000:
            self.last_print = now
            print("%s  front %d  angled %d mm  bat %.2fV  power %.2f/%.2f" % (self.mode, *self.dist, 0.0, *self.power), flush=True)


def number(text):
    found = re.match(r"\s*[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", text)
    return F(found[0] if found else 0)


class Handler(BaseHTTPRequestHandler):
    def handle(self):
        with suppress(ConnectionError):
            super().handle()

    def do_GET(self):
        pico, mess = self.server.pico, self.server.mess
        with pico.lock:
            lost = pico.rng.random() < mess["wifi_loss_rate"]
        self.server.off.wait(mess["wifi_delay_ms"] / 2000)
        if lost:
            self.rfile.read()
            return
        url = urlsplit(self.path)
        with pico.lock:
            code, kind, text, cors = pico.answer(url.path, {k: v[0] for k, v in parse_qs(url.query, keep_blank_values=True).items()})
        self.server.off.wait(mess["wifi_delay_ms"] / 2000)
        self.send_response(code)
        self.send_header("Content-Type", kind)
        if cors:
            self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text.encode())

    do_POST = do_GET

    def log_message(self, *args):
        pass


def serve(pico, mess, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.pico, server.mess, server.off, server.daemon_threads = pico, mess, threading.Event(), True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser(description="A pretend Belfy Pico that flies her in the sim")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--house", type=int, default=10_200, help="a practice house seed from homes.py")
    parser.add_argument("--level", type=int, default=0, help="how much furniture, 0 to 9")
    parser.add_argument("--body", help="another body.json to fly with, like one with both sensors fitted")
    parser.add_argument("--seconds", type=float, default=0, help="stop by itself after this long, 0 runs until Ctrl+C")
    args = parser.parse_args()
    mess, rng = settings(args.body), np.random.default_rng(args.house)
    env = RealBodyEnv(homes=pool([args.house], [args.level]), air=mess["draft_m_s"], body_path=args.body)
    env.reset(seed=args.house)
    start = time.monotonic()
    pico = Pico(lambda: int((time.monotonic() - start) * 1000), World(env, mess, rng), rng, (mess["front_present"], mess["left_present"]))
    server = serve(pico, mess, args.port)
    print(f"Belfy is at http://127.0.0.1:{args.port}  (house {args.house}, level {args.level})", flush=True)
    if args.seconds:
        timer = threading.Timer(args.seconds, server.off.set)
        timer.daemon = True
        timer.start()
    try:
        while not server.off.wait(0.01):
            with pico.lock:
                pico.loop()
    except KeyboardInterrupt:
        server.off.set()
    server.shutdown()
    world = pico.world
    print(f"In the sim she saw {env.floor_seen():.2f} m2 of floor, hit hard {world.hits} times, top speed {world.top_speed:.3f} m/s", flush=True)


if __name__ == "__main__":
    main()
