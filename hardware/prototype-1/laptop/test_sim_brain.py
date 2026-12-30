import itertools
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest
import sim_brain
from sim_brain import BRAIN, REPO, TICK, Body, Brain, Pilot, words

FAR = {"mode": "manual", "forward_mm": 9999, "angled_mm": 9999, "tof_ok": [1, 1]}
NO_LEFT = {**FAR, "tof_ok": [1, 0]}
ALWAYS_FORWARD = SimpleNamespace(reset=lambda: None, observe=lambda look: look, pick=lambda look: 1)
BOARD_STOPS_AFTER_S = 0.5
CHIP = (REPO / "hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino").read_text(encoding="utf-8")
TIRED = {**FAR, "mode": "idle", "why": re.search(r'FLIGHT_MS\) stopFor\("(.+)"\)', CHIP)[1]}


@pytest.fixture
def pico(monkeypatch):
    monkeypatch.setattr(sim_brain, "WAITS_S", (3, 3), raising=False)
    body = SimpleNamespace(state=dict(FAR), heard=[], quiet=False, cut_short=False, lost=0, on_status=lambda: None)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if body.lost:
                body.lost -= 1
                self.rfile.read()
                return
            if self.path.startswith("/cmd"):
                body.heard.append(self.path.split("go=")[1])
            else:
                body.on_status()
            if body.quiet:
                return
            answer = json.dumps(body.state).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(answer) + body.cut_short))
            self.end_headers()
            self.wfile.write(answer)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    body.host = f"127.0.0.1:{server.server_port}"
    yield body
    server.shutdown()
    server.server_close()


def fly(pilot, log, brain=None):
    flying = threading.Thread(target=pilot.fly_until_closed, args=(brain or Brain(BRAIN), log), daemon=True)
    flying.start()
    flying.join(30)
    assert not flying.is_alive()
    return [line.split("\t") for line in log.read_text().splitlines()] if log.exists() else []


def play(pico, pilot, states):
    """Give one state per look, close the window after the last, and say what she sent after each look."""
    left, sent = iter(states), []

    def on_status():
        sent.append(len(pico.heard))
        state = next(left, None)
        if state is None:
            pilot.closing.set()
        else:
            pico.state = state

    pico.on_status = on_status
    return lambda: [pico.heard[a:b] for a, b in itertools.pairwise(sent)]


@pytest.mark.parametrize("trouble", ["quiet", "cut_short"])
def test_one_missed_answer_is_forgiven_and_after_two_she_forgets_the_old_reading(pico, trouble):
    body = Body(pico.host)
    assert body.news is None
    pico.state["forward_mm"] = 420
    body.poll()
    assert body.news["forward_mm"] == 420
    setattr(pico, trouble, True)
    body.poll()
    assert body.news["forward_mm"] == 420
    body.poll()
    assert body.news is None


def test_her_looks_are_the_real_readings_how_they_changed_and_her_last_move(pico):
    pilot = Pilot(Body(pico.host), flaps=False, tick=0)
    pico.state = {"forward_mm": 1700, "angled_mm": 9999, "tof_ok": [1, 1]}
    assert pilot.sense()[0] == pytest.approx([0.425, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    pilot.send(3)
    pico.state = {"forward_mm": 1650, "angled_mm": 30, "tof_ok": [1, 1]}
    assert pilot.sense()[0] == pytest.approx([0.4125, 0.0075, -0.5, -1, 0, 0, 0, 1, 0, 1])


def test_flaps_stay_off_unless_asked(pico):
    for flaps in (False, True):
        pilot = Pilot(Body(pico.host), flaps=flaps)
        for move in range(5):
            pilot.send(move)
        assert pico.heard == (["stop", "forward", "back", "left", "right"] if flaps else [])


def test_she_picks_moves_as_often_as_she_did_in_training():
    assert json.loads(BRAIN.read_text())["tick_s"] == pytest.approx(TICK)
    assert Pilot(Body("nowhere"), flaps=False).tick == TICK


@pytest.mark.parametrize("tof_ok", [[0, 1], [0, 0]])
def test_a_dead_front_sensor_grounds_her_until_it_works_and_then_she_starts_fresh(pico, tmp_path, tof_ok):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    dead = {**FAR, "tof_ok": tof_ok}
    sent = play(pico, pilot, [FAR, FAR, dead, dead, dead, FAR, FAR])
    log = fly(pilot, tmp_path / "trip.log")
    after = sent()
    assert after[2:5] == [["stop"]] * 3
    assert all(len(after[i]) == 1 for i in (0, 1, 5, 6))
    first_looks = [line[-1] for line in log if line[0] == "0"]
    assert first_looks == ["1 1 0 0 0 0 0 0 0 0"] * 2


def test_a_front_sensor_dead_from_the_start_means_no_flight(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    play(pico, pilot, [{**FAR, "tof_ok": [0, 1]}] * 4)
    assert fly(pilot, tmp_path / "trip.log") == []
    assert set(pico.heard) == {"stop"}


def test_a_missing_left_sensor_keeps_her_down_and_the_window_names_the_shut_wires(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    play(pico, pilot, [NO_LEFT] * 4)
    assert fly(pilot, tmp_path / "trip.log") == []
    assert set(pico.heard) == {"stop"}
    assert "left sensor" in words(pilot) and "SHUT" in words(pilot) and "--one-eye" in words(pilot)


@pytest.mark.parametrize("choice", [{}, {"one_eye": True}])
def test_a_left_sensor_that_dies_in_the_air_stops_her_until_it_is_back(pico, tmp_path, choice):
    pilot, said = Pilot(Body(pico.host), flaps=True, tick=0, **choice), []
    sent = play(pico, pilot, [FAR, FAR, NO_LEFT, NO_LEFT, NO_LEFT, FAR, FAR])
    give = pico.on_status
    pico.on_status = lambda: (said.append(words(pilot)), give())
    log = fly(pilot, tmp_path / "trip.log", ALWAYS_FORWARD)
    assert sent() == [["forward"]] * 2 + [["stop"]] * 3 + [["forward"]] * 2
    assert [line[0] for line in log].count("0") == 2
    assert all("left sensor died" in text for text in said[3:6])


def test_the_window_shows_what_her_board_is_really_doing(pico):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    pilot.sense()
    pilot.send(1)
    for mode in ("manual", "idle"):
        pico.state["mode"] = mode
        pilot.body.poll()
        assert f"her board: {mode}" in words(pilot)


def test_when_john_picks_one_eye_she_flies_and_sees_nothing_on_her_left(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0, one_eye=True)
    play(pico, pilot, [{**NO_LEFT, "forward_mm": 1700}] * 6)
    log = fly(pilot, tmp_path / "trip.log")
    assert len(log) >= 4
    assert all(line[-1].split()[:2] == ["0.425", "1"] for line in log)
    assert len(pico.heard) >= len(log)
    assert "left: no sensor" in words(pilot)


@pytest.mark.parametrize("asks, flights", [([True] * 2 + [False] * 2 + [True] * 4 + [False] * 2, 2), ([False] * 2 + [True] * 2 + [False] * 2, 1)])
def test_one_missed_status_keeps_her_flying_and_two_in_a_row_start_her_fresh(pico, tmp_path, asks, flights):
    quiet = iter(asks)
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)

    def on_status():
        pico.quiet = next(quiet, None)
        if pico.quiet is None:
            pilot.closing.set()

    pico.on_status = on_status
    log = fly(pilot, tmp_path / "trip.log", ALWAYS_FORWARD)
    assert [line[0] for line in log].count("0") == flights
    pico.heard = [go for go, _ in itertools.groupby(pico.heard)]
    assert pico.heard[-2 * flights:] == ["forward", "stop"] * flights and pico.heard.count("forward") == flights


def test_a_lost_request_is_sent_again(pico, monkeypatch):
    monkeypatch.setattr(sim_brain, "WAITS_S", (0.15, 3), raising=False)
    body = Body(pico.host)
    for ask in (body.poll, lambda: body.tell("forward")):
        pico.lost = 1
        ask()
    assert body.news and pico.heard == ["forward"]


def test_the_second_try_comes_before_her_board_stops_the_flaps():
    assert TICK + sim_brain.WAITS_S[0] < BOARD_STOPS_AFTER_S - 0.02


def test_closing_the_window_stops_her_without_waiting_for_the_next_look(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=True, tick=60)
    threading.Timer(0.5, pilot.closing.set).start()
    fly(pilot, tmp_path / "trip.log")
    assert pico.heard[-1] == "stop"


def test_closing_while_she_reads_her_sensors_sends_no_move_after_it(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    pico.on_status = pilot.closing.set
    fly(pilot, tmp_path / "trip.log")
    assert pico.heard == ["stop"]
    assert not (tmp_path / "trip.log").read_text()


def test_a_wall_ahead_changes_what_she_does(pico, tmp_path):
    flights = []
    for name, front in (("open", 9999), ("wall", 600)):
        pilot = Pilot(Body(pico.host), flaps=False, tick=0)
        play(pico, pilot, [{**FAR, "forward_mm": front}] * 20)
        flights.append([line[1] for line in fly(pilot, tmp_path / name)])
    assert flights[0] != flights[1]


def test_when_her_60_seconds_are_up_she_rests_6_s_and_flies_on(pico, tmp_path, monkeypatch):
    clock = SimpleNamespace(now=100.0, flown=0.0, still=0.0, looks=0)
    monkeypatch.setattr(sim_brain, "time", SimpleNamespace(monotonic=lambda: clock.now))
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)

    def on_status():
        clock.now += TICK
        clock.looks += 1
        if pico.heard and pico.heard[-1] != "stop":
            clock.flown, clock.still, pico.state = clock.flown + TICK, 0, FAR
        else:
            clock.still += TICK
        if clock.still > 5.7:
            clock.flown = 0
        if clock.flown > 60:
            pico.state = TIRED
        if clock.looks == 500:
            pilot.closing.set()

    pico.on_status = on_status
    log = fly(pilot, tmp_path / "trip.log", ALWAYS_FORWARD)
    told = [(go, len(list(same))) for go, same in itertools.groupby(pico.heard)]
    assert [go for go, _ in told] == ["forward", "stop"] * 3
    assert all(6 <= n * TICK <= 6.7 for _, n in told[1:4:2])
    shown = [line[-1].split()[4:9].index("1") for line in log[1:]]
    heard = [int(go == "forward") for go in pico.heard]
    assert [a for a, _ in itertools.groupby(shown)] == [1, 0] * 2 + [1]
    assert shown.count(0) == heard[:len(shown)].count(0) + 2


def test_an_old_note_about_60_seconds_does_not_hold_her_back(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=False, tick=0)
    play(pico, pilot, [TIRED] * 6)
    log = fly(pilot, tmp_path / "trip.log", ALWAYS_FORWARD)
    assert all(line[-1].split()[5] == "1" for line in log[1:])


def test_the_window_says_she_will_flap_again_by_herself(pico):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    for state in (FAR, TIRED):
        pico.state = state
        pilot.sense()
        pilot.send(1)
    assert "Resting" in words(pilot) and "flap again by herself" in words(pilot)


def test_only_her_60_seconds_make_her_rest(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    sent = play(pico, pilot, [FAR, {**FAR, "mode": "idle", "why": "told to stop"}, FAR, FAR])
    fly(pilot, tmp_path / "trip.log", ALWAYS_FORWARD)
    assert sent() == [["forward"]] * 4


def test_her_rest_is_longer_than_her_board_needs():
    needs, ramp = (float(re.search(name + r" = ([\d.]+)", CHIP)[1]) for name in ("REST_MS", "RAMP_PER_S"))
    assert sim_brain.REST_S > needs / 1000 + 1 / ramp + 0.1
