"""The sums behind the race rules. Run: python sums.py practice.csv"""
import csv
import math
import pathlib
import sys

import numpy as np

Z80, Z95, Z_FOUR = 0.8416, 1.96, 2.4977


def at_most(k, mean):
    return sum(math.exp(-mean) * mean ** i / math.factorial(i) for i in range(k + 1))


def homes_for_floor(sd, gap, z):
    return math.ceil(((z + Z80) * sd / gap) ** 2)


def homes_for_hits(a, b):
    return math.ceil((Z95 + Z80) ** 2 * (a + b) / (a - b) ** 2)


def ceiling(k, n):
    rates = np.linspace(0, 0.1, 100_001)
    return next(r for r in rates if at_most(k, r * n) <= 0.05)


def seed_power(n, gap, tries=200_000):
    rng = np.random.default_rng(0)
    crit = {3: 2.776, 5: 2.306, 10: 2.101}[n]
    a, b = rng.normal(0, 1, (tries, n)), rng.normal(gap, 1, (tries, n))
    t = (b.mean(1) - a.mean(1)) / np.sqrt((a.var(1, ddof=1) + b.var(1, ddof=1)) / n)
    return float((abs(t) > crit).mean())


rows = list(csv.DictReader(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()))
for eyes in ("front", "both"):
    for level in ("0", "9"):
        got = {p: np.array([[float(r["floor_m2"]), int(r["hard_hits"])] for r in rows if (r["eyes"], r["level"], r["player"]) == (eyes, level, p)]) for p in ("brain", "rule")}
        gap = got["rule"][:, 0] - got["brain"][:, 0]
        sd, n = gap.std(ddof=1), len(gap)
        print(f"{eyes} L{level}: {n} homes, brain {got['brain'][:, 0].mean():.2f} m2 {int(got['brain'][:, 1].sum())} hits, rule {got['rule'][:, 0].mean():.2f} m2 {int(got['rule'][:, 1].sum())} hits, "
              f"rule minus brain {gap.mean():+.2f} +-{Z95 * sd / math.sqrt(n):.2f}, spread of the gap {sd:.2f}, homes to see 0.3 m2: {homes_for_floor(sd, 0.3, Z95)} for one look, {homes_for_floor(sd, 0.3, Z_FOUR)} for four")
for a, b in ((0.02, 0.01), (0.02, 0.005), (0.01, 0.005), (0.045, 0.02)):
    print(f"hits a trip {a} against {b}: {homes_for_hits(a, b)} trips each")
print(f"6 hits in 1200 trips: at worst {ceiling(6, 1200):.4f} a trip (95%)")
for r in (0.0025, 0.005, 0.01, 0.02):
    print(f"true rate {r}: passes 6 in 1200 {at_most(6, 1200 * r):.0%}, both levels {at_most(6, 1200 * r) ** 2:.0%} | 0 in the 400 sealed trips {at_most(0, 400 * r):.0%}, 3 or fewer {at_most(3, 400 * r):.0%}")
for n in (3, 5, 10):
    print(f"{n} training seeds each: a gap of 1, 1.5, 2, 2.5 seed spreads is seen", ", ".join(f"{seed_power(n, g):.0%}" for g in (1, 1.5, 2, 2.5)))
