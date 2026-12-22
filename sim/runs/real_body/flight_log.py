"""Sits between the brain and a Pico, passes every request through and writes it down.

    python flight_log.py --to 192.168.1.50 --log real.jsonl
    then start the brain, or belfy_remote.py, with --ip 127.0.0.1:8080

Each line of the log: {"t", "path", "query", "status_code", "body", "rtt_ms"}. status_code 0 means the Pico never answered.
Each start empties the log, so use a new name per flight.
"""

import argparse
import json
import pathlib
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit


def make_proxy(listen, to, log_path, timeout=1.0):
    host, _, port = listen.rpartition(":")
    start = time.monotonic()
    lock = threading.Lock()
    pathlib.Path(log_path).write_text("", encoding="utf-8")

    class Proxy(BaseHTTPRequestHandler):
        def do_GET(self):
            t = time.monotonic() - start
            code, kind, body = 0, "text/plain", b""
            sent = time.perf_counter()
            try:
                with urllib.request.urlopen(f"http://{to}{self.path}", timeout=timeout) as r:
                    code, kind, body = r.status, r.headers.get("Content-Type", kind), r.read()
            except urllib.error.HTTPError as e:
                code, kind, body = e.code, e.headers.get("Content-Type", kind), e.read()
            except OSError:
                pass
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

    return ThreadingHTTPServer((host, int(port)), Proxy)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Log every request between the brain and a Pico")
    parser.add_argument("--listen", default="127.0.0.1:8080", help="the address the brain talks to")
    parser.add_argument("--to", required=True, help="the Pico's address, real or pretend, like 192.168.1.50")
    parser.add_argument("--log", required=True, help="the JSON lines file to write")
    args = parser.parse_args(argv)
    server = make_proxy(args.listen, args.to, args.log)
    print(f"Point the brain at --ip {args.listen}. Passing to {args.to}, writing {args.log}. Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()


if __name__ == "__main__":
    main()
