import itertools
import json
import subprocess

import numpy as np
import pytest

from test_belfy_pico import GP6, GP7, HERE, NO_SHUT_WIRE, SYNC, build, still

SEEDS = range(10000, 10500)
QUIET_MS, STOP_MM, NOTHING_MM = 500, 450, 9999
LASTS_MS = {"hello": 2500, "wander": 60000}
SEES_A_DISTANCE, SEES_NOTHING = (0, 3, 6), (1, 2, 4, 7)


def play_many(tmp_path, parts, scripts):
    """Runs every script on its own freshly powered chip."""
    (tmp_path / "chip").mkdir()
    (tmp_path / "scripts").mkdir()
    build(tmp_path / "chip", *parts)
    files = [tmp_path / "scripts" / str(i) for i in range(len(scripts))]
    for file, script in zip(files, scripts, strict=True):
        file.write_text(" ".join(map(str, script)), encoding="utf-8")
    subprocess.run(["node", "--no-warnings", str(HERE / "play_many.mjs"), str(tmp_path / "chip" / "bench.wasm"), str(tmp_path / "scripts")], check=True, timeout=120)
    return [[json.loads(line) for line in file.with_name(file.name + ".out").read_text(encoding="utf-8").splitlines()] for file in files]


def loops(rng, count):
    return [f"loop {rng.choice([0, 0, rng.integers(0, 40), rng.integers(0, 300)])}" for _ in range(count)]


def wanted_power(go, speed, x):
    left, right = {"forward": (speed + x, speed - x), "back": (-speed, -speed), "left": (-speed, speed), "right": (speed, -speed)}[go]
    return pytest.approx([np.clip(left, -1, 1), np.clip(right, -1, 1)], abs=0.011)


def a_talk(seed):
    rng = np.random.default_rng(seed)
    go = str(rng.choice(["forward", "back", "left", "right", "hello", "wander"]))
    speed, x, answer_ms = round(rng.uniform(0.1, 1), 3), round(rng.uniform(-1, 1), 3), rng.integers(0, 60)
    command, ping = f"tell {answer_ms} {go} {speed} {x}", f"tell {answer_ms} ping 0 0"
    script = ["boot", command]
    for _ in range(rng.integers(0, 12)):
        script += [*loops(rng, rng.integers(1, 20)), ping if go in LASTS_MS else rng.choice([command, ping])]
    return go, speed, x, script + loops(rng, 2000 if go == "wander" else 100)


def test_she_keeps_any_command_until_its_time_is_up_and_then_stops(tmp_path):
    talks = [a_talk(seed) for seed in SEEDS]
    for seed, (go, speed, x, _), steps in zip(SEEDS, talks, play_many(tmp_path, [HERE / "any_timing"], [talk[-1] for talk in talks]), strict=True):
        began = heard = steps[0]["now"]
        for step in steps:
            now, look = step["now"], step["look"]
            heard = now if step["told"] else heard
            for_ms, limit = (now - began, LASTS_MS[go]) if go in LASTS_MS else (now - heard, QUIET_MS)
            case = f"seed {seed}, {go} at speed {speed}, x {x}, {for_ms} ms after she should start counting: {look}"
            if for_ms > limit:
                break
            assert look["mode"] == (go if go in LASTS_MS else "manual"), f"she gave up early. {case}"
            if go not in LASTS_MS and now - began > 1500:
                assert [look["power_left"], look["power_right"]] == wanted_power(go, speed, x), f"wrong power. {case}"
        assert for_ms > limit and look["mode"] == "idle", f"she kept going too long. {case}"
        assert steps[-1]["now"] - now < 1400 or still(steps[-1]["look"]), f"her flaps never came to rest. {case}"


def a_look_around(seed):
    rng = np.random.default_rng(seed)
    fitted = [[True, True], [True, True], [False, True], [True, False]][rng.integers(4)]
    script, sees = [*(f"unplug {i}" for i in (0, 1) if not fitted[i]), "boot"], []
    for _ in range(rng.integers(3, 12)):
        now_sees = [(int(rng.choice([0, rng.integers(0, 500), rng.integers(0, 4000), rng.integers(0, 65536)])),
                     int(rng.choice([0, rng.integers(0, 14), rng.integers(0, 256)])), int(rng.random() < 0.8)) for _ in (0, 1)]
        script += [f"sees {i} {mm} {status} {talking}" for i, (mm, status, talking) in enumerate(now_sees)]
        for loop in loops(rng, rng.integers(1, 30)):
            script += ["tell 0 forward 0.6 0", loop]
            sees.append(now_sees)
    return fitted, sees, script


def test_a_bad_reading_is_never_open_air_and_a_silent_sensor_stops_her(tmp_path):
    trips = [a_look_around(seed) for seed in SEEDS]
    for seed, (fitted, sees, _), steps in zip(SEEDS, trips, play_many(tmp_path, [HERE / "any_timing"], [trip[-1] for trip in trips]), strict=True):
        far, good_at, push = [NOTHING_MM, NOTHING_MM], [0, 0], 0.0
        for step, now_sees in zip(steps, sees, strict=True):
            now, look = step["now"], step["look"]
            for i, (mm, status, _) in enumerate(now_sees):
                if step["read"][i] and status != SYNC:
                    far[i] = mm if status in SEES_A_DISTANCE else NOTHING_MM if status in SEES_NOTHING else 0
                    good_at[i] = now if far[i] else good_at[i]
            silent = [fitted[i] and now - good_at[i] > QUIET_MS for i in (0, 1)]
            case = f"seed {seed}, sensors fitted {fitted}, each sees (mm, status, talking) {now_sees}, last good reading {[now - at for at in good_at]} ms ago: {look}"
            assert [look["forward_mm"], look["angled_mm"]] == far, f"she should read {far}. {case}"
            assert look["mode"] == ("idle" if any(silent) else "manual"), case
            before, push = push, look["power_left"] + look["power_right"]
            if look["mode"] == "manual" and min(far) < STOP_MM:
                assert push <= max(before, -1.1) + 0.021, f"she pushed on toward something close. {case}"


def test_both_sensors_read_right_after_a_restart_only_when_each_has_its_own_shut_wire(tmp_path):
    rng = np.random.default_rng(10000)
    pairs = [(wires, [int(mm) for mm in rng.integers(50, 4000, 2)]) for wires in itertools.product((None, NO_SHUT_WIRE, GP6, GP7), repeat=2) for _ in range(25)]
    solders = [[(wire, mm) for wire, mm in zip(wires, far, strict=True) if wire is not None] for wires, far in pairs]
    played = play_many(tmp_path, [HERE / "pololu_vl53l1x", HERE / "two_sensors"], [[f"{pin} {mm}" for pin, mm in sensors] for sensors in solders])
    for sensors, looks in zip(solders, played, strict=True):
        real = dict(sensors)
        own_wires = set(real) == {GP6, GP7}
        for when, look in zip(("power up", "a restart"), looks, strict=True):
            case = f"sensors soldered as (shut pin, mm) {sensors}, after {when}: {look}"
            seen = [mm for ok, mm in zip(look["tof_ok"], (look["forward_mm"], look["angled_mm"]), strict=True) if ok]
            assert all(min(abs(mm - true) for _, true in sensors) <= 1 or mm < min(true for _, true in sensors) for mm in seen), f"it reads farther than what is there. {case}"
            if own_wires:
                assert look["tof_ok"] == [1, 1] and seen == pytest.approx([real[GP6], real[GP7]], abs=1), case
        assert own_wires or looks[1]["tof_ok"] != [1, 1], f"a missing or shared SHUT wire looks fine. {case}"
