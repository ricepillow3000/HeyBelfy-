"""A pretend Belfy Pico on this computer, so her laptop brain can fly the sim with nothing changed but --ip.

It answers /, /cmd and /status like hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino. Every 10 ms it runs that
file's reflex with that file's numbers. It flies real_body.py's balloon body through one of its homes in real time.
Only what the Pico knows leaves it: her two distance readings as the VL53L1X sends them, her mode, flap power and escaping.
She plays the .ino's chirp when she wakes and when told hello or chirp, out loud on this computer and into a WAV file.
Her parts come from body.json, one entry each: with no buzzer nobody hears her, with no flap motors or no balloons she
doesn't move, a sensor that isn't fitted reads like the firmware's, and battery_v is what her battery pin reads.
Real mess comes from body.json through settings(): sensor noise, dropouts, Wi-Fi delay, lost requests and drafts.
body.json has no broken reading rate or wobble yet, so MISSING guesses those two until it does.

Run:  python pretend_pico.py --port 8080
Then: python hardware/prototype-1/laptop/belfy_remote.py --ip 127.0.0.1:8080 and say Hey Belfy
--room swaps the house for twin_room.py's made-up room, the same one wasm_pico.py --room shows her real code.
Today body.json says she has no balloons, flap motors or left sensor, so she sits still like the real one.
--body takes a copy of body.json with them fitted, to fly hardware/prototype-1/laptop/sim_brain.py --ip 127.0.0.1:8080 --flaps.
"""
import argparse
import ctypes
import pathlib
import re
import sys
import tempfile
import threading
import time
import wave
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import numpy as np

try:
    import winsound
except ImportError:
    winsound = None

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

import body
from real_body import GENTLE, RealBodyEnv, pool
from twin_room import Room

INO = re.sub("//.*", "", (HERE.parents[2] / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino").read_text(encoding="utf-8"))
TUNING = {name: float(value) for name, value in re.findall(r"const (?:int|float|uint32_t) (\w+) = (-?[\d.]+)f?;", INO)}
STOP_MM, SLOW_MM, CLEAR_MM, OPEN_MM, ESCAPE_MS, SURE_MS, BLIND_MS, QUIET_MS, FLIGHT_MS, REST_MS, HELLO_MS, WANDER_SPEED, RAMP_PER_S, SIDE = (TUNING[name] for name in (
    "STOP_MM", "SLOW_MM", "CLEAR_MM", "OPEN_MM", "ESCAPE_MS", "SURE_MS", "BLIND_MS", "QUIET_MS", "FLIGHT_MS", "REST_MS", "HELLO_MS", "WANDER_SPEED", "RAMP_PER_S", "TOF_ANGLED_SIDE"))
RANGE = int(re.search(r"analogWriteRange\((\d+)\)", INO)[1])
LOUDNESS, LOW_BATT_V = TUNING["CHIRP_POWER"] / RANGE, TUNING["LOW_BATT_V"]
BATT_MIN_V, BATT_MAX_V = TUNING["BATT_MIN_V"], TUNING["BATT_MAX_V"]
PROGRAM_VERSION = re.search(r'PROGRAM_VERSION = "([^"]*)";', INO)[1]
BATT_EVERY_MS = int(re.search(r"now - lastBatt > (\d+)", INO)[1])
PAGE = "".join(re.findall(r'"([^"]*)"', re.search(r"page\[\] =(.*?);\n", INO, re.DOTALL)[1]))
IDLE, HELLO, WANDER, MANUAL = "idle", "hello", "wander", "manual"
VALID, SIGMA, SIGNAL, CLIPPED, OUT_OF_BOUNDS, HARDWARE, NO_WRAP_CHECK, WRAP, SYNC = 0, 1, 2, 3, 4, 5, 6, 7, 10
READ_EVERY_MS, FLY_MS = 40, 100
MISSING = {"sensor_broken_rate": 0.01, "sensor_wobble_deg": 2.0}
F = np.float32
RATE = 44_100


def chirp_in(ino):
    hz, ms = ([int(n) for n in re.search(rf"{name}\[\] = \{{([^}}]*)\}}", ino)[1].split(",")] for name in ("CHIRP_HZ", "CHIRP_MS"))
    return tuple(zip(hz[:hz.index(0)], ms))


CHIRP = chirp_in(INO)


def settings(path=None):
    return {**MISSING, **body.load(path)}


def tunes(events):
    played, tune = [], []
    for (ms, hz, level), (later, _, next_level) in zip(events, events[1:]):
        if level:
            tune.append((hz, later - ms))
            if not next_level:
                played.append(tuple(tune))
                tune = []
    return played


def write_wav(path, tune):
    sound = np.concatenate([np.sin(2 * np.pi * hz * np.arange(round(ms * RATE / 1000)) / RATE) for hz, ms in tune])
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((sound * 0.3 * 32767).astype("<i2").tobytes())


class Speaker:
    """This computer's speaker standing in for her buzzer: each tune goes into wav, then plays out loud."""

    def __init__(self, wav):
        self.wav = pathlib.Path(wav)

    def __call__(self, tune):
        write_wav(self.wav, tune)
        print("chirp: " + ", ".join(f"{hz} Hz for {ms} ms" for hz, ms in tune), flush=True)
        if winsound:
            winsound.PlaySound(str(self.wav), winsound.SND_FILENAME | winsound.SND_ASYNC)


class Buzzer:
    """Her buzzer pin: hz is what analogWriteFreq set, play is analogWrite. When the pin goes quiet, speaker hears the tune."""

    def __init__(self, speaker=None):
        self.hz, self.events, self.speaker = 0, [], speaker

    def play(self, ms, level):
        self.events.append((ms, self.hz, level))
        if not level and self.speaker:
            self.speaker(tunes(self.events)[-1])


class Eye:
    def __init__(self):
        self.talking, self.next_at, self.ranging = True, 0, (3000, VALID)


class World:
    """Her home from real_body.py, flown by the Pico's flap power and seen only through two VL53L1X readings.
    Without balloons, or with parts heavier than her lift (body.spare_g under 0), she sits on the floor."""

    def __init__(self, env, mess, rng):
        self.env, self.mess, self.rng = env, mess, rng
        self.ms, self.hits, self.top_speed = 0, 0, 0.0

    def fly(self, ms, power):
        if not self.mess["balloons_present"] or body.spare_g(self.mess) < 0:
            return
        push = np.array(power if self.mess["flap_motors_present"] else (0.0, 0.0), float)
        self.ms += ms
        while self.ms >= FLY_MS:
            self.ms -= FLY_MS
            self.hits += self.env._fly(push) > GENTLE
            self.env._new_floor()
            self.top_speed = max(self.top_speed, float(np.linalg.norm(self.env.vel)))

    def reading(self, i):
        mess, rng, env = self.mess, self.rng, self.env
        if rng.random() < mess["sensor_broken_rate"]:
            return 0, HARDWARE
        if rng.random() < mess["sensor_dropout"]:
            return 0, SIGNAL
        skin = env.gaps(rng.normal(0.0, np.radians(mess["sensor_wobble_deg"])))[i]
        mm = round((skin + rng.normal(0.0, mess["sensor_noise_m"])) * 1000)
        if mm > mess["sensor_max_m"] * 1000:
            return mm, OUT_OF_BOUNDS
        return (max(mm, 0), CLIPPED) if mm < mess["sensor_min_m"] * 1000 else (mm, VALID)


class Pico:
    """belfy_pico.ino line for line, with millis() from clock. Without a world her sensors report what eyes[i].ranging says."""

    def __init__(self, clock, world, rng, body, speaker=None):
        self.clock, self.world, self.rng, self.lock = clock, world, rng, threading.Lock()
        self.eyes, self.tof_ok = [Eye(), Eye()], [body["front_present"], body["left_present"]]
        self.buzzer, self.battery_pin = Buzzer(speaker if body["buzzer_present"] else None), body["battery_v"]
        self.mode, self.wish, self.mode_since, self.last_heard, self.last_wifi, self.wifi_up = IDLE, (F(0), F(0)), 0, 0, 0, True
        self.dist, self.tof_seen, self.power = [9999, 9999], [0, 0], [F(0), F(0)]
        self.clear_seen = self.wall_seen = 0
        self.escape_until, self.escape_turn, self.wander_turn, self.last, self.last_print = 0, 1, 1, clock(), 0
        self.flown_ms, self.rest_since, self.was_up, self.hello_in_wander, self.why = 0, 0, False, False, ""
        self.batt, self.batt_bad, self.batt_stop, self.last_batt, self.chirp_step, self.chirp_next = 0.0, 0, "", 0, -1, 0
        self.chirp_start()

    def set_mode(self, mode, fwd=0.0, turn=0.0):
        now = self.clock()
        if mode != self.mode:
            self.mode_since = now
        self.mode, self.wish, self.last_heard = mode, tuple(F(np.clip(v, -1, 1)) for v in (fwd, turn)), now
        if mode != IDLE:
            self.why = ""

    def stop_for(self, why):
        if self.mode != IDLE:
            self.set_mode(IDLE)
            self.why = why

    def wandering(self):
        return self.mode == WANDER or (self.mode == HELLO and self.hello_in_wander)

    def flapping(self):
        return max(map(abs, self.power)) >= 0.02

    def quiet(self, i, now):
        return self.tof_ok[i] and now - self.tof_seen[i] > QUIET_MS

    def answer(self, path, args):
        if path == "/":
            return 200, "text/html", PAGE, False
        if path == "/status":
            return 200, "application/json", self.status(), True
        if path == "/cmd":
            return self.cmd(args)
        return 404, "text/html", f"Not found: {path}", False

    def cmd(self, args):
        go, speed, x = args.get("go", ""), number(args.get("speed", "0.6")), number(args.get("x", "0"))
        moves = {"hello": (HELLO,), "wander": (WANDER, F(WANDER_SPEED), 0.0), "forward": (MANUAL, speed, x),
                 "back": (MANUAL, -speed, 0.0), "left": (MANUAL, 0.0, -speed), "right": (MANUAL, 0.0, speed)}
        if go == "hello":
            self.hello_in_wander = self.wandering()
        if go == "wander" and not self.wandering():
            self.wander_turn = 1 if self.rng.integers(2) else -1
        if go == "stop":
            self.stop_for("told to stop")
        elif go in moves:
            self.set_mode(*moves[go])
        elif go == "ping":
            self.last_heard = self.clock()
        elif go != "chirp":
            return 400, "text/plain", "unknown go", False
        if go in ("hello", "chirp"):
            self.chirp_start()
        return 200, "text/plain", "ok", True

    def status(self):
        now = self.clock()
        ok = [int(self.tof_ok[i] and not self.quiet(i, now)) for i in (0, 1)]
        return ('{"mode":"%s","forward_mm":%d,"angled_mm":%d,"tof_ok":[%d,%d],"battery_v":%.2f,'
                '"power_left":%.2f,"power_right":%.2f,"escaping":%s,"rssi":%d,"uptime_s":%d,"why":"%s","version":"%s"}') % (
            self.mode, *self.dist, *ok, self.batt, *self.power, "true" if now < self.escape_until else "false", -50, now // 1000,
            self.batt_stop or self.why, PROGRAM_VERSION)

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

    def chirp_start(self):
        self.chirp_step, self.chirp_next = 0, self.clock()

    def chirp_update(self, now):
        if self.chirp_step < 0 or now < self.chirp_next:
            return
        if self.chirp_step == len(CHIRP):
            self.buzzer.play(now, 0.0)
            self.chirp_step = -1
            return
        self.buzzer.hz, ms = CHIRP[self.chirp_step]
        self.buzzer.play(now, LOUDNESS)
        self.chirp_next = now + ms
        self.chirp_step += 1

    def batt_read(self):
        v = self.battery_pin
        sane = BATT_MIN_V < v < BATT_MAX_V
        if self.batt == 0 and not sane:
            return
        if sane:
            self.batt = v if self.batt == 0 else self.batt * 0.9 + v * 0.1
        flat = self.batt < LOW_BATT_V
        if not sane or (flat and v < LOW_BATT_V):
            self.batt_bad += 1
        elif not flat:
            self.batt_bad = 0
        if self.batt_bad < 2:
            return
        self.batt_stop = "battery is flat, switch her off and charge it" if sane else "battery check wire came loose, switch her off"
        if not sane:
            self.batt = 0.0

    def decide(self, now):
        fwd, turn = map(F, {IDLE: (0, 0), HELLO: (0.2, 0.7 if (now - self.mode_since) // 400 % 2 else -0.7)}.get(self.mode, self.wish))
        front, angled = self.dist
        nearest = min(front, angled)
        one_eyed_wander = not self.tof_ok[1] and self.wandering()
        if front >= SLOW_MM:
            self.clear_seen = now
        too_close = now - self.clear_seen > SURE_MS if one_eyed_wander else nearest < STOP_MM
        if self.mode != IDLE:
            if too_close and now >= self.escape_until:
                self.escape_until = now + ESCAPE_MS
                self.escape_turn = -SIDE if angled < front else self.wander_turn if one_eyed_wander else (1 if self.rng.integers(2) else -1)
            if now < self.escape_until:
                fwd, turn = F(-0.6), F(0.5 * self.escape_turn)
                if one_eyed_wander:
                    if front < CLEAR_MM:
                        self.wall_seen = now
                    elif front < 9999:
                        self.wall_seen = now - BLIND_MS
                    backing = now - self.wall_seen < BLIND_MS
                    if backing or front < OPEN_MM:
                        self.escape_until = now + ESCAPE_MS
                    fwd, turn = (F(-1), F(0)) if backing else (F(0), F(0.6 * self.wander_turn))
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
        self.chirp_update(now)
        if now - self.last_batt > BATT_EVERY_MS:
            self.batt_read()
            self.last_batt = now
        if self.was_up:
            self.flown_ms += ms
        if self.was_up or self.mode != IDLE:
            self.rest_since = now
        elif now - self.rest_since > REST_MS:
            self.flown_ms = 0
        if self.wifi_up:
            self.last_wifi = now
        if self.mode == HELLO and now - self.mode_since > HELLO_MS:
            if self.hello_in_wander:
                self.set_mode(WANDER, F(WANDER_SPEED))
            else:
                self.stop_for("hello is done")
        if self.batt_stop:
            self.stop_for(self.batt_stop)
        if now - self.last_wifi > QUIET_MS:
            self.stop_for("no Wi-Fi")
        if self.quiet(0, now):
            self.stop_for("front sensor went quiet")
        if self.quiet(1, now):
            self.stop_for("angled sensor went quiet")
        if self.mode == WANDER and not self.tof_ok[0]:
            self.stop_for("no front sensor, so no wander")
        if self.mode == MANUAL and now - self.last_heard > QUIET_MS:
            self.stop_for("the laptop went quiet")
        if self.flown_ms > FLIGHT_MS:
            self.stop_for("60 seconds are up, let her rest for 5")
        step = F(RAMP_PER_S) * (F(ms) / F(1000))
        self.power = [p + np.clip(w - p, -step, step) for p, w in zip(self.power, self.decide(now))]
        self.was_up = self.mode != IDLE or self.flapping()
        if self.world:
            self.world.fly(ms, self.power if self.flapping() else (0.0, 0.0))
        if now - self.last_print > 1000:
            self.last_print = now
            print("%s  front %d  angled %d mm  bat %.2fV  power %.2f/%.2f" % (self.mode, *self.dist, self.batt, *self.power), flush=True)


def number(text):
    found = re.match(r"\s*[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", text)
    return F(found[0] if found else 0)


class Handler(BaseHTTPRequestHandler):
    def handle(self):
        with suppress(ConnectionError):
            super().handle()

    def do_GET(self):
        self.server.heard()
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


def serve(pico, mess, port, heard=lambda: None):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.pico, server.mess, server.off, server.daemon_threads, server.heard = pico, mess, threading.Event(), True, heard
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="A pretend Belfy Pico that flies her in the sim")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--house", type=int, default=10_200, help="a practice house seed from homes.py")
    parser.add_argument("--level", type=int, default=0, help="how much furniture, 0 to 9")
    parser.add_argument("--body", help="another body.json to fly with, like one with both sensors fitted")
    parser.add_argument("--seconds", type=float, default=0, help="stop by itself after this long, 0 runs until Ctrl+C")
    parser.add_argument("--wav", default=pathlib.Path(tempfile.gettempdir()) / "belfy_chirp.wav", help="where her last chirp is kept")
    parser.add_argument("--room", action="store_true", help="see twin_room.py's made-up room instead of flying a house")
    args = parser.parse_args(argv)
    with suppress(AttributeError):
        ctypes.windll.winmm.timeBeginPeriod(1)
    mess, rng = settings(args.body), np.random.default_rng(args.house)
    start = time.monotonic()

    def clock():
        return int((time.monotonic() - start) * 1000)
    if args.room:
        world, where = Room(clock), "the twin check's made-up room"
    else:
        env = RealBodyEnv(homes=pool([args.house], [args.level]), air=mess["draft_m_s"], body_path=args.body)
        env.reset(seed=args.house)
        world, where = World(env, mess, rng), f"house {args.house}, level {args.level}"
    pico = Pico(clock, world, rng, mess, Speaker(args.wav))
    server = serve(pico, mess, args.port, world.heard if args.room else lambda: None)
    print(f"Belfy is at http://127.0.0.1:{args.port}  ({where})", flush=True)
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
    if not args.room:
        print(f"In the sim she saw {env.floor_seen():.2f} m2 of floor, hit hard {world.hits} times, top speed {world.top_speed:.3f} m/s", flush=True)


if __name__ == "__main__":
    main()
