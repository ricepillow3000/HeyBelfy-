import json
import pathlib
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body")]

import pretend_pico
import record_nose
from twin_room import Room


@pytest.fixture
def pretend():
    mess = {**pretend_pico.settings(), "wifi_delay_ms": 2, "wifi_loss_rate": 0.0}
    start = time.monotonic()

    def clock():
        return int((time.monotonic() - start) * 1000)
    pico = pretend_pico.Pico(clock, Room(clock), np.random.default_rng(1), mess)
    asked, answer = [], pico.answer

    def listening(path, args):
        asked.append((path, args))
        pico.loop()
        return answer(path, args)
    pico.answer = listening
    server = pretend_pico.serve(pico, mess, 0)
    yield f"127.0.0.1:{server.server_port}", asked, pico
    server.off.set()
    server.shutdown()


def typed(monkeypatch, *answers):
    left = list(answers)
    monkeypatch.setattr("builtins.input", lambda words="": left.pop(0))


def test_a_whole_session_saves_ten_pretend_spots_and_only_ever_reads(pretend, tmp_path, monkeypatch):
    address, asked, pico = pretend
    typed(monkeypatch, "81", "", "110.5", "", "abc", "140", "", "180", "", "240", "")
    record_nose.main(["--to", address, "--out", str(tmp_path), "--seconds", "0.5"])
    files = sorted(tmp_path.iterdir())
    assert len(files) == 10 and all(f.name.startswith("pretend_") and f.suffix == ".jsonl" for f in files)
    loaded = [record_nose.load(f) for f in files]
    assert [n["true_mm"] for n, _ in loaded] == [810, 810, 1105, 1105, 1400, 1400, 1800, 1800, 2400, 2400]
    assert [n["box"] for n, _ in loaded] == [False, True] * 5
    assert {n["kind"] for n, _ in loaded} == {"pretend"}
    for _, lines in loaded:
        assert len(lines) == 5
        assert all(json.loads(r["body"])["forward_mm"] == 1500 for r in lines)
        assert all(r["body"].startswith('{"mode":"idle","forward_mm":1500,"angled_mm":9999,') for r in lines)
    assert set(map(str, asked)) == {str(("/status", {}))}
    assert pico.mode == "idle" and max(map(abs, pico.power)) == 0


def test_a_board_that_is_not_python_is_the_real_one(tmp_path, monkeypatch):
    class Board(BaseHTTPRequestHandler):
        server_version, sys_version = "", ""

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"mode":"idle","forward_mm":812,"tof_ok":[1,0]}')

        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Board)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    typed(monkeypatch, "80", "", "110", "", "140", "", "180", "", "240", "")
    record_nose.main(["--to", f"127.0.0.1:{server.server_port}", "--out", str(tmp_path), "--seconds", "0.1"])
    server.shutdown()
    assert {record_nose.load(f)[0]["kind"] for f in tmp_path.iterdir()} == {"real"}
    assert all(f.name.startswith("real_") for f in tmp_path.iterdir())


def test_no_belfy_or_a_dead_nose_stops_before_anything_is_saved(pretend, tmp_path):
    address, _, pico = pretend
    with pytest.raises(SystemExit, match="can't find Belfy"):
        record_nose.main(["--to", "127.0.0.1:9", "--out", str(tmp_path / "a")])
    pico.tof_ok[0] = False
    with pytest.raises(SystemExit, match="nose sensor"):
        record_nose.main(["--to", address, "--out", str(tmp_path / "b")])
    assert not list(tmp_path.iterdir())


def test_a_recording_cut_short_is_never_mistaken_for_a_whole_one(tmp_path):
    def cut():
        yield {"t": 0.0}
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        record_nose.save(tmp_path / "real_x.jsonl", {"kind": "real"}, cut())
    assert not list(tmp_path.glob("*.jsonl"))


def test_it_never_writes_over_a_recording(tmp_path):
    path = tmp_path / "real_x.jsonl"
    record_nose.save(path, {"kind": "real"}, [{"t": 1}])
    with pytest.raises(FileExistsError):
        record_nose.save(path, {"kind": "real"}, [{"t": 2}])
    assert record_nose.load(path) == ({"kind": "real"}, [{"t": 1}])


def test_a_lost_answer_is_kept_as_lost():
    now = [0.0]
    answers = iter([(200, "application/json", b"{}"), (0, "text/plain", b"")])

    def ask(path):
        assert path == "/status"
        now[0] += 0.03
        return next(answers)

    def wait(seconds):
        now[0] += seconds
    first, second = record_nose.record(ask, lambda: now[0], wait, 0.2, 0.1)
    assert (first["status_code"], first["body"], first["rtt_ms"], first["t"]) == (200, "{}", 30.0, 0.0)
    assert (second["status_code"], second["body"], second["t"]) == (0, "", 0.1)
