import http.client
import ipaddress
import json
import pathlib
import re
import sys
import threading

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware/prototype-1/laptop"), str(ROOT / "sim/runs/real_body")]

import chirp_wav
import fish
from chirp_fft import measure
from pretend_pico import Pico, serve, settings, tunes

INO = (ROOT / "hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino").read_text(encoding="utf-8")
HZ, MS = ([int(n) for n in re.search(rf"{name}\[\] = {{(.*?), 0}}", INO)[1].split(",")] for name in ("CHIRP_HZ", "CHIRP_MS"))
HER_CHIRP = tuple(zip(HZ, MS))


class Belfy:
    def __init__(self):
        calm = {**settings(), "buzzer_present": True, "wifi_loss_rate": 0, "wifi_delay_ms": 0}
        self.ms = 0
        self.pico = Pico(lambda: self.ms, None, np.random.default_rng(10_000), calm)
        self.server = serve(self.pico, calm, 0)
        self.host = f"127.0.0.1:{self.server.server_port}"
        self.asked, cmd = [], self.pico.cmd
        self.pico.cmd = lambda args: self.asked.append("&".join(f"{k}={v}" for k, v in args.items())) or cmd(args)
        self.heard()

    def heard(self):
        before = len(tunes(self.pico.buzzer.events))
        for _ in range(50):
            self.ms += 10
            self.pico.loop()
        return tunes(self.pico.buzzer.events)[before:]


@pytest.fixture
def belfy():
    her = Belfy()
    yield her
    her.server.shutdown()
    her.server.server_close()


@pytest.fixture
def pond(tmp_path, monkeypatch):
    monkeypatch.setattr(fish, "ANSWER_S", 60)
    made = []

    def make(host):
        made.append(fish.pond(host, 0, tmp_path / "fish.log"))
        threading.Thread(target=made[-1].serve_forever, args=(0.01,), daemon=True).start()
        return made[-1]
    yield make
    for server in made:
        server.shutdown()
        server.server_close()


def send(server, name="John", path="/fish", **headers):
    here = f"127.0.0.1:{server.server_port}"
    phone = http.client.HTTPConnection(here, timeout=60)
    phone.request("POST", path, name.encode(), {"Host": here, "Origin": f"http://{here}", **headers})
    answer = phone.getresponse()
    return answer.status, json.loads(answer.read())["say"]


def log(tmp_path):
    return [json.loads(line) for line in (tmp_path / "fish.log").read_text().splitlines()]


def test_a_fish_makes_her_play_the_chirp_in_her_real_code(belfy, pond, tmp_path):
    assert HER_CHIRP == ((1800, 40), (2400, 40), (2700, 60))
    code, say = send(pond(belfy.host))
    assert (code, belfy.heard()) == (200, [HER_CHIRP]) and "John" in say
    assert belfy.asked == ["go=chirp"]
    assert [(line["name"], line["answered"]) for line in log(tmp_path)] == [("John", True)]


def test_when_she_is_off_nobody_says_the_fish_landed(belfy, pond, tmp_path):
    belfy.server.shutdown()
    belfy.server.server_close()
    code, say = send(pond(belfy.host))
    assert code == 502 and "didn't hear back" in say
    assert [line["answered"] for line in log(tmp_path)] == [False]


@pytest.mark.parametrize("her_answer, code", [(True, 200), (False, 502)])
def test_a_log_that_cannot_be_saved_never_changes_what_the_friend_is_told(belfy, pond, tmp_path, capsys, her_answer, code):
    if not her_answer:
        belfy.pico.cmd = lambda args: (500, "text/plain", "no", True)
    (tmp_path / "fish.log").mkdir()
    assert send(pond(belfy.host))[0] == code
    assert len(belfy.heard()) == her_answer and "not saved" in capsys.readouterr().out


def test_only_a_yes_from_her_counts(belfy, pond):
    belfy.pico.cmd = lambda args: (200, "text/plain", "okay, this is some other gadget", True)
    assert send(pond(belfy.host))[0] == 502


@pytest.mark.parametrize("bad, code", [
    ({"name": "x" * 21}, 413), ({"Content-Length": "5000", "name": ""}, 413), ({"Content-Length": "-1", "name": ""}, 413),
    ({"Origin": "http://evil.example"}, 403), ({"Origin": "null"}, 403), ({"path": "/cmd?go=forward"}, 403),
    ({"Host": "evil.example", "Origin": "http://evil.example"}, 403)])
def test_bad_fish_never_reach_her(belfy, pond, tmp_path, bad, code):
    server = pond(belfy.host)
    assert send(server, **bad)[0] == code
    assert belfy.heard() == [] and not (tmp_path / "fish.log").exists()


def test_one_fish_every_two_seconds(belfy, pond, monkeypatch):
    server, now = pond(belfy.host), [100.0]
    monkeypatch.setattr(fish, "clock", lambda: now[0])
    codes = []
    for wait in (0, 1.9, 0.2):
        now[0] += wait
        codes.append(send(server)[0])
    assert codes == [200, 429, 200]


def test_a_sneaky_name_stays_one_log_line_and_plain_words(belfy, pond, tmp_path):
    send(pond(belfy.host), "<b>Al</b>\r\n\x1b[2J")
    assert [line["name"] for line in log(tmp_path)] == ["<b>Al</b> [2J"]
    page = (ROOT / "hardware/prototype-1/laptop/fish.html").read_text(encoding="utf-8")
    assert "textContent" in page and "innerHTML" not in page and "wasn't sent" not in page


def test_only_this_computer_can_open_it_unless_wifi_is_asked_for():
    alone, wifi = (ipaddress.ip_address(fish.settings(asked).listen) for asked in ([], ["--wifi"]))
    assert alone.is_loopback and wifi.is_unspecified


def test_the_film_sound_is_her_real_chirp(tmp_path):
    chirp_wav.main([str(tmp_path / "chirp.wav")])
    for (hz, ms), (want_hz, want_ms) in zip(measure(tmp_path / "chirp.wav"), HER_CHIRP, strict=True):
        assert abs(hz - want_hz) < 0.01 * want_hz and want_ms - 3 <= ms <= want_ms + 20
