"""Belfy's real Pico code on this computer: belfy_pico.ino built to WebAssembly, answering over HTTP like her board.

It is the closest thing to her real board that runs here. The .ino is copied untouched next to the firmware tests'
pretend parts (hardware/prototype-1/firmware/tests/pretend), with wasm/host.cpp and wasm/WebServer.h on top, so her own
code answers every request with its own words, codes and timers. Its world is the pretend parts': sensors that are
plugged in read 3 m, Wi-Fi never drops, and there is no radio delay. With --room her sensors read twin_room.py's
made-up room instead, the same one pretend_pico.py --room sees, pushed in before each step of her clock. Sensors
body.json says aren't fitted are unplugged, and her battery pin reads body.json's battery_v.

Run:  python wasm_pico.py --port 8090
Then: python hardware/prototype-1/laptop/belfy_remote.py --ip 127.0.0.1:8090
"""

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, quote, urlsplit

HERE = pathlib.Path(__file__).resolve().parent
FIRMWARE = HERE.parents[2] / "hardware" / "prototype-1" / "firmware"
sys.path[:0] = [str(HERE)]

import body
from twin_room import Room


def build(folder, ino=None):
    folder = pathlib.Path(folder)
    shutil.copytree(FIRMWARE / "tests" / "pretend", folder, dirs_exist_ok=True)
    shutil.copytree(HERE / "wasm", folder, dirs_exist_ok=True)
    shutil.copy(ino or FIRMWARE / "belfy_pico" / "belfy_pico.ino", folder / "belfy_pico.ino")
    wasm = folder / "host.wasm"
    subprocess.run([sys.executable, "-m", "ziglang", "c++", "-target", "wasm32-wasi", "-std=c++17", "-fno-exceptions",
                    "-I", str(folder), "-o", str(wasm), str(folder / "host.cpp")], check=True)
    return wasm


class Firmware:
    """Her code running in node. woke is her millis() after setup(), until(ms) runs her loop up to that millis(),
    ask() is one request, see() sets what a sensor reads next, wifi() whether her board says it's on the network,
    pin() her buzzer's changes since the last pin(), dice() the 0s and 1s her random(2) gives in turn, and flaps(ms) is until(ms)
    that gives back her 4 servo signals after every loop, 0 for a limp motor."""

    def __init__(self, wasm, unplugged=(), battery_v=0.0):
        self.node = subprocess.Popen(["node", "--no-warnings", str(FIRMWARE / "tests" / "play.mjs"), str(wasm)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self.lock = threading.Lock()
        for i in unplugged:
            self._say("unplug", i)
        self.battery(battery_v)
        self.woke = self._hear("clock")

    def _say(self, *words):
        self.node.stdin.write("\t".join(map(str, words)) + "\n")
        self.node.stdin.flush()

    def _hear(self, *words):
        with self.lock:
            self._say(*words)
            return json.loads(self.node.stdout.readline())

    def battery(self, volts):
        with self.lock:
            self._say("battery", volts)

    def wifi(self, up):
        with self.lock:
            self._say("wifi", int(up))

    def until(self, ms):
        with self.lock:
            self._say("until", ms)

    def dice(self, rolls):
        with self.lock:
            self._say("dice", "".join(map(str, rolls)))

    def flaps(self, ms):
        return self._hear("flaps", ms)

    def see(self, i, mm, status):
        with self.lock:
            self._say("range", i, mm, status)

    def ask(self, path, args):
        return self._hear("ask", *(quote(word, safe="") for word in (path, *(w for pair in args.items() for w in pair))))

    def pin(self):
        return [tuple(change) for change in self._hear("pin")]

    def close(self):
        self.node.stdin.close()
        self.node.wait()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.heard()
        self.server.catch_up()
        url = urlsplit(self.path)
        answer = self.server.firmware.ask(url.path, dict(parse_qsl(url.query, keep_blank_values=True)))
        text = answer["body"].encode()
        self.send_response(answer["code"])
        self.send_header("Content-Type", answer["type"])
        if answer["cors"]:
            self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)

    do_POST = do_GET

    def log_message(self, *args):
        pass


def serve(firmware, port, room=False):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    start = time.monotonic()
    server.firmware, server.off, server.daemon_threads = firmware, threading.Event(), True
    server.now = lambda: firmware.woke + int((time.monotonic() - start) * 1000)
    world = Room(server.now) if room else None
    server.heard = world.heard if world else lambda: None

    def catch_up():
        if world:
            for i in (0, 1):
                firmware.see(i, *world.reading(i))
        firmware.until(server.now())
    server.catch_up = catch_up

    def keep_time():
        while not server.off.wait(0.01):
            catch_up()
    threading.Thread(target=keep_time, daemon=True).start()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="Belfy's real Pico code, built to WebAssembly, answering over HTTP")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--body", help="another body.json, for which sensors are fitted")
    parser.add_argument("--seconds", type=float, default=0, help="stop by itself after this long, 0 runs until Ctrl+C")
    parser.add_argument("--room", action="store_true", help="her sensors read twin_room.py's made-up room")
    args = parser.parse_args(argv)
    parts = body.load(args.body)
    unplugged = [i for i, key in enumerate(("front_present", "left_present")) if not parts[key]]
    with tempfile.TemporaryDirectory() as folder:
        firmware = Firmware(build(folder), unplugged, parts["battery_v"])
        server = serve(firmware, args.port, args.room)
        print(f"Belfy's real code is at http://127.0.0.1:{server.server_port}", flush=True)
        stop_at = time.monotonic() + (args.seconds or float("inf"))
        try:
            while time.monotonic() < stop_at:
                server.off.wait(0.1)
        except KeyboardInterrupt:
            pass
        server.off.set()
        server.shutdown()
        print("Her buzzer pin played:", firmware.pin(), flush=True)
        firmware.close()


if __name__ == "__main__":
    main()
