import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import numpy as np
import pytest
from sim_brain import BRAIN, FRONT, LEFT_FRONT, Body, Brain, Half, mix


@pytest.fixture
def pico():
    body = SimpleNamespace(state={"forward_mm": 9999, "angled_mm": 9999, "tof_ok": [1, 1]}, heard=[], quiet=False,
                           cut_short=False, on_ask=lambda: None, on_chirp=lambda: None)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/cmd"):
                body.heard.append(self.path.split("go=")[1].split("&")[0])
                if body.heard[-1] == "chirp":
                    body.on_chirp()
            quiet = body.quiet
            body.on_ask()
            if quiet:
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


def test_a_close_hand_shortens_only_the_two_real_feelers():
    look = np.ones(21, dtype=np.float32)
    mixed = mix(look, {"forward_mm": 300, "angled_mm": 700, "tof_ok": [1, 1]})
    assert mixed[FRONT] == pytest.approx(0.3)
    assert mixed[LEFT_FRONT] == pytest.approx(0.5)
    rest = np.delete(mixed, [FRONT, LEFT_FRONT])
    assert (rest == 1).all() and (look == 1).all()


def test_a_real_sensor_never_hides_a_sim_wall():
    look = np.full(21, 0.2, dtype=np.float32)
    assert (mix(look, {"forward_mm": 9999, "angled_mm": 1500, "tof_ok": [1, 1]}) == look).all()


def test_a_dead_sensor_is_ignored():
    look = np.ones(21, dtype=np.float32)
    assert (mix(look, {"forward_mm": 0, "angled_mm": 0, "tof_ok": [0, 0]}) == look).all()


def test_body_reads_the_pico_and_forgets_old_news(pico):
    now = [0.0]
    body = Body(pico.host, clock=lambda: now[0])
    assert body.latest() is None
    pico.state["forward_mm"] = 420
    body.poll()
    assert body.latest()["forward_mm"] == 420
    now[0] = 5.0
    assert body.latest() is None


def test_an_answer_cut_off_halfway_counts_as_no_answer(pico):
    pico.cut_short = True
    body = Body(pico.host)
    body.poll()
    assert body.latest() is None


def test_flaps_stay_off_unless_asked(pico):
    Half(Body(pico.host), flaps=False, seed=1).send(1)
    assert pico.heard == []
    half = Half(Body(pico.host), flaps=True, seed=1)
    half.body.poll()
    half.send(1)
    assert pico.heard == ["forward"]


@pytest.mark.parametrize("tof_ok", [[0, 1], [1, 0], [0, 0]])
def test_a_dead_sensor_keeps_the_real_flaps_stopped_until_it_works_again(pico, tof_ok):
    half = Half(Body(pico.host), flaps=True, seed=1)
    for pico.state["tof_ok"] in ([1, 1], tof_ok, [1, 1]):
        half.body.poll()
        half.send(1)
    assert pico.heard == ["forward", "stop", "forward"]


def test_no_fresh_news_keeps_the_real_flaps_stopped(pico):
    Half(Body(pico.host), flaps=True, seed=1).send(1)
    assert pico.heard == ["stop"]


def test_a_body_that_goes_quiet_stops_the_trip(pico):
    now = [0.0]
    half = Half(Body(pico.host, clock=lambda: now[0]), flaps=False, seed=1, tick=0)
    half.sense()
    pico.quiet, now[0] = True, 5.0
    with pytest.raises(ConnectionError):
        half.sense()


def test_she_keeps_trying_when_the_body_goes_quiet_before_and_during_a_trip(pico, tmp_path):
    now, quiet_next = [0.0], iter([False, True])
    pico.quiet = True
    half = Half(Body(pico.host, clock=lambda: now[0]), flaps=False, seed=1, tick=0)

    def on_ask():
        now[0] += 5.0 * pico.quiet
        pico.quiet = next(quiet_next, False)

    pico.on_ask = on_ask
    pico.on_chirp = half.closing.set
    flying = threading.Thread(target=half.fly_until_closed, args=(Brain(BRAIN), tmp_path / "trip.log"), daemon=True)
    flying.start()
    flying.join(30)
    assert not flying.is_alive()
    assert pico.heard == ["chirp"]


def test_closing_the_window_ends_the_flight_without_waiting_for_the_next_tick(pico, tmp_path):
    half = Half(Body(pico.host), flaps=True, seed=1, tick=60)
    pico.on_ask = half.closing.set
    flying = threading.Thread(target=half.fly_until_closed, args=(Brain(BRAIN), tmp_path / "trip.log"), daemon=True)
    flying.start()
    flying.join(10)
    assert not flying.is_alive()
    assert pico.heard == ["stop"]


def test_she_flies_the_sim_room_to_her_nest_and_chirps_on_the_real_body(pico, tmp_path):
    half = Half(Body(pico.host), flaps=False, seed=1, tick=0)
    half.fly(Brain(BRAIN), tmp_path / "trip.log")
    assert half.landings == 1
    assert pico.heard == ["chirp"]


def test_a_hand_on_the_real_sensor_changes_how_she_flies(pico, tmp_path):
    paths = []
    for reach in (9999, 100):
        pico.state["forward_mm"] = reach
        half = Half(Body(pico.host), flaps=False, seed=1, tick=0)
        half.fly(Brain(BRAIN), tmp_path / f"{reach}.log")
        moves = (tmp_path / f"{reach}.log").read_text().splitlines()
        paths.append([line.split("\t")[1] for line in moves])
    assert paths[0] != paths[1]
