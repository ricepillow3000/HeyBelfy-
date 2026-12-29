"""A friend sends Belfy a fish from a phone, and she chirps.

Run:   python fish.py                      only this computer can open the page
       python fish.py --wifi               phones on the same wifi can open it too
       python fish.py --ip 127.0.0.1:8080  the pretend Belfy from sim/runs/real_body/pretend_pico.py
The page says a fish landed only after she answers ok. Each fish adds one line to fish.log: time, name, answered.
"""
import argparse
import http.client
import json
import re
import socket
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGES = {"/": ("text/html; charset=utf-8", HERE / "fish.html"),
         "/belfy.svg": ("image/svg+xml", HERE.parents[2] / "rive/room/belfy-pixel.svg")}
NAME_LETTERS, WAIT_S, ANSWER_S = 20, 2, 2
clock = time.monotonic


def chirp(host):
    try:
        with urllib.request.urlopen(f"http://{host}/cmd?go=chirp", timeout=ANSWER_S) as answer:
            return answer.read(3) == b"ok"
    except (OSError, http.client.HTTPException):
        return False


class Phone(BaseHTTPRequestHandler):
    timeout = 5

    def send(self, code, kind, body):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def say(self, code, words):
        self.send(code, "application/json", json.dumps({"say": words}).encode())

    def do_GET(self):
        if self.path not in PAGES:
            return self.say(404, "There's no page here.")
        kind, file = PAGES[self.path]
        self.send(200, kind, file.read_bytes())

    def do_POST(self):
        size = self.headers.get("Content-Length", "")
        if not re.fullmatch("[0-9]{1,2}", size):
            return self.say(413, "That name is too long.")
        name = self.rfile.read(int(size)).decode("utf-8", "replace")
        pond, host = self.server, self.headers.get("Host")
        homes = [f"{ip}:{pond.server_port}" for ip in ("localhost", self.connection.getsockname()[0])]
        if self.path != "/fish" or host not in homes or self.headers.get("Origin") != f"http://{host}":
            return self.say(403, "Send your fish from Belfy's own page.")
        if len(name) > NAME_LETTERS:
            return self.say(413, "That name is too long.")
        name = " ".join("".join(c if c.isprintable() else " " for c in name).split()) or "A friend"
        with pond.lock:
            early = clock() - pond.last < WAIT_S
            if not early:
                pond.last = clock()
        if early:
            return self.say(429, "One fish at a time! Try again in 2 seconds.")
        answered = chirp(pond.belfy)
        line = json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "name": name, "answered": answered})
        print(line, flush=True)
        try:
            with pond.log.open("a", encoding="utf-8") as log:
                log.write(line + "\n")
        except OSError as why:
            print(f"That fish was not saved in {pond.log}: {why}", flush=True)
        if answered:
            self.say(200, f"Belfy got a fish from {name}! Listen for her chirp.")
        else:
            self.say(502, "I didn't hear back from Belfy, so I can't say this fish landed. Is she switched on?")

    def log_message(self, *args):
        pass


def pond(belfy, port, log, listen="127.0.0.1"):
    server = ThreadingHTTPServer((listen, port), Phone)
    server.belfy, server.log, server.lock, server.last = belfy, log, threading.Lock(), float("-inf")
    return server


def wifi_address():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("192.0.2.1", 9))
        return probe.getsockname()[0]


def settings(argv=None):
    parser = argparse.ArgumentParser(description="Send Belfy a fish from a phone")
    parser.add_argument("--ip", default="belfy.local", help="Belfy's address, printed at boot")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--wifi", dest="listen", action="store_const", const="0.0.0.0", default="127.0.0.1",
                        help="let phones on the same wifi open the page")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = settings()
    where = wifi_address() if args.listen == "0.0.0.0" else "127.0.0.1"
    print(f"Open http://{where}:{args.port} to send a fish to Belfy at {args.ip}", flush=True)
    pond(args.ip, args.port, HERE / "fish.log", args.listen).serve_forever()
