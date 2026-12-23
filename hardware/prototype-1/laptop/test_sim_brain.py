import itertools
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import pytest
from sim_brain import BRAIN, TICK, Body, Brain, Pilot

FAR = {"forward_mm": 9999, "angled_mm": 9999, "tof_ok": [1, 1]}


@pytest.fixture
def pico():
    body = SimpleNamespace(state=dict(FAR), heard=[], quiet=False, cut_short=False, on_status=lambda: None)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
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

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    body.host = f"127.0.0.1:{server.server_port}"
    yield body
    server.shutdown()
    server.server_close()


def fly(pilot, log):
    flying = threading.Thread(target=pilot.fly_until_closed, args=(Brain(BRAIN), log), daemon=True)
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
def test_one_missed_answer_and_she_forgets_the_old_reading(pico, trouble):
    body = Body(pico.host)
    assert body.news is None
    pico.state["forward_mm"] = 420
    body.poll()
    assert body.news["forward_mm"] == 420
    setattr(pico, trouble, True)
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


def test_with_only_her_front_sensor_she_flies_and_sees_nothing_on_her_left(pico, tmp_path):
    pilot = Pilot(Body(pico.host), flaps=True, tick=0)
    one_eye = {"forward_mm": 1700, "angled_mm": 9999, "tof_ok": [1, 0]}
    play(pico, pilot, [one_eye] * 6)
    log = fly(pilot, tmp_path / "trip.log")
    assert len(log) >= 4
    assert all(line[-1].split()[:2] == ["0.425", "1"] for line in log)
    assert len(pico.heard) >= len(log)


def test_she_flies_again_after_the_body_goes_quiet(pico, tmp_path):
    quiet = iter([True, False, False, True, False, False])
    pilot = Pilot(Body(pico.host), flaps=False, tick=0)

    def on_status():
        pico.quiet = next(quiet, None)
        if pico.quiet is None:
            pilot.closing.set()

    pico.on_status = on_status
    log = fly(pilot, tmp_path / "trip.log")
    assert [line[0] for line in log].count("0") == 2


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
