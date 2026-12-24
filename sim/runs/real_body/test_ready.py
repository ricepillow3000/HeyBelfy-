import json
import pathlib
import re
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]

import ready
from pretend_pico import VALID, Pico, serve, settings

PARTS_DAY = HERE.parents[2] / "hardware" / "prototype-1" / "PARTS-DAY.md"
FLYABLE = {"left_present": True, "flap_motors_present": True, "balloons_present": True, "battery_v": 3.9, "balloon_diameter_in": 36,
           "lift_g": 70.0, "part_pico_buzzer_sensor1_g": [6.8, 6.8], "part_sensor2_g": [2.4, 2.4], "part_flap_motors_g": [17.6, 18.0],
           "part_flaps_g": [2.0, 4.0], "part_battery_g": [8.2, 8.2], "part_booster_g": [1.0, 1.0],
           "part_switch_capacitor_resistors_g": [1.0, 1.7], "part_wire_g": [3.0, 4.0], "part_tape_g": [2.0, 4.0], "part_turn_sensor_g": [0.6, 0.6],
           "sensor2_left_deg": next(p["around_deg"] for p in ready.balance.LAYOUT["parts"] if p["name"] == "sensor2")}
FINE = {"front_present": True, "left_present": True, "battery_v": 3.9, "wifi_delay_ms": 0.0, "wifi_loss_rate": 0.0}


@pytest.fixture
def body_file(tmp_path):
    def write(guesses=(), **values):
        raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
        for key, value in {**FLYABLE, **values}.items():
            raw[key]["value"] = value
        for key, entry in raw.items():
            entry["status"] = "GUESS" if key in guesses else "MEASURED"
        path = tmp_path / "body.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        return path
    return write


@pytest.fixture
def pico(monkeypatch):
    monkeypatch.setattr(ready, "WAIT_S", 60)
    servers = []

    def start(sees=(1500, 1200), **mess):
        mess = {**settings(), **FINE, **mess}
        ms = [530]
        pico = Pico(lambda: ms[0], None, np.random.default_rng(1), mess)
        for eye, mm in zip(pico.eyes, sees):
            eye.ranging = (mm, VALID)
        while ms[0] < 2500:
            pico.loop()
            ms[0] += 10
        asked, answer = [], pico.answer
        pico.answer = lambda path, args: asked.append(path) or answer(path, args)
        servers.append(serve(pico, mess, 0))
        return f"127.0.0.1:{servers[-1].server_port}", asked
    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def run(capsys, *args):
    code = ready.main([str(a) for a in args])
    return code, capsys.readouterr().out


@pytest.mark.parametrize("typed", ["{}", "http://{}/"])
def test_everything_measured_and_a_healthy_pico_is_a_go(body_file, pico, capsys, typed):
    ip, _ = pico()
    code, out = run(capsys, "--body", body_file(), "--ip", typed.format(ip))
    assert code == 0 and "NO-GO" not in out and "GO: " in out.splitlines()[-1]


def test_it_only_ever_reads_her_status(body_file, pico, capsys):
    ip, asked = pico()
    run(capsys, "--body", body_file(), "--ip", ip)
    assert asked and set(asked) == {"/status"}


def test_no_go_until_the_real_pico_is_asked(body_file, capsys):
    code, out = run(capsys, "--body", body_file())
    assert code == 1 and "--ip" in out


def test_each_guess_that_matters_before_flight_is_named_and_the_rest_are_not_a_blocker(body_file, pico, capsys):
    ip, _ = pico()
    code, out = run(capsys, "--body", body_file(guesses=("part_battery_g", "lift_g")), "--ip", ip)
    blockers = [line for line in out.splitlines() if line.startswith("[NO-GO]")]
    assert code == 1 and len(blockers) == 1
    assert "part_battery_g" in out and "lift_g" in out and "part_booster_g" not in out
    code, out = run(capsys, "--body", body_file(guesses=("top_speed_m_s",)), "--ip", ip)
    assert code == 0 and "top_speed_m_s" in out


@pytest.mark.parametrize("values, words", [
    ({"flap_motors_present": False}, "flap_motors_present"),
    ({"battery_v": 0}, "battery_v"),
    ({"lift_g": 40.0}, "too heavy"),
    ({"sensor2_left_deg": 40}, "31"),
    ({"sensor2_left_deg": 30}, "layout.json"),
])
def test_a_body_that_is_not_ready_is_a_no_go_that_says_why(body_file, pico, capsys, values, words):
    ip, _ = pico()
    code, out = run(capsys, "--body", body_file(**values), "--ip", ip)
    assert code == 1 and words in "".join(line for line in out.splitlines() if "NO-GO" in line)


@pytest.mark.parametrize("sees, mess, words", [
    ((1500, 1200), {"front_present": False}, "hole 9"),
    ((1500, 1200), {"left_present": False}, "hole 10"),
    ((0, 1200), {}, "hole 9"),
    ((10, 1200), {}, "Sensor 1"),
    ((1500, 8190), {}, "Sensor 2"),
    ((1500, 1200), {"battery_v": 3.45}, "3.45"),
    ((1500, 1200), {"battery_v": 0}, "hole 31"),
    ((1500, 1200), {"battery_v": 4.7}, "USB"),
])
def test_a_sick_pico_is_a_no_go_that_says_where_to_look(body_file, pico, capsys, sees, mess, words):
    ip, _ = pico(sees, **mess)
    code, out = run(capsys, "--body", body_file(), "--ip", ip)
    assert code == 1 and words in "".join(line for line in out.splitlines() if "NO-GO" in line)


def test_open_air_ahead_is_fine(body_file, pico, capsys):
    ip, _ = pico((9999, 1200))
    assert run(capsys, "--body", body_file(), "--ip", ip)[0] == 0


def test_something_close_is_a_go_with_a_warning_that_she_will_back_away(body_file, pico, capsys):
    ip, _ = pico((300, 1200))
    code, out = run(capsys, "--body", body_file(), "--ip", ip)
    assert code == 0 and "reads 300 mm. Closer than 450 mm she backs away" in out and out.count("she backs away") == 1


def test_nobody_answering_is_a_no_go(body_file, capsys):
    code, out = run(capsys, "--body", body_file(), "--ip", "127.0.0.1:9")
    assert code == 1 and "answered 0 of" in out


def test_a_typo_in_body_json_is_said_in_words_not_a_crash(tmp_path, capsys):
    path = tmp_path / "body.json"
    path.write_text('{\n  "lift_g": {"value": 70.0 "unit": "g"}\n}', encoding="utf-8")
    code, out = run(capsys, "--body", path)
    assert code == 1 and "NO-GO" in out and "line 2" in out


def test_the_clay_and_the_nose_match_balance_py(body_file, capsys):
    path = body_file()
    said = " ".join(run(capsys, "--body", path)[1].split())
    facts = re.findall(r"no clay: (.+)|([\d.]+ g) clay|with that clay (.+) of her", ready.balance.report(path))
    facts = ["".join(fact) for fact in facts]
    assert len(facts) == 6 and [fact for fact in facts if fact not in said] == []


def test_parts_day_says_where_every_number_goes():
    page, keys = PARTS_DAY.read_text(encoding="utf-8"), json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    assert [key for key in keys if ready.before_flight(key) and f"`{key}`" not in page] == []
