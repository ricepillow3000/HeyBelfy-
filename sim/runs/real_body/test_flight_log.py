import json
import pathlib
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from flight_log import make_proxy

STATUS = '{"mode":"manual","forward_mm":812,"angled_mm":1400,"tof_ok":[1,1],"battery_v":3.91,"power_left":0.60,"power_right":0.60,"escaping":false,"rssi":-58,"uptime_s":42}'


SEEN = []
HELD_AT = []
RELEASE = threading.Event()


class FakePico(BaseHTTPRequestHandler):
    def do_GET(self):
        SEEN.append(self.path)
        if self.path == "/status":
            HELD_AT.append(time.perf_counter())
            RELEASE.wait(timeout=5)
            code, kind, body = 200, "application/json", STATUS
        elif self.path.startswith("/cmd?go=bogus"):
            code, kind, body = 400, "text/plain", "unknown go"
        else:
            code, kind, body = 200, "text/plain", "ok"
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


def running(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def fetch(port, path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def pico():
    SEEN.clear()
    HELD_AT.clear()
    RELEASE.clear()
    server = running(ThreadingHTTPServer(("127.0.0.1", 0), FakePico))
    yield server.server_address[1]
    server.shutdown()


def test_the_brain_gets_the_picos_own_replies_and_the_log_keeps_them(pico, tmp_path):
    log = tmp_path / "flight.jsonl"
    proxy = running(make_proxy("127.0.0.1:0", f"127.0.0.1:{pico}", log))
    port = proxy.server_address[1]

    assert fetch(port, "/cmd?go=forward&speed=0.6") == (200, "ok")
    replies, sent = [], time.perf_counter()
    brain = threading.Thread(target=lambda: replies.append(fetch(port, "/status")))
    brain.start()
    while not HELD_AT:
        assert time.perf_counter() - sent < 5, "the Pico never got /status"
    held_ms = (time.perf_counter() - HELD_AT[0]) * 1000
    RELEASE.set()
    brain.join()
    brain_wait_ms = (time.perf_counter() - sent) * 1000
    assert replies == [(200, STATUS)]
    assert fetch(port, "/cmd?go=bogus") == (400, "unknown go")
    proxy.shutdown()
    proxy.server_close()

    assert SEEN == ["/cmd?go=forward&speed=0.6", "/status", "/cmd?go=bogus"]
    got = lines(log)
    assert [(g["path"], g["query"], g["status_code"], g["body"]) for g in got] == [
        ("/cmd", {"go": "forward", "speed": "0.6"}, 200, "ok"),
        ("/status", {}, 200, STATUS),
        ("/cmd", {"go": "bogus"}, 400, "unknown go"),
    ]
    assert 0 <= got[0]["t"] <= got[1]["t"] <= got[2]["t"] < 5
    assert held_ms <= got[1]["rtt_ms"] <= brain_wait_ms
    assert all(g["rtt_ms"] >= 0 for g in got)


def test_a_pico_that_never_answers_is_logged_as_lost(tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        dead = s.getsockname()[1]
    log = tmp_path / "flight.jsonl"
    proxy = running(make_proxy("127.0.0.1:0", f"127.0.0.1:{dead}", log, timeout=0.3))

    code, _ = fetch(proxy.server_address[1], "/cmd?go=stop")
    proxy.shutdown()
    proxy.server_close()

    assert code != 200
    [got] = lines(log)
    assert (got["path"], got["query"], got["status_code"], got["body"]) == ("/cmd", {"go": "stop"}, 0, "")
