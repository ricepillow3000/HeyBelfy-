import pathlib
import re
import shutil
import subprocess
import sys

import pytest

CHIP = pathlib.Path(__file__).resolve().parents[1]
SKETCH = CHIP / "esp32" / "belfy_timing"
ZIG = [sys.executable, "-m", "ziglang"]
MAIN = """#include <stdio.h>\n#include "belfy_check.h"

static void say(const char *line) { puts(line); }

int main(void)
{
    printf("MISMATCHES %d\\n", belfy_check_all(say));
    return 0;
}
"""


ARDUINO_STUB = """#include <stdarg.h>\n#include <stdint.h>\n#include <stdio.h>

struct SerialStub {
    void begin(int) {}
    void println(const char *line) { puts(line); }
    void printf(const char *format, ...) { va_list args; va_start(args, format); vprintf(format, args); va_end(args); }
};
static SerialStub Serial;
struct EspStub { unsigned long getFreeHeap() { return 1; } };
static EspStub ESP;
static inline unsigned long getCpuFrequencyMhz() { return 240; }
void setup();
void loop();
"""
TIMER_STUB = """#include <stdint.h>\n#include <time.h>

static inline int64_t esp_timer_get_time(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (int64_t)now.tv_sec * 1000000 + now.tv_nsec / 1000;
}
"""


def run_wasm(tmp_path, wasm):
    runner = ["node", "--no-warnings", str(CHIP / "tests" / "run_brain.mjs"), str(wasm), str(tmp_path), "unused"]
    return subprocess.run(runner, check=True, capture_output=True, text=True).stdout.splitlines()


def run_sketch_check(tmp_path, *flags, sketch=SKETCH):
    pytest.importorskip("ziglang", reason="the C compiler: python -m pip install ziglang==0.17.1")
    (tmp_path / "main.c").write_text(MAIN, encoding="utf-8")
    sources = [str(sketch / name) for name in ("belfy_check.c", "belfy_brain.c", "brain_int8.c")]
    subprocess.run([*ZIG, "cc", "-target", "wasm32-wasi", "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2", *flags,
                    f"-I{sketch}", str(tmp_path / "main.c"), *sources, "-o", str(tmp_path / "check.wasm"), "-lm"], check=True)
    return run_wasm(tmp_path, tmp_path / "check.wasm")


def test_the_sketch_carries_the_same_brain_as_the_pc():
    for name in ("belfy_brain.c", "belfy_brain.h"):
        assert (SKETCH / name).read_bytes() == (CHIP / name).read_bytes()


def test_the_pc_runs_the_sketch_check_and_all_eight_looks_pass_for_float_and_int8(tmp_path):
    lines = run_sketch_check(tmp_path)
    for kind in ("float", "int8"):
        passed = [line for line in lines if re.fullmatch(rf"{kind} look \d PASS.*", line)]
        assert len(passed) == 8, lines
    assert "MISMATCHES 0" in lines
    print("\n" + "\n".join(lines))


def test_the_sketch_check_fails_when_the_brain_does_not_match(tmp_path):
    lines = run_sketch_check(tmp_path, "-Dtanhf=sinf")
    assert any(" FAIL" in line for line in lines), lines
    assert "MISMATCHES 0" not in lines


def test_one_wrong_expected_move_is_reported_as_one_mismatch(tmp_path):
    sketch = tmp_path / "sketch"
    shutil.copytree(SKETCH, sketch)
    probe = (sketch / "belfy_probe.h").read_text(encoding="utf-8")
    wrong = re.sub(r"(probe_float_move\[PROBE_LOOKS\] = \{)(\d)", lambda m: m.group(1) + str((int(m.group(2)) + 1) % 5), probe, count=1)
    assert wrong != probe
    (sketch / "belfy_probe.h").write_text(wrong, encoding="utf-8", newline="\n")
    lines = run_sketch_check(tmp_path, sketch=sketch)
    assert [line for line in lines if " FAIL" in line] == [line for line in lines if line.startswith("float look 0 FAIL")] != []
    assert len([line for line in lines if " PASS" in line]) == 15
    assert "MISMATCHES 1" in lines


def test_the_arduino_sketch_builds_as_cpp_against_the_c_files_and_ends_with_all_pass(tmp_path):
    pytest.importorskip("ziglang", reason="the C compiler: python -m pip install ziglang==0.17.1")
    (tmp_path / "Arduino.h").write_text(ARDUINO_STUB, encoding="utf-8")
    (tmp_path / "esp_timer.h").write_text(TIMER_STUB, encoding="utf-8")
    (tmp_path / "main.cpp").write_text(f'#include "Arduino.h"\n#include "{(SKETCH / "belfy_timing.ino").as_posix()}"\nint main() {{ setup(); return 0; }}\n', encoding="utf-8")
    objects = []
    for name in ("belfy_check", "belfy_brain", "brain_int8"):
        objects.append(str(tmp_path / f"{name}.o"))
        subprocess.run([*ZIG, "cc", "-target", "wasm32-wasi", "-std=c99", "-O2", "-c", f"-I{SKETCH}", str(SKETCH / f"{name}.c"), "-o", objects[-1]], check=True)
    subprocess.run([*ZIG, "c++", "-target", "wasm32-wasi", "-Wall", "-Wextra", "-Werror", "-O2", f"-I{tmp_path}", f"-I{SKETCH}",
                    str(tmp_path / "main.cpp"), *objects, "-o", str(tmp_path / "sketch.wasm"), "-lm"], check=True)
    lines = run_wasm(tmp_path, tmp_path / "sketch.wasm")
    assert lines[-1] == "ALL PASS", lines
    print("\n" + "\n".join(lines[-5:]))
