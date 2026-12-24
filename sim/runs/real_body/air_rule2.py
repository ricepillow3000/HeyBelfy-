"""Rule 2 from AIR.md: is a way to look up the air good enough for the race?
python air_rule2.py fly FIRST LAST FILE   flies level 9 homes and saves every trip's numbers   python air_rule2.py judge FILE ...   gives the verdict over all parts"""
import sys

import numpy as np
from air_step_check import SCORES, SOON, WIDE, flown, ready
from real_body import pool

TRUTH, AIRS = (0.3 / 32, 1, 0.0), (0.05, 0.10)
WAYS = {"0.3 s, for the middle (today's fix)": (0.1, 3, SOON), "0.1 s": (0.1, 1, 0.0)}
LIMITS = 0.125, 0.032, 0.125, 0.125, 0.125, 0.065


def fly(homes):
    """One row a trip: AIRS, homes, then the truth and each way, then where she ends and SCORES."""
    rows = [[] for _ in AIRS]
    for n, home in enumerate(homes):
        for row, air in zip(rows, AIRS):
            env = ready(home, air)
            row.append([flown(env, home, step, env.pos) for step in (TRUTH, *WAYS.values())])
        if n % 100 == 99:
            print(n + 1, "homes flown", flush=True)
    return np.array(rows)


def judge(rows):
    """Does each way pass? A way passes when all of its ranges fit inside the limits, at every speed."""
    passed = [True] * len(WAYS)
    for air, trips in zip(AIRS, rows):
        truth = trips[:, 0, 2:]
        print(f"\n{len(trips)} homes, {100 * air:.0f} cm/s. The truth: " + ", ".join(f"{score} {m:.3f}" for score, m in zip(SCORES, truth.mean(0))))
        for k, name in enumerate(WAYS):
            off = (trips[:, k + 1, 2:] - truth) / truth.mean(0)
            gap, give = off.mean(0), WIDE * off.std(0, ddof=1) / len(off) ** 0.5
            fits = np.abs(gap) + give <= LIMITS
            passed[k] &= bool(fits.all())
            print(f"{name}: " + ", ".join(f"{score} {g:+.1%} +-{w:.1%} of {limit:.1%}{'' if ok else ' FAIL'}" for score, g, w, limit, ok in zip(SCORES, gap, give, LIMITS, fits)))
    print("\n" + ", ".join(f"{name}: {'PASS' if ok else 'FAIL'}" for name, ok in zip(WAYS, passed)))
    return passed


if __name__ == "__main__":
    if sys.argv[1] == "fly":
        np.save(sys.argv[4], fly(pool(range(int(sys.argv[2]), int(sys.argv[3]) + 1), [9])))
    else:
        judge(np.concatenate([np.load(part) for part in sys.argv[2:]], axis=1))
