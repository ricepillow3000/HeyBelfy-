import json
import pathlib
import shutil
import subprocess
import sys

import pytest

HERE = pathlib.Path(__file__).parent
BODY_CODE = HERE.parent / "belfy_pico" / "belfy_pico.ino"
VALID, SIGMA, SIGNAL, CLIPPED, OUT_OF_RANGE, HARDWARE = range(6)
WRAPPED, SYNC, MIN_RANGE = 7, 10, 13
NO_SHUT_WIRE, GP6, GP7 = -1, 6, 7


def build(folder, *more_parts):
    for parts in (HERE / "pretend", *more_parts):
        shutil.copytree(parts, folder, dirs_exist_ok=True)
    shutil.copy(BODY_CODE, folder)
    bench = folder / "bench.wasm"
    subprocess.run([sys.executable, "-m", "ziglang", "c++", "-target", "wasm32-wasi", "-std=c++17", "-fno-exceptions",
                    "-I", str(folder), "-o", str(bench), *map(str, folder.glob("*.cpp"))], check=True)

    def play(script):
        done = subprocess.run(["node", "--no-warnings", str(HERE / "play.mjs"), str(bench)], input=script,
                              capture_output=True, text=True, check=True, timeout=20)
        looks = [json.loads(line) for line in done.stdout.splitlines()]
        return looks[0] if len(looks) == 1 else looks
    return play


@pytest.fixture(scope="session")
def belfy(tmp_path_factory):
    return build(tmp_path_factory.mktemp("belfy"))


@pytest.fixture(scope="session")
def soldered(tmp_path_factory):
    play = build(tmp_path_factory.mktemp("soldered"), HERE / "pololu_vl53l1x", HERE / "two_sensors")
    return lambda *sensors: play(" ".join(f"{shut_pin} {mm}" for shut_pin, mm in sensors))


def still(look):
    return abs(look["power_left"]) < 0.02 and abs(look["power_right"]) < 0.02


def test_holding_forward_keeps_her_moving(belfy):
    look = belfy("hold forward run 3000 status")
    assert look["mode"] == "manual"
    assert look["power_left"] == look["power_right"] == 0.6


def test_hello_wiggles_and_wander_wanders(belfy):
    assert belfy("say hello run 300 status")["mode"] == "hello"
    assert belfy("say wander run 5000 status")["mode"] == "wander"


def test_she_stops_half_a_second_after_the_laptop_goes_quiet(belfy):
    before, after = belfy("hold forward run 2000 release run 300 status run 300 status")
    assert before["mode"] == "manual"
    assert after["mode"] == "idle"
    assert still(belfy("hold forward run 2000 release run 1100 status"))


@pytest.mark.parametrize("start", ["hold forward", "say wander"])
def test_she_stops_when_wifi_drops(belfy, start):
    before, look = belfy(f"{start} run 2000 status release wifi_off run 1100 status")
    assert not still(before)
    assert look["mode"] == "idle" and still(look)


@pytest.mark.parametrize("eye", [0, 1])
@pytest.mark.parametrize("start", ["hold forward", "say wander"])
def test_she_stops_when_a_sensor_freezes(belfy, start, eye):
    before, look = belfy(f"{start} run 2000 status freeze {eye} run 1100 status")
    assert not still(before)
    assert look["mode"] == "idle" and still(look)
    assert look["tof_ok"][eye] == 0


def test_she_can_fly_again_when_the_sensor_comes_back(belfy):
    look = belfy("hold forward run 2000 freeze 0 run 1100 thaw 0 run 2000 status")
    assert look["mode"] == "manual" and look["power_left"] == 0.6
    assert look["tof_ok"] == [1, 1]


@pytest.mark.parametrize("mm, status", [(0, VALID), (3000, HARDWARE), (3000, MIN_RANGE), (20, CLIPPED), (100, VALID)])
@pytest.mark.parametrize("start", ["hold forward", "say wander"])
def test_a_bad_or_close_reading_makes_her_back_away(belfy, start, mm, status):
    look = belfy(f"{start} run 2000 sees 0 {mm} {status} run 300 status")
    assert look["escaping"] is True
    assert look["forward_mm"] < 250


def test_a_sensor_that_only_sends_garbage_stops_her(belfy):
    before, look = belfy(f"hold forward run 2000 status sees 0 0 {VALID} run 2500 status")
    assert not still(before)
    assert look["mode"] == "idle" and still(look)


@pytest.mark.parametrize("status", [SIGMA, SIGNAL, OUT_OF_RANGE, WRAPPED])
def test_an_open_room_is_not_a_wall(belfy, status):
    look = belfy(f"hold forward run 500 sees 0 0 {status} sees 1 0 {status} run 3000 status")
    assert look["mode"] == "manual" and look["power_left"] == 0.6
    assert look["forward_mm"] == 9999


def test_a_not_ready_yet_reading_changes_nothing(belfy):
    look = belfy(f"sees 0 1500 {VALID} run 200 sees 0 0 {SYNC} run 200 status")
    assert look["forward_mm"] == 1500


def test_a_sensor_missing_from_the_start_still_only_crawls(belfy):
    look = belfy("unplug 0 hold forward run 3000 status")
    assert look["mode"] == "manual" and look["power_left"] == 0.3
    assert look["tof_ok"] == [0, 1]


@pytest.mark.parametrize("start", ["", "say chirp", "say hello"])
def test_every_chirp_is_as_gentle_as_her_first_beep_and_then_goes_quiet(belfy, start):
    buzz = belfy(f"run 1000 {start} run 1000 buzzer")
    assert buzz["power"] == 0
    assert 0 < buzz["loudest"] <= 0.1
    assert buzz["strongest_ma"] == 2
    assert 0 < buzz["on_ms"] <= 200 * (2 if start else 1)


def test_with_no_shut_wires_two_sensors_answer_at_once_and_mix_into_a_wall_that_is_not_there(soldered):
    powered_up, restarted = soldered((NO_SHUT_WIRE, 3000), (NO_SHUT_WIRE, 2000))
    assert powered_up["tof_ok"] == [1, 0], "nothing keeps the angled sensor asleep, so both take the front one's address"
    assert powered_up["forward_mm"] < 1000, "each bit reads low if either sensor pulls it low"
    assert restarted["tof_ok"] == [0, 0]


def test_a_shut_wire_on_only_the_angled_sensor_loses_the_front_one_at_a_restart(soldered):
    powered_up, restarted = soldered((NO_SHUT_WIRE, 3000), (GP7, 2000))
    assert powered_up["tof_ok"] == [1, 1]
    assert [powered_up["forward_mm"], powered_up["angled_mm"]] == pytest.approx([3000, 2000], abs=1)
    assert restarted["tof_ok"] == [0, 1]


def test_a_shut_wire_on_each_sensor_works_after_power_up_and_after_a_restart(soldered):
    for look in soldered((GP6, 3000), (GP7, 2000)):
        assert look["tof_ok"] == [1, 1]
        assert [look["forward_mm"], look["angled_mm"]] == pytest.approx([3000, 2000], abs=1)


def test_one_sensor_with_no_shut_wire_works_after_power_up_but_not_after_a_restart(soldered):
    powered_up, restarted = soldered((NO_SHUT_WIRE, 3000))
    assert powered_up["tof_ok"] == [1, 0]
    assert powered_up["forward_mm"] == pytest.approx(3000, abs=1)
    assert restarted["tof_ok"] == [0, 0]
