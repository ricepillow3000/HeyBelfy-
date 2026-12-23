"""Sits between the brain and a Pico, passes every request through and writes it down.

    python flight_log.py --to 192.168.1.50 --log real.jsonl
    then start the brain, or belfy_remote.py, with --ip 127.0.0.1:8080

Each line of the log: {"t", "path", "query", "status_code", "body", "rtt_ms"}. status_code 0 means the Pico never
answered in time, or its reply came cut off. She always says something, so an empty reply was cut off too. It won't
start on a log that already holds a flight, so use a new name per flight. Keep --timeout under the brain's own wait: 1 s for belfy_remote.py, 0.5 s for
face_lock.py, 0.15 s for sim_brain.py.
"""

import argparse
import http.client
import json
import pathlib
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

LOST = (0, "text/plain", b"")


def ask_pico(url, timeout):
    try:
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                code, kind, body = r.status, r.headers.get("Content-Type", "text/plain"), r.read()
        except urllib.error.HTTPError as e:
            code, kind, body = e.code, e.headers.get("Content-Type", "text/plain"), e.read()
    except (OSError, http.client.HTTPException):
        return LOST
    return (code, kind, body) if body else LOST


def make_proxy(listen, to, log_path, timeout=0.9):
    host, _, port = listen.rpartition(":")
    log_path = pathlib.Path(log_path)
    if log_path.exists() and log_path.stat().st_size:
        raise SystemExit(f"{log_path} already holds a flight. Pick a new name for --log so it stays safe.")
    log_path.write_text("", encoding="utf-8")
    start = time.monotonic()
    lock = threading.Lock()

    class Proxy(BaseHTTPRequestHandler):
        def do_GET(self):
            t = time.monotonic() - start
            answer = []
            sent = time.perf_counter()
            pico = threading.Thread(target=lambda: answer.append(ask_pico(f"http://{to}{self.path}", timeout)), daemon=True)
            pico.start()
            pico.join(timeout)
            code, kind, body = answer[0] if answer else LOST
            rtt_ms = (time.perf_counter() - sent) * 1000
            try:
                self.send_response(code or 504)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                pass
            url = urlsplit(self.path)
            line = {"t": round(t, 4), "path": url.path, "query": dict(parse_qsl(url.query)), "status_code": code,
                    "body": body.decode("utf-8", "replace"), "rtt_ms": round(rtt_ms, 2)}
            with lock, open(log_path, "a", encoding="utf-8") as log:
                log.write(json.dumps(line) + "\n")

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer((host or "127.0.0.1", int(port)), Proxy)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Log every request between the brain and a Pico")
    parser.add_argument("--listen", default="127.0.0.1:8080", help="the address the brain talks to, like 8080 or 127.0.0.1:8080")
    parser.add_argument("--to", required=True, help="the Pico's address, real or pretend, like 192.168.1.50")
    parser.add_argument("--log", required=True, help="a new JSON lines file to write")
    parser.add_argument("--timeout", type=float, default=0.9, help="seconds to wait for the Pico's whole reply, under the brain's own wait")
    args = parser.parse_args(argv)
    server = make_proxy(args.listen, args.to, args.log, args.timeout)
    host, port = server.server_address[:2]
    print(f"Point the brain at --ip {host}:{port}. Passing to {args.to}, writing {args.log}. Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()


if __name__ == "__main__":
    main()
