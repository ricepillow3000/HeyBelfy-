"""Plants one mistake at a time in home_air.py and says which test in test_home_air.py notices. It skips the slow still-balloon test. It writes over the file, so only point it at a throwaway copy.
Run: python plant_mistakes.py COPY"""
import pathlib
import subprocess
import sys

HOME_AIR = pathlib.Path(sys.argv[1]).resolve() / "sim/runs/real_body/home_air.py"
GOOD = HOME_AIR.read_text(encoding="utf-8")
BREAKS = {
 "nothing broken": ("WAVES = 4", "WAVES = 4"),
 "air made and lost in a room (one sign flipped)": ("size * (height(x - r, y, *now) - height(x + r, y, *now))", "size * (height(x + r, y, *now) - height(x - r, y, *now))"),
 "blows through furniture and inside walls": ("in boxes:", "in boxes[:0]:"),
 "blows through the outside walls": ("(x, room[0] - x, y, room[1] - y)", "(9.0, 9.0)"),
 "blows through one outside wall": ("(x, room[0] - x, y, room[1] - y)", "(x, y, room[1] - y)"),
 "walls only count side to side": (" + max(y0 - y, y - y1, 0.0) ** 2", ""),
 "a third too fast": ("STRENGTH = 0.85", "STRENGTH = 1.13"),
 "ignores the speed you ask for": ("STRENGTH * speed", "STRENGTH * 0.05"),
 "turns 10 times too fast": ("TURN_S = 120, 600", "TURN_S = 12, 60"),
 "never turns": ("pace * clock", "pace * 0.0"),
 "every trip has the same air": ('way, wide = rng', 'rng = np.random.default_rng(0)\n    way, wide = rng'),
 "every trip starts at the same point": ("rng.uniform(-np.pi, np.pi, WAVES)])", "np.zeros(WAVES)])"),
 "she feels it at her middle, not across her": ("size, now = STRENGTH * speed / (2 * r)", "r = 0.001\n    size, now = STRENGTH * speed / (2 * r)"),
 "she feels it across half of her": ("size, now = STRENGTH * speed / (2 * r)", "r = r / 2\n    size, now = STRENGTH * speed / (2 * r)"),
 "whirls far too small": ("WAVE_M = 3, 8", "WAVE_M = 0.6, 1.6"),
 "speed grows wrong away from walls": ("crowd ** -0.25", "crowd ** -0.5"),
 "waves mix up x and y": ("ky * y", "kx * y"),
}


def failures():
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no", "test_home_air.py", "-k", "not rarely"],
                         cwd=HOME_AIR.parent, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
    assert " passed" in out or " failed" in out, out
    return sorted({line.split("::")[1].split("[")[0].split(" ")[0][5:] for line in out.splitlines() if line.startswith("FAILED")})


try:
    for name, (good, bad) in BREAKS.items():
        assert GOOD.count(good) == 1, name
        HOME_AIR.write_text(GOOD.replace(good, bad), encoding="utf-8", newline="\n")
        print(f"{name}: {', '.join(failures()) or 'nothing failed'}", flush=True)
finally:
    HOME_AIR.write_text(GOOD, encoding="utf-8", newline="\n")
