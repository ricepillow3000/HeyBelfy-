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


def test_a_wander_with_one_sensor_turns_back_at_90_cm_and_nothing_else_does(belfy):
    near = f"run 2000 sees 0 850 {VALID} run 300 status"
    assert belfy(f"unplug 1 say wander {near}")["escaping"] is True
    assert belfy(f"say wander {near}")["escaping"] is False
    assert belfy(f"unplug 1 hold forward {near}")["escaping"] is False


@pytest.mark.parametrize("luck", [0, 1])
def test_she_turns_to_the_same_side_all_through_one_wander(belfy, luck):
    wall = f"sees 0 700 {VALID} run 2000 sees 0 1100 {VALID} run 1500 status sees 0 3000 {VALID} run 3000"
    looks = belfy(f"unplug 1 luck {luck} say wander run 2000 {wall} luck {1 - luck} {wall} say hello run 100 {wall} say hello run 100 say wander {wall}")
    assert all(look["escaping"] for look in looks)
    assert {look["power_left"] > look["power_right"] for look in looks} == {bool(luck)}


NEAR = f"unplug 1 say wander run 2000 sees 0 700 {VALID} run 2000"


def test_with_one_sensor_she_backs_straight_up_then_turns_then_flies_on(belfy):
    backing, turning, flying = belfy(f"{NEAR} status sees 0 1100 {VALID} run 1500 status sees 0 1300 {VALID} run 3000 status")
    assert backing["power_left"] == backing["power_right"] == -1 and backing["escaping"]
    assert abs(turning["power_left"]) == 0.6 and turning["power_left"] == -turning["power_right"] and turning["escaping"]
    assert flying["power_left"] == flying["power_right"] == 0.6 and not flying["escaping"]


@pytest.mark.parametrize("mm, status", [(0, HARDWARE), (300, VALID)])
def test_one_odd_reading_never_ends_or_starts_a_back_up(belfy, mm, status):
    odd = f"sees 0 {mm} {status} run 40"
    backing = belfy(f"{NEAR} {odd} sees 0 700 {VALID} run 1500 status")
    assert backing["power_left"] == backing["power_right"] == -1
    assert not belfy(f"unplug 1 say wander run 2000 {odd} sees 0 3000 {VALID} run 200 status")["escaping"]


def test_she_remembers_the_wall_for_10_seconds_when_the_light_blinds_her(belfy):
    blind, later = belfy(f"{NEAR} sees 0 0 {SIGNAL} run 9000 status run 3500 status")
    assert blind["power_left"] == blind["power_right"] == -1
    assert later["power_left"] >= 0 or later["power_right"] >= 0


def test_someone_stepping_in_while_she_turns_makes_her_back_up_again(belfy):
    look = belfy(f"{NEAR} sees 0 1100 {VALID} run 1500 sees 0 600 {VALID} run 2000 status")
    assert look["power_left"] == look["power_right"] == -1


def test_she_wanders_at_0_6(belfy):
    look = belfy("say wander run 5000 status")
    assert look["power_left"] == look["power_right"] == 0.6


@pytest.mark.parametrize("start", ["hold forward", "say wander"])
def test_60_seconds_of_flapping_stops_her_in_any_mode(belfy, start):
    before, after = belfy(f"{start} run 59000 status run 3000 status")
    assert not still(before)
    assert after["mode"] == "idle" and still(after) and "60 seconds" in after["why"]


def test_a_held_key_never_gets_her_a_second_flight_but_a_real_rest_does(belfy):
    held, rested = belfy("hold forward run 62000 " + "run 1000 status " * 30 + "release run 6000 hold forward run 1000 status")[-2:]
    assert held["mode"] == "idle" and still(held)
    assert rested["mode"] == "manual" and not still(rested)


def test_a_noisy_mic_never_gets_her_a_second_flight(belfy):
    looks = belfy("say hello run 2000 status " * 90)
    assert looks[0]["mode"] == "hello"
    assert all(look["mode"] == "idle" and still(look) for look in looks[-30:])


@pytest.mark.parametrize("rest_ms, mode", [(3000, "idle"), (7000, "manual")])
def test_only_about_5_seconds_of_rest_starts_her_clock_over(belfy, rest_ms, mode):
    assert belfy(f"hold forward run 40000 release run {rest_ms} hold forward run 25000 status")["mode"] == mode


def test_hello_while_wandering_wiggles_and_then_she_flies_on(belfy):
    one, other, after = belfy("say wander run 3000 say hello run 780 status run 400 status run 3000 status")
    assert one["mode"] == other["mode"] == "hello"
    assert (one["power_left"] - one["power_right"]) * (other["power_left"] - other["power_right"]) < 0
    assert after["mode"] == "wander" and after["power_left"] == 0.6


def test_hello_while_wandering_keeps_the_same_clock(belfy):
    look = belfy("say wander run 57000 say hello run 5000 status")
    assert look["mode"] == "idle" and "60 seconds" in look["why"]


@pytest.mark.parametrize("sensors, mm", [("", 300), ("unplug 1", 850)])
def test_backing_off_a_wall_wins_over_the_hello_wiggle(belfy, sensors, mm):
    look = belfy(f"{sensors} say wander run 2000 say hello run 300 sees 0 {mm} {VALID} run 1000 status")
    assert look["mode"] == "hello" and look["escaping"] is True
    assert look["power_left"] < 0 and look["power_right"] < 0


@pytest.mark.parametrize("ending", ["say hello run 500 say stop run 4000", "say stop run 1000 say hello run 4000"])
def test_stop_ends_the_wander_for_good_even_around_a_hello(belfy, ending):
    look = belfy(f"say wander run 2000 {ending} status")
    assert look["mode"] == "idle" and still(look)


def test_she_never_wanders_without_a_front_sensor(belfy):
    look = belfy("unplug 0 say wander run 2000 status")
    assert look["mode"] == "idle" and still(look) and "front sensor" in look["why"]


@pytest.mark.parametrize("volts", [3.2, 0, 6.6])
def test_a_flat_battery_or_a_loose_check_wire_keeps_her_down_until_power_off(belfy, volts):
    fine, down, still_down = belfy(f"battery 3.9 hold forward run 3000 status battery {volts} run 15000 status battery 4.1 run 15000 status")
    assert not still(fine)
    for look in (down, still_down):
        assert look["mode"] == "idle" and still(look) and "battery" in look["why"]


def test_one_bad_battery_look_at_a_time_is_not_a_flat_battery(belfy):
    look = belfy("battery 3.9 hold forward run 3000 " + "battery 0 run 500 battery 3.9 run 730 " * 10 + "status")
    assert look["mode"] == "manual" and look["battery_v"] == 3.9


def test_a_battery_that_only_dips_while_she_pushes_still_grounds_her(belfy):
    look = belfy("battery 3.6 hold forward run 3000 " + "battery 3.2 run 500 battery 3.6 run 500 " * 25 + "status")
    assert look["mode"] == "idle" and "flat" in look["why"]


@pytest.mark.parametrize("one_low_look", ["battery 3.3 run 300 battery 3.9", "battery 3.5 run 3000 battery 2.6 run 500 battery 3.5"])
def test_one_low_battery_look_does_not_keep_her_down(belfy, one_low_look):
    assert belfy(f"{one_low_look} hold forward run 3000 status")["mode"] == "manual"


@pytest.mark.parametrize("volts, why", [(3.2, "flat"), (0, "came loose")])
def test_status_says_so_when_her_battery_goes_bad_while_she_rests(belfy, volts, why):
    look = belfy(f"battery 3.9 say hello run 4000 battery {volts} run 15000 status")
    assert look["mode"] == "idle" and why in look["why"]


@pytest.mark.parametrize("volts", [0, 6.6])
def test_a_battery_she_never_saw_does_not_stop_her(belfy, volts):
    look = belfy(f"battery {volts} hold forward run 5000 status")
    assert look["mode"] == "manual" and look["battery_v"] == 0


def test_her_motors_go_limp_after_a_stop_and_wake_one_at_a_time(belfy):
    start, flying, just_stopped, resting, again = belfy(
        "motors hold forward run 1000 motors release say stop run 1000 motors run 1000 motors hold forward run 1000 motors")
    assert flying["on"] == just_stopped["on"] == again["on"] == [1, 1, 1, 1]
    assert resting["on"] == [0, 0, 0, 0]
    for wake in (start["woke_ms"], again["woke_ms"]):
        assert min(b - a for a, b in zip(wake, wake[1:])) >= 125
    assert again["woke_ms"][0] > resting["woke_ms"][3]


@pytest.mark.parametrize("ending, why", [
    ("say stop run 100", "told to stop"),
    ("run 1000", "laptop went quiet"),
    ("say wander run 100 wifi_off run 600", "no Wi-Fi"),
    ("say wander run 100 freeze 0 run 600", "front sensor went quiet"),
    ("say wander run 100 freeze 1 run 600", "angled sensor went quiet"),
    ("say hello run 3000", "hello is done"),
])
def test_status_says_why_she_stopped_and_which_program_she_runs(belfy, ending, why):
    flying, stopped = belfy(f"hold forward run 1000 status release {ending} status")
    assert flying["why"] == "" and flying["version"] == stopped["version"] != ""
    assert stopped["mode"] == "idle" and why in stopped["why"]


@pytest.mark.parametrize("start", ["", "say chirp", "say hello", "say wander run 500 say hello"])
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
