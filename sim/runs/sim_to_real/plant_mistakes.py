"""python plant_mistakes.py   Breaks a throwaway copy of the nose sensor, one mistake at a time, and says which tests notice. Nothing in the repo changes."""
import os
import pathlib
import shutil
import sys
import tempfile

os.environ["NUMBA_DISABLE_JIT"] = "1"
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SENSOR, INO, BODY = "sim/runs/sim_to_real/sensor.py", "hardware/prototype-1/firmware/belfy_pico/belfy_pico.ino", "sim/runs/real_body/body.json"
FILES = SENSOR, INO, BODY, "sim/runs/sim_to_real/test_sensor.py", "sim/runs/sim_to_real/SENSOR.md"
BOX = "0 <= max(x_in, y_in) < far[i]"
MISTAKES = [
    ("range: past Medium's window reads fine", SENSOR, "    if metres > GATE_M:\n        return 4, FAR_M, 0.0\n", ""),
    ("range: the window is Long mode's 3.6 m", SENSOR, "Number(2.92,", "Number(3.6,"),
    ("range: chip strength ignored", SENSOR, "PHOTONS * chip.strength *", "PHOTONS *"),
    ("cone: 27 degrees each way, not in all", SENSOR, "math.radians(13.5), OTHERS", "math.radians(27), OTHERS"),
    ("cone: half as wide", SENSOR, "math.radians(13.5), OTHERS", "math.radians(6), OTHERS"),
    ("cone: 27 degrees side to side when level", SENSOR, "side = 1.0 if chip.turned else math.sqrt(0.5)", "side = 1.0"),
    ("cone: turning does nothing", SENSOR, "side = 1.0 if chip.turned else math.sqrt(0.5)", "side = math.sqrt(0.5)"),
    ("cone: a turned view as tall at its corners", SENSOR, "1 - abs(off) if chip.turned else side", "side"),
    ("cone: rim as strong as the middle", SENSOR, "(1 - chip.edge * (off * off + tall * tall / 3))", "1"),
    ("second sensor: the body file points it right", BODY, '"sensor2_left_deg": {"value": 28', '"sensor2_left_deg": {"value": -28'),
    ("second sensor: her chip thinks it points right", INO, "TOF_ANGLED_SIDE = -1;", "TOF_ANGLED_SIDE = 1;"),
    ("second sensor: left and right swapped in the view", SENSOR, "math.cos(angle), math.sin(angle)", "math.cos(angle), -math.sin(angle)"),
    ("noise: twice as big", SENSOR, "SHOT * (signal", "4 * SHOT * (signal"),
    ("noise: stray light adds none", SENSOR, "(signal + STRAY * stray)", "signal"),
    ("noise: jitter ignored", SENSOR, "chip.jitter * wobble_m", "wobble_m"),
    ("sun: never blinds", SENSOR, "chip.glare * sun", "0 * sun"),
    ("sun: adds no wobble (reviewer)", SENSOR, "wobble_m(signal, FLOOR + sun)", "wobble_m(signal, FLOOR)"),
    ("sun: light drawn evenly", SENSOR, "float(np.exp(rng.uniform(low, high)))", 'float(rng.uniform(*RANGES["light"]))'),
    ("sun: always dark", SENSOR, '"light": float(np.exp(rng.uniform(low, high)))', '"light": 0.0'),
    ("failed: a broken look reads as nothing there", SENSOR, "return FAR_M if status in (1, 2, 4, 7) else 0.0", "return FAR_M"),
    ("failed: a wrapped look reads as broken", SENSOR, "(1, 2, 4, 7)", "(1, 2, 4)"),
    ("timing: Long mode on her chip", INO, "setDistanceMode(VL53L1X::Medium)", "setDistanceMode(VL53L1X::Long)"),
    ("timing: 20 ms looks", INO, "setMeasurementTimingBudget(33000)", "setMeasurementTimingBudget(20000)"),
    ("timing: 10 looks a second, not 25", INO, "startContinuous(40)", "startContinuous(100)"),
    ("units: readings in mm", SENSOR, "        return metres\n", "        return metres * 1000\n"),
    ("units: wobble in mm", SENSOR, "/ signal ** 2) / 1000", "/ signal ** 2)"),
    ("units: the cone in degrees", SENSOR, "Number(math.radians(13.5),", "Number(13.5,"),
    ("units: 9999 kept in mm", SENSOR, "FAR_M, NOTHING_M, RAYS = 9.999,", "FAR_M, NOTHING_M, RAYS = 9999.0,"),
    ("the nearest thing, not the average (reviewer)", SENSOR, "metres = (back * far).sum() / signal", "metres = far.min()"),
    ("slant ignored", SENSOR, "shine * square * share /", "shine * share /"),
    ("dust ignored", SENSOR, "back.sum() + chip.smudge", "back.sum()"),
    ("gain ignored", SENSOR, "metres * (1 + chip.gain) + chip.offset", "metres + chip.offset"),
    ("offset ignored", SENSOR, "(1 + chip.gain) + chip.offset", "(1 + chip.gain)"),
    ("the same chip every trip", SENSOR, "float(rng.uniform(*ends))", "float(sum(ends) / 2)"),
    ("walls painted like things", SENSOR, 'rng.uniform(*NUMBERS["paint"].value))', 'rng.uniform(*NUMBERS["things"].value))'),
    ("boxes invisible", SENSOR, "range(len(boxes))", "range(0)"),
    ("every box shares one shine (reviewer)", SENSOR, "abs(dy), 4 + k", "abs(dy), 4"),
    ("slanted boxes count as square on (reviewer)", SENSOR, "abs(dx) if x_in > y_in else abs(dy), 4 + k", "1.0, 4 + k"),
    ("sensor in her middle, not on her skin (reviewer)", SENSOR, "px + (r - 0.001) * math.cos(way), py + (r - 0.001) * math.sin(way)", "px, py"),
    ("left and right walls mixed up", SENSOR, "int(dx > 0)", "int(dx < 0)"),
    ("top and bottom walls mixed up", SENSOR, "int(dy > 0)", "int(dy < 0)"),
    ("things behind her count", SENSOR, BOX, "max(x_in, y_in) < far[i]"),
    ("a far box beats a near one", SENSOR, BOX, "0 <= max(x_in, y_in) < NOTHING_M"),
]


class Notes:
    def __init__(self):
        self.failed, self.broken, self.ran = [], [], 0

    def pytest_runtest_logreport(self, report):
        self.ran += report.when == "call"
        if report.failed:
            (self.failed if report.longrepr.reprcrash.message.startswith(("AssertionError", "assert ")) else self.broken).append(report.nodeid.split("::")[1])

    def pytest_collectreport(self, report):
        if report.failed:
            self.broken.append("would not load")


def tests_that_fail(where=None, old="", new=""):
    with tempfile.TemporaryDirectory() as folder:
        copy = pathlib.Path(folder)
        for name in FILES:
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, copy / name)
        if where:
            text = (copy / where).read_text(encoding="utf-8")
            assert text.count(old) == 1, f"{old!r} is in {where} {text.count(old)} times"
            (copy / where).write_text(text.replace(old, new), encoding="utf-8")
        for name in ("sensor", "test_sensor"):
            sys.modules.pop(name, None)
        notes, paths = Notes(), sys.path[:]
        pytest.main(["-p", "no:cacheprovider", "-p", "no:terminal", "--rootdir", folder, str(copy / "sim/runs/sim_to_real/test_sensor.py")], plugins=[notes])
        sys.path[:] = paths
        return notes


if __name__ == "__main__":
    clean = tests_that_fail()
    assert clean.ran and not clean.failed + clean.broken, f"the honest sensor fails: {clean.ran} ran, {clean.failed + clean.broken}"
    print(f"honest sensor: {clean.ran} tests ran and passed", flush=True)
    caught = 0
    for name, *change in MISTAKES:
        notes = tests_that_fail(*change)
        assert notes.broken or notes.ran == clean.ran, f"{name}: only {notes.ran} tests ran"
        caught += bool(notes.failed)
        print("caught" if notes.failed else "CRASHED" if notes.broken else "MISSED", "|", name, "|", ", ".join(sorted({n.split("[")[0] for n in notes.failed + notes.broken})), flush=True)
    print(f"{caught} of {len(MISTAKES)} caught")
    sys.exit(caught < len(MISTAKES))
