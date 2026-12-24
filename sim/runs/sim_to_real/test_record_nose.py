import json
import pathlib
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
PAGE = (HERE / "SIM_OR_REAL.md").read_text(encoding="utf-8")
ODD = [b"null", b"[]", b"{}", b"hello", b'{"forward_mm":812,"tof_ok":null}', b'{"forward_mm":812,"tof_ok":[]}', b'{"forward_mm":null,"tof_ok":[1,0]}']
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body")]

import pretend_pico
import record_nose
from twin_room import Room


@pytest.fixture
def pretend():
    mess = {**pretend_pico.settings(), "wifi_delay_ms": 2, "wifi_loss_rate": 0.0}
    asked = []
    pico = pretend_pico.Pico(lambda: 100 * len(asked), Room(lambda: 0), np.random.default_rng(1), mess)
    answer = pico.answer

    def listening(path, args):
        asked.append((path, args))
        pico.loop()
        return answer(path, args)
    pico.answer = listening
    server = pretend_pico.serve(pico, mess, 0)
    yield f"127.0.0.1:{server.server_port}", asked, pico
    server.off.set()
    server.shutdown()


@pytest.fixture(autouse=True)
def pretend_clock(monkeypatch):
    now = [0.0]

    def sleep(seconds):
        now[0] += seconds
    monkeypatch.setattr(record_nose, "time", SimpleNamespace(perf_counter=lambda: now[0], sleep=sleep, strftime=time.strftime))
    monkeypatch.setattr(record_nose, "TIMEOUT_S", 60)
    monkeypatch.setattr(record_nose, "FIND_S", 60)
    return now


@pytest.fixture
def board():
    servers = []

    def start(body):
        class Board(BaseHTTPRequestHandler):
            server_version, sys_version = "", ""

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass
        servers.append(ThreadingHTTPServer(("127.0.0.1", 0), Board))
        threading.Thread(target=servers[-1].serve_forever, daemon=True).start()
        return f"127.0.0.1:{servers[-1].server_port}"
    yield start
    for server in servers:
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


def obeying(words):
    return re.search(r"about (\d+)|$", words)[1] or ""


def test_a_long_silence_means_doing_the_spot_again_and_a_short_one_is_kept(pretend, tmp_path, monkeypatch, capsys):
    calls = []

    def ask(url, timeout):
        calls.append(url)
        lost, nose = 60 <= len(calls) < 120, int(not 6 <= len(calls) < 60)
        return (0, "text/plain", b"") if lost else (200, "application/json", b'{"forward_mm":812,"tof_ok":[%d,0]}' % nose)
    monkeypatch.setattr(record_nose, "ask_pico", ask)
    monkeypatch.setattr("builtins.input", obeying)
    record_nose.main(["--to", pretend[0], "--out", str(tmp_path), "--seconds", "6"])
    assert capsys.readouterr().out.count("do this spot again") == 2
    loaded = [record_nose.load(f) for f in sorted(tmp_path.iterdir())]
    assert len(loaded) == 10 and all(len(lines) == 60 for _, lines in loaded)
    assert [sum(r["status_code"] == 0 for r in lines) for _, lines in loaded] == [11] + [0] * 9
    assert all(json.loads(r["body"])["tof_ok"][0] for _, lines in loaded for r in lines if r["status_code"])


def test_a_laptop_that_fell_asleep_means_doing_the_spot_again(pretend, pretend_clock, tmp_path, monkeypatch, capsys):
    calls = []

    def ask(url, timeout):
        calls.append(url)
        if len(calls) == 20:
            pretend_clock[0] += 3600
        return 200, "application/json", b'{"forward_mm":812,"tof_ok":[1,0]}'
    monkeypatch.setattr(record_nose, "ask_pico", ask)
    monkeypatch.setattr("builtins.input", obeying)
    record_nose.main(["--to", pretend[0], "--out", str(tmp_path), "--seconds", "6"])
    assert capsys.readouterr().out.count("do this spot again") == 1
    loaded = [record_nose.load(f) for f in sorted(tmp_path.iterdir())]
    assert len(loaded) == 10 and all(lines[-1]["t"] < 6 for _, lines in loaded)


@pytest.mark.parametrize("odd", ODD)
def test_an_odd_answer_at_the_start_is_not_belfy(board, tmp_path, odd):
    with pytest.raises(SystemExit, match="can't find Belfy"):
        record_nose.main(["--to", board(odd), "--out", str(tmp_path)])


@pytest.mark.parametrize("odd", ODD)
def test_an_odd_answer_is_kept_as_it_came_and_too_many_mean_doing_the_spot_again(pretend, tmp_path, monkeypatch, capsys, odd):
    calls = []

    def ask(url, timeout):
        calls.append(url)
        return 200, "application/json", odd if len(calls) in {3, *range(20, 80)} else b'{"forward_mm":812,"tof_ok":[1,0]}'
    monkeypatch.setattr(record_nose, "ask_pico", ask)
    monkeypatch.setattr("builtins.input", obeying)
    record_nose.main(["--to", pretend[0], "--out", str(tmp_path), "--seconds", "1.5"])
    first, *_ = (record_nose.load(f)[1] for f in sorted(tmp_path.iterdir()))
    assert first[2]["body"] == odd.decode() and "She answered 14 of 15 times" in capsys.readouterr().out
    calls.clear()
    monkeypatch.setattr(record_nose, "WALLS_CM", (80,))
    record_nose.main(["--to", pretend[0], "--out", str(tmp_path / "long"), "--seconds", "9"])
    assert capsys.readouterr().out.count("do this spot again") == 1


@pytest.mark.parametrize(("body", "words"), [
    (b'{"forward_mm":812,"tof_ok":[1,0]}', "The tape says 80 cm, her nose says 81.2 cm."),
    (b'{"forward_mm":9999,"tof_ok":[1,0]}', "The tape says 80 cm, her nose says no number."),
])
def test_it_shows_her_reading_beside_the_tape(board, tmp_path, monkeypatch, capsys, body, words):
    monkeypatch.setattr("builtins.input", obeying)
    monkeypatch.setattr(record_nose, "WALLS_CM", (80,))
    record_nose.main(["--to", board(body), "--out", str(tmp_path), "--seconds", "0.2"])
    assert words in capsys.readouterr().out


def test_he_is_told_the_box_has_to_be_taller_than_her_nose(pretend, tmp_path, monkeypatch):
    heard = []

    def listening(words):
        heard.append(words)
        return obeying(words)
    monkeypatch.setattr("builtins.input", listening)
    monkeypatch.setattr(record_nose, "WALLS_CM", (80,))
    record_nose.main(["--to", pretend[0], "--out", str(tmp_path), "--seconds", "0.1"])
    needed = f"{record_nose.BOX_ABOVE_CM} cm above her nose"
    assert [needed in words for words in heard] == [False, True] and needed in PAGE


def test_both_lines_to_paste_use_full_paths():
    lines = [line.split() for line in re.findall(r"`([^`]+\.py[^`]*)`", PAGE)]
    assert [pathlib.PureWindowsPath(script).name for _, script, *_ in lines] == ["record_nose.py", "judge_real.py"]
    assert all(pathlib.PureWindowsPath(part).is_absolute() for line in lines for part in line)


def test_an_address_pasted_with_a_command_still_only_reads(pretend, tmp_path, monkeypatch):
    address, asked, _ = pretend
    monkeypatch.setattr("builtins.input", obeying)
    record_nose.main(["--to", f"http://{address}/cmd?go=wander&x=", "--out", str(tmp_path), "--seconds", "0.1"])
    assert {path for path, _ in asked} == {"/status"} and len(list(tmp_path.iterdir())) == 10


def test_inches_are_asked_again(monkeypatch):
    typed(monkeypatch, "31.5", "80,5", "80.5")
    assert record_nose.typed_cm("about 80 cm", 80) == 80.5


def test_enter_pressed_too_early_does_not_start_the_next_spot(monkeypatch):
    keys = ["\r", "\r"]

    class Keyboard:
        kbhit = staticmethod(lambda: bool(keys))
        getwch = staticmethod(lambda: keys.pop())
    monkeypatch.setattr(record_nose, "msvcrt", Keyboard)
    typed(monkeypatch, "now")
    assert record_nose.asked("Press Enter: ") == "now" and not keys


def test_a_board_that_is_not_python_is_the_real_one(board, tmp_path, monkeypatch):
    typed(monkeypatch, "80", "", "110", "", "140", "", "180", "", "240", "")
    record_nose.main(["--to", board(b'{"mode":"idle","forward_mm":812,"tof_ok":[1,0]}'), "--out", str(tmp_path), "--seconds", "0.1"])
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
