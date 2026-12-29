import json
import pathlib
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from types import SimpleNamespace

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
FIRMWARE_TESTS = HERE.parents[2] / "hardware" / "prototype-1" / "firmware" / "tests"
LAPTOP = HERE.parents[2] / "hardware" / "prototype-1" / "laptop"
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(FIRMWARE_TESTS), str(LAPTOP)]

from test_belfy_pico import (
    CLIPPED,
    HARDWARE,
    MIN_RANGE,
    OUT_OF_RANGE,
    SIGMA,
    SIGNAL,
    SYNC,
    VALID,
    WRAPPED,
)

import pretend_pico
from belfy_remote import Belfy
from chirp_fft import measure
from pretend_pico import CHIRP, Pico, Speaker, World, chirp_in, serve, settings, tunes
from real_body import BODY, BODY_R, RealBodyEnv

pytest_plugins = ["test_belfy_pico"]
CALM = {**settings(), "front_present": True, "left_present": True, "buzzer_present": True, "flap_motors_present": True,
        "balloons_present": True, "battery_v": 0.0, "sensor_noise_m": 0.0, "sensor_dropout": 0.0,
        "sensor_broken_rate": 0.0, "sensor_wobble_deg": 0.0, "wifi_delay_ms": 0.0, "wifi_loss_rate": 0.0, "draft_m_s": 0.0}
NOSE = 2 - BODY["body_offsets_m"][0]
AHEAD = round((NOSE - BODY_R) * 1000)
STARTS = ("hold forward", "say wander")
FIRMWARE_SCRIPTS = [
    "hold forward run 3000 status",
    "say hello run 300 status",
    "say wander run 5000 status",
    "hold forward run 2000 release run 300 status run 300 status",
    "hold forward run 2000 release run 1100 status",
    *(f"{start} run 2000 status release wifi_off run 1100 status" for start in STARTS),
    *(f"{start} run 2000 status freeze {eye} run 1100 status" for start in STARTS for eye in (0, 1)),
    "hold forward run 2000 freeze 0 run 1100 thaw 0 run 2000 status",
    *(f"{start} run 2000 sees 0 {mm} {status} run 300 status" for start in STARTS
      for mm, status in ((0, VALID), (3000, HARDWARE), (3000, MIN_RANGE), (20, CLIPPED), (100, VALID))),
    f"hold forward run 2000 status sees 0 0 {VALID} run 2500 status",
    *(f"hold forward run 500 sees 0 0 {s} sees 1 0 {s} run 3000 status" for s in (SIGMA, SIGNAL, OUT_OF_RANGE, WRAPPED)),
    f"sees 0 1500 {VALID} run 200 sees 0 0 {SYNC} run 200 status",
    "unplug 0 hold forward run 3000 status",
]
MORE_SCRIPTS = [
    " ".join(["hold forward"] + ["run 70 status"] * 12),
    " ".join(["say hello"] + ["run 150 status"] * 20),
    "say wander run 61000 status",
    "hold back run 1000 status hold left run 1500 status hold right run 1500 status",
    f"hold forward run 1000 sees 0 700 {VALID} run 1000 status sees 1 600 {VALID} run 1000 status",
    f"hold forward run 1000 sees 1 300 {VALID} run 200 status run 1500 status",
    f"hold forward run 1000 sees 0 300 {VALID} run 200 status sees 0 3000 {VALID} run 1500 status",
    "say forward run 400 status say ping run 300 status run 300 status",
    "hold forward run 1000 release say stop run 20 status say chirp run 1000 status say fly run 100 status",
    "unplug 1 say wander run 2000 status",
    f"unplug 1 say wander run 2000 sees 0 850 {VALID} run 200 status say hello run 1500 status run 2000 status",
    "unplug 0 say wander run 2000 status",
    "say wander run 3000 say hello run 780 status run 400 status run 3000 status run 54000 status",
    "say wander run 2000 say hello run 500 say stop run 1000 status say hello run 4000 status",
    "hold forward run 59000 status run 10000 status release run 3000 hold forward run 1000 status release run 7000 hold forward run 1000 status",
    "battery 3.9 hold forward run 3000 status battery 0 run 2000 status battery 3.9 run 2000 status",
    "battery 3.9 hold forward run 3000 battery 6.6 run 400 battery 3.9 run 2000 status battery 6.6 run 2000 status",
    "battery 6.6 hold forward run 3000 status",
    "battery 3.3 say wander run 2000 status",
    "battery 3.3 run 300 battery 3.9 hold forward run 3000 status",
    "battery 3.6 hold forward run 3000 " + "battery 3.2 run 500 battery 3.6 run 500 " * 25 + "status",
    "battery 3.9 say hello run 4000 battery 0 run 2000 status",
]


class Zero:
    def integers(self, n):
        return 0

    def random(self):
        return 1.0


class Bench:
    """Drives the pretend Pico over HTTP the way the firmware's bench.cpp drives the real code: a loop every 10 ms, 5 ms to answer a request."""

    def __init__(self, mess=CALM, unplugged=(), place=None, rng=None, speaker=None, body_path=None):
        self.ms, self.held, self.go, self.next_send = 0, None, None, 0
        world = None
        if place:
            env = RealBodyEnv(air=mess["draft_m_s"], body_path=body_path)
            env.reset(seed=1)
            env.room, env.boxes = np.array([4.0, 4.0]), np.zeros((0, 4))
            env.pos, env.heading, env.vel = np.array(place[0], float), place[1], np.zeros(2)
            world = World(env, mess, np.random.default_rng(1))
        fitted = {"front_present": mess["front_present"] and 0 not in unplugged, "left_present": mess["left_present"] and 1 not in unplugged}
        self.ms = 530
        self.pico = Pico(lambda: self.ms, world, rng or Zero(), {**mess, **fitted}, speaker)
        self.server = serve(self.pico, mess, 0)
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def get(self, path, timeout=60):
        try:
            with urllib.request.urlopen(self.url + path, timeout=timeout) as answer:
                return answer.status, answer.headers, answer.read().decode()
        except urllib.error.HTTPError as answer:
            return answer.code, answer.headers, answer.read().decode()

    def status(self):
        return json.loads(self.get("/status")[2])

    def run(self, ms):
        end = self.ms + ms
        while self.ms < end:
            if self.held and self.ms >= self.next_send:
                self.go, self.next_send = self.held, self.ms + 150
            if self.go:
                self.ms += 5
                self.get(f"/cmd?go={self.go}")
                self.go = None
            self.pico.loop()
            self.ms += 10


@pytest.fixture
def bench():
    made = []

    def make(**kw):
        made.append(Bench(**kw))
        return made[-1]
    yield make
    for b in made:
        b.server.shutdown()


def play(bench, script):
    words = iter(script.split())
    unplugged, looks, b = [], [], None
    for word in words:
        if word == "unplug":
            unplugged.append(int(next(words)))
            continue
        b = b or bench(unplugged=unplugged)
        if word == "hold":
            b.held = next(words)
        elif word == "release":
            b.held = None
        elif word == "say":
            b.go = next(words)
        elif word == "run":
            b.run(int(next(words)))
        elif word == "status":
            looks.append(b.status())
        elif word == "wifi_off":
            b.pico.wifi_up = False
        elif word == "battery":
            b.pico.battery_pin = float(next(words))
        elif word in ("freeze", "thaw"):
            b.pico.eyes[int(next(words))].talking = word == "thaw"
        elif word == "sees":
            i, mm, status = (int(next(words)) for _ in range(3))
            b.pico.eyes[i].ranging = (mm, status)
        else:
            raise ValueError(word)
    return looks[0] if len(looks) == 1 else looks


@pytest.mark.parametrize("script", FIRMWARE_SCRIPTS + MORE_SCRIPTS)
def test_she_answers_every_bench_script_exactly_like_the_real_firmware(belfy, bench, script):
    assert play(bench, script) == belfy(script)


def test_her_routes_answer_like_the_firmware(bench):
    b = bench()
    code, head, page = b.get("/")
    assert code == 200 and head["Content-Type"] == "text/html" and head["Access-Control-Allow-Origin"] is None
    assert all(f"go('{go}')" in page for go in ("hello", "wander", "forward", "left", "right", "back", "stop"))
    code, head, body = b.get("/cmd?go=forward")
    assert (code, head["Content-Type"], head["Access-Control-Allow-Origin"], body) == (200, "text/plain", "*", "ok")
    for path in ("/cmd?go=fly", "/cmd", "/cmd?speed=0.5"):
        code, head, body = b.get(path)
        assert (code, body, head["Access-Control-Allow-Origin"]) == (400, "unknown go", None)
    code, head, body = b.get("/status")
    assert (code, head["Content-Type"], head["Access-Control-Allow-Origin"]) == (200, "application/json", "*")


@pytest.mark.parametrize("path", ["/nest", "/pos", "/world", "/status/", "/cmd/"])
def test_nothing_but_the_firmware_routes_answers_and_the_rest_get_the_real_web_servers_404(bench, path):
    code, head, body = bench().get(path)
    assert (code, head["Content-Type"], body) == (404, "text/html", f"Not found: {path}")


@pytest.mark.parametrize("query, left, right", [("go=forward&speed=0.3&x=0.2", 0.5, 0.1), ("go=back&speed=0.4", -0.4, -0.4),
                                                ("go=left", -0.6, 0.6), ("go=right&speed=2", 1.0, -1.0),
                                                ("go=forward&speed=0.5abc", 0.5, 0.5), ("go=forward&speed=", 0.0, 0.0)])
def test_speed_and_x_steer_her_like_the_firmware(bench, query, left, right):
    b = bench()
    for _ in range(10):
        b.get(f"/cmd?{query}")
        b.run(150)
    look = b.status()
    assert (look["power_left"], look["power_right"]) == (left, right)


def test_she_sees_the_room_through_her_two_sensors_only(bench):
    b = bench(place=((2.0, 2.0), 0.0))
    b.run(100)
    look = b.status()
    assert (look["forward_mm"], look["angled_mm"], look["tof_ok"]) == (AHEAD, round((NOSE / np.cos(np.radians(BODY["sensor2_left_deg"])) - BODY_R) * 1000), [1, 1])
    b = bench(place=((1.2, 1.2), np.pi / 4))
    b.run(100)
    assert b.status()["forward_mm"] == 9999


def test_an_unfitted_left_sensor_reports_like_the_firmware(bench):
    b = bench(mess={**CALM, "left_present": False}, place=((2.0, 2.0), 0.0))
    b.run(100)
    look = b.status()
    assert (look["forward_mm"], look["angled_mm"], look["tof_ok"]) == (AHEAD, 9999, [1, 0])


def test_some_broken_readings_count_as_a_wall(bench):
    b = bench(mess={**CALM, "sensor_broken_rate": 0.5}, place=((2.0, 2.0), 0.0))
    b.held = "forward"
    b.run(1000)
    look = b.status()
    assert look["mode"] == "manual" and look["escaping"] is True and look["power_left"] < 0


def test_only_broken_readings_keep_her_grounded(bench):
    b = bench(mess={**CALM, "sensor_broken_rate": 1.0}, place=((2.0, 2.0), 0.0))
    b.held = "forward"
    b.run(1000)
    look = b.status()
    assert (look["forward_mm"], look["angled_mm"], look["tof_ok"], look["mode"]) == (0, 0, [0, 0], "idle")
    assert look["power_left"] == look["power_right"] == 0


def test_dropouts_read_as_open_air(bench):
    b = bench(mess={**CALM, "sensor_dropout": 1.0}, place=((2.0, 2.0), 0.0))
    b.run(1000)
    look = b.status()
    assert (look["forward_mm"], look["angled_mm"], look["tof_ok"]) == (9999, 9999, [1, 1])


def readings(b, n=60):
    seen = []
    for _ in range(n):
        b.run(40)
        seen.append(b.status()["forward_mm"])
    return seen


def test_noise_and_wobble_shake_her_readings(bench):
    assert set(readings(bench(place=((2.0, 2.0), 0.0)))) == {AHEAD}
    noisy = readings(bench(mess={**CALM, "sensor_noise_m": 0.02}, place=((2.0, 2.0), 0.0)))
    assert 10 < statistics.stdev(noisy) < 30 and abs(statistics.mean(noisy) - AHEAD) < 10
    wobbly = readings(bench(mess={**CALM, "sensor_wobble_deg": 10.0}, place=((2.0, 2.0), 0.0)))
    assert len(set(wobbly)) > 5 and min(wobbly) >= AHEAD


@pytest.mark.parametrize("draft, moved", [(0.0, False), (0.05, True)])
def test_a_draft_carries_her_while_she_rests(bench, draft, moved):
    b = bench(mess={**CALM, "draft_m_s": draft}, place=((2.0, 2.0), 0.0))
    b.run(100)
    first = b.status()
    b.run(20_000)
    last = b.status()
    assert last["mode"] == "idle"
    assert (abs(last["forward_mm"] - first["forward_mm"]) + abs(last["angled_mm"] - first["angled_mm"]) > 100) == moved


def test_her_flaps_fly_her_toward_the_wall_until_the_reflex_backs_her_off(bench):
    b = bench(place=((2.0, 2.0), 0.0))
    b.held = "forward"
    b.run(100)
    start = b.status()["forward_mm"]
    b.run(10_000)
    assert b.status()["forward_mm"] < start - 100
    b.held = None
    b.run(6000)
    b.held = "forward"
    escaped = False
    for _ in range(60):
        b.run(1000)
        escaped |= b.status()["escaping"]
    assert escaped


def test_wifi_delay_slows_every_answer(bench):
    b = bench(mess={**CALM, "wifi_delay_ms": 300.0})
    start = time.monotonic()
    b.status()
    assert time.monotonic() - start >= 0.3


def test_a_lost_request_never_gets_an_answer(bench):
    b = bench(mess={**CALM, "wifi_loss_rate": 1.0}, rng=np.random.default_rng(1))
    with pytest.raises(OSError):
        b.get("/cmd?go=forward", timeout=0.3)


def test_another_body_file_flies_that_body(tmp_path, monkeypatch):
    values = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    values["balloon_diameter_in"]["value"] = 28
    path, flown = tmp_path / "body.json", []
    path.write_text(json.dumps(values), encoding="utf-8")
    monkeypatch.setattr(pretend_pico, "World", lambda env, *rest: flown.append(env) or World(env, *rest))
    monkeypatch.setattr(sys, "argv", ["pretend_pico.py", "--port", "0", "--seconds", "0.05", "--body", str(path)])
    pretend_pico.main()
    assert flown[0].radius == pytest.approx(28 * 0.0254 / 2 / 1.3110)


def test_she_chirps_the_ino_tune_when_she_wakes_and_when_told_hello_or_chirp(bench):
    heard = []
    b = bench(speaker=heard.append)
    b.run(300)
    for go in ("hello", "chirp", "forward", "stop", "ping"):
        b.go = go
        b.run(1000)
    assert heard == [CHIRP] * 3


def test_without_a_buzzer_her_pin_still_plays_but_nobody_hears_it(bench):
    heard = []
    b = bench(mess={**CALM, "buzzer_present": False}, speaker=heard.append)
    b.run(300)
    b.go = "hello"
    b.run(1000)
    assert heard == [] and tunes(b.pico.buzzer.events) == [CHIRP] * 2


def test_her_chirp_is_read_from_the_ino_and_never_typed_in():
    source = pathlib.Path(pretend_pico.__file__).read_text(encoding="utf-8")
    assert CHIRP and not any(re.search(rf"\b{hz}\b", source) for hz, _ in CHIRP)
    changed = re.sub(r"CHIRP_HZ\[\] = \{[^}]*\}", "CHIRP_HZ[] = {500, 900, 0}", pretend_pico.INO)
    changed = re.sub(r"CHIRP_MS\[\] = \{[^}]*\}", "CHIRP_MS[] = {70, 20, 0}", changed)
    assert chirp_in(changed) == ((500, 70), (900, 20))


def test_hey_belfy_from_the_laptop_plays_her_chirp_out_loud_and_into_a_wav(bench, tmp_path, monkeypatch):
    played = []
    monkeypatch.setattr(pretend_pico, "winsound", SimpleNamespace(SND_FILENAME=1, SND_ASYNC=2, PlaySound=lambda *a: played.append(a)))
    wav = tmp_path / "chirp.wav"
    b = bench(speaker=Speaker(wav))
    b.run(300)
    played.clear()
    Belfy(b.url.removeprefix("http://")).send(go="hello")
    deadline = time.monotonic() + 5
    while b.pico.mode != "hello":
        assert time.monotonic() < deadline, "her hello never came"
    b.run(300)
    assert played == [(str(wav), 3)]
    heard = measure(wav)
    assert [hz for hz, _ in heard] == pytest.approx([hz for hz, _ in CHIRP], rel=0.01)
    assert [ms for _, ms in heard] == pytest.approx([ms for _, ms in CHIRP], abs=3)


def test_missing_flap_motors_never_move_her_but_she_reports_flap_power_like_the_firmware(bench):
    b = bench(mess={**CALM, "flap_motors_present": False}, place=((2.0, 2.0), 0.0))
    b.held = "forward"
    b.run(100)
    start = b.status()["forward_mm"]
    b.run(10_000)
    look = b.status()
    assert look["forward_mm"] == start and look["power_left"] == look["power_right"] == 0.6


def test_without_balloons_she_sits_still_even_in_a_draft(bench):
    b = bench(mess={**CALM, "balloons_present": False, "draft_m_s": 0.05}, place=((2.0, 2.0), 0.0))
    b.run(100)
    first = b.status()
    b.run(20_000)
    last = b.status()
    assert (last["forward_mm"], last["angled_mm"]) == (first["forward_mm"], first["angled_mm"])


def test_a_low_battery_grounds_her_like_the_firmware(bench):
    b = bench(mess={**CALM, "battery_v": 3.3})
    b.held = "forward"
    b.run(1000)
    look = b.status()
    assert (look["mode"], look["battery_v"]) == ("idle", 3.3)


def moved(b):
    b.held = "forward"
    b.run(100)
    start = b.status()["forward_mm"]
    b.run(10_000)
    return b.status()["forward_mm"] != start


def drifted(b):
    b.run(100)
    start = b.status()["forward_mm"]
    b.run(20_000)
    return b.status()["forward_mm"] != start


def chirped(b):
    b.run(300)
    return b.heard == [CHIRP]


PARTS = [
    ("flap_motors_present", False, True, {}, moved),
    ("balloons_present", False, True, {"draft_m_s": 0.05}, drifted),
    ("front_present", False, True, {}, lambda b: (b.run(100), b.status()["tof_ok"][0])[1] == 1),
    ("left_present", False, True, {}, lambda b: (b.run(100), b.status()["tof_ok"][1])[1] == 1),
    ("buzzer_present", False, True, {}, chirped),
    ("battery_v", 0.0, 3.9, {}, lambda b: (b.run(100), b.status()["battery_v"])[1] == 3.9),
]


@pytest.mark.parametrize("part, without, fitted, room, sees_it", PARTS, ids=[p[0] for p in PARTS])
def test_adding_a_part_is_changing_its_one_entry(bench, part, without, fitted, room, sees_it):
    seen = []
    for value in (without, fitted):
        heard = []
        b = bench(mess={**CALM, **room, part: value}, place=((2.0, 2.0), 0.0), speaker=heard.append)
        b.heard = heard
        seen.append(sees_it(b))
    assert seen == [False, True]
