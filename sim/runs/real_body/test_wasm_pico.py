import json
import pathlib
import socket
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

import pretend_pico
from chirp_fft import measure
from compare import LIMITS, load, twin
from flight_log import make_proxy
from pretend_pico import CHIRP, PAGE, tunes
from test_pretend_pico import Bench
from twin_flight import fly, held
from wasm_pico import Firmware, build, serve

SHORT = [(0.3, "hello"), *held("forward", 3.0, 3.6), (3.8, "fly"), (4.0, "stop")]


@pytest.fixture(scope="session")
def wasm(tmp_path_factory):
    return build(tmp_path_factory.mktemp("wasm_pico"))


@pytest.fixture
def firmware(wasm):
    made = []

    def make(unplugged=()):
        made.append(Firmware(wasm, unplugged))
        return made[-1]
    yield make
    for f in made:
        f.close()


@pytest.fixture
def served(firmware):
    made = []

    def make(unplugged=()):
        made.append(serve(firmware(unplugged), 0))
        return f"http://127.0.0.1:{made[-1].server_port}"
    yield make
    for server in made:
        server.off.set()
        server.shutdown()


def get(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as answer:
            return answer.status, answer.headers, answer.read().decode()
    except urllib.error.HTTPError as answer:
        return answer.code, answer.headers, answer.read().decode()


def test_her_real_code_answers_over_http_like_the_board(served):
    url = served(unplugged=(1,))
    code, head, body = get(url + "/cmd?go=forward")
    assert (code, head["Content-Type"], head["Access-Control-Allow-Origin"], body) == (200, "text/plain", "*", "ok")
    code, head, body = get(url + "/cmd?go=fly")
    assert (code, head["Access-Control-Allow-Origin"], body) == (400, None, "unknown go")
    code, head, body = get(url + "/status")
    look = json.loads(body)
    assert (code, head["Content-Type"], head["Access-Control-Allow-Origin"]) == (200, "application/json", "*")
    assert (look["mode"], look["tof_ok"], look["angled_mm"], look["battery_v"]) == ("manual", [1, 0], 9999, 0)
    assert get(url + "/")[2] == PAGE
    code, head, body = get(url + "/nest")
    assert (code, head["Content-Type"], body) == (404, "text/html", "Not found: /nest")


def test_her_real_code_keeps_time_so_a_dropped_laptop_lands_her(served):
    url = served()
    get(url + "/cmd?go=forward")
    deadline = time.monotonic() + 5
    while json.loads(get(url + "/status")[2])["mode"] != "idle":
        assert time.monotonic() < deadline, "she kept flying with no word from the laptop"


def test_the_pretend_pico_drives_her_buzzer_pin_exactly_like_her_real_code(firmware):
    real, pretend = firmware(), Bench()
    try:
        for ms, go in ((1000, "hello"), (2000, "chirp"), (3000, None)):
            real.until(ms)
            pretend.run(ms - pretend.ms)
            if go:
                real.ask("/cmd", {"go": go})
                pretend.get(f"/cmd?go={go}")
        pin = real.pin()
        assert pin == pretend.pico.buzzer.events
        assert tunes(pin) == [CHIRP] * 3
    finally:
        pretend.server.shutdown()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_the_same_trip_through_flight_log_gets_the_same_answers_from_the_pretend_pico_and_her_real_code(wasm, tmp_path, monkeypatch):
    monkeypatch.setattr(pretend_pico, "winsound", None)
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw["wifi_loss_rate"]["value"] = 0.0
    body = tmp_path / "body.json"
    body.write_text(json.dumps(raw), encoding="utf-8")
    port, wav = free_port(), tmp_path / "chirp.wav"
    args = ["--port", str(port), "--seconds", "9", "--body", str(body), "--wav", str(wav)]
    pretend = threading.Thread(target=pretend_pico.main, args=(args,), daemon=True)
    pretend.start()
    deadline = time.monotonic() + 20
    while True:
        try:
            get(f"http://127.0.0.1:{port}/status", timeout=1)
            break
        except OSError:
            assert time.monotonic() < deadline, "the pretend Pico never came up"
    real = serve(Firmware(wasm, (1,)), 0)
    logs = []
    try:
        for name, to in (("pretend", f"127.0.0.1:{port}"), ("firmware", f"127.0.0.1:{real.server_port}")):
            proxy = make_proxy("127.0.0.1:0", to, tmp_path / f"{name}.jsonl")
            threading.Thread(target=proxy.serve_forever, daemon=True).start()
            fly(f"127.0.0.1:{proxy.server_port}", SHORT, 4.5)
            proxy.shutdown()
            proxy.server_close()
            logs.append(load(tmp_path / f"{name}.jsonl")[0])
    finally:
        real.off.set()
        real.shutdown()
    pretend.join()
    result = twin(*logs)
    assert {key: check(result[key]) for _, key, _, _, check in LIMITS} == {key: True for _, key, *_ in LIMITS}, result
    heard = measure(wav)
    assert [hz for hz, _ in heard] == pytest.approx([hz for hz, _ in CHIRP], rel=0.01)
    assert all(ms - 3 <= got <= ms + 20 for (_, ms), (_, got) in zip(CHIRP, heard))
