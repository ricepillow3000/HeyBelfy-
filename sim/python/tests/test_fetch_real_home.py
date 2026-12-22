import csv
import io
import json
import pathlib
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import fetch_real_home as F
import pytest

HEADER = ["site_id", "apartment_id", *F.KEEP]


def _row(site, apt, usage="ROOM"):
    return [str(site), apt, "area", "ROOM", "POLYGON ((0 0, 1 0, 1 1, 0 0))", "2.6", "0", "1", "2", usage]


def _zip(rows):
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([HEADER, *rows])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=0) as z:
        z.writestr("swiss-dwellings-v3.0.0/", "")
        z.writestr("swiss-dwellings-v3.0.0/geometries.csv", text.getvalue().encode("utf-8"))
        z.writestr("swiss-dwellings-v3.0.0/simulations.csv", b"x" * 70000, zipfile.ZIP_STORED)
    return buf.getvalue()


class _Handler(BaseHTTPRequestHandler):
    body, honor_range, delay = b"", True, 0.0

    def log_message(self, *a):
        pass

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()

    def do_GET(self):
        time.sleep(self.delay)
        a, b = (int(x) for x in self.headers["Range"].split("=")[1].split("-"))
        b = min(b, len(self.body) - 1)
        if self.honor_range:
            part = self.body[a:b + 1]
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {a}-{b}/{len(self.body)}")
        else:
            part = self.body
            self.send_response(200)
        self.send_header("Content-Length", str(len(part)))
        self.end_headers()
        self.wfile.write(part)


@pytest.fixture
def serve(monkeypatch):
    servers = []

    def start(rows, honor_range=True, delay=0.0):
        handler = type("H", (_Handler,), {"body": _zip(rows), "honor_range": honor_range, "delay": delay})
        srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        monkeypatch.setattr(F, "URL", f"http://127.0.0.1:{srv.server_address[1]}/z.zip")
        monkeypatch.setattr(F, "CHUNK", 4096)
        monkeypatch.setattr(F, "MAX_BYTES", 1 << 20)

    yield start
    for srv in servers:
        srv.shutdown()


A = "a" * 32


def test_a_server_that_ignores_range_is_refused(serve):
    serve([_row(85, A)], honor_range=False)
    with pytest.raises(OSError, match="206"):
        F.rows_for(85, A)


def test_rows_split_by_another_site_all_come_back(serve):
    serve([_row(85, A, "ONE")] + [_row(90, "b" * 32)] * 200 + [_row(85, A, "TWO"), _row(91, "c" * 32)])
    assert [r["unit_usage"] for r in F.rows_for(85, A)] == ["ONE", "TWO"]


def test_the_last_site_in_the_file_is_found(serve):
    serve([_row(1, "b" * 32), _row(85, A, "LAST")])
    assert [r["unit_usage"] for r in F.rows_for(85, A)] == ["LAST"]


def test_hitting_the_byte_cap_before_the_end_fails_loudly(serve, monkeypatch):
    serve([_row(85, A)] + [_row(90, "b" * 32)] * 200)
    monkeypatch.setattr(F, "MAX_BYTES", 256)
    with pytest.raises(LookupError, match="cap"):
        F.rows_for(85, A)


def test_accents_split_across_reads_survive(serve, monkeypatch):
    usage = "aü€" * 300
    serve([_row(85, A, usage), _row(90, "b" * 32)])
    monkeypatch.setattr(F, "CHUNK", 128)
    assert F.rows_for(85, A)[0]["unit_usage"] == usage


def test_a_stalled_server_times_out(serve, monkeypatch):
    serve([_row(85, A), _row(90, "b" * 32)], delay=3.0)
    monkeypatch.setattr(F, "TIMEOUT", 0.5, raising=False)
    start = time.monotonic()
    with pytest.raises(OSError):
        F.rows_for(85, A)
    assert time.monotonic() - start < 2.5


def test_a_crash_while_writing_keeps_the_old_file(tmp_path, monkeypatch):
    out = tmp_path / "home.json"
    out.write_text("old", encoding="utf-8")
    monkeypatch.setattr(F, "rows_for", lambda site, apt: [{"geometry": "POLYGON"}])
    monkeypatch.setattr("sys.argv", ["fetch_real_home.py", "--site", "85", "--apartment", A, "--out", str(out)])
    real = pathlib.Path.write_text

    def half(self, data, *a, **k):
        real(self, data[:10], *a, **k)
        raise OSError("disk full")

    monkeypatch.setattr(pathlib.Path, "write_text", half)
    with pytest.raises(OSError):
        F.main()
    assert out.read_text(encoding="utf-8") == "old"
    monkeypatch.setattr(pathlib.Path, "write_text", real)
    F.main()
    assert json.loads(out.read_text(encoding="utf-8"))["rows"] == [{"geometry": "POLYGON"}]
