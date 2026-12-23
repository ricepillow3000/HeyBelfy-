"""Fly the flights BEAM_FILM_PLAN.md asks for and pick the ones to film. The rule is in that file, written before the flights.

Run: python beam_film.py DIR   (every flight goes in DIR, the table and the two picked flights in beam_film/ here)
"""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import trip
from real_body import DT, GENTLE

PLAN, SEEDS, SECONDS = "site85_10aa8e7b", range(10_300, 10_320), 240
KEPT = pathlib.Path(__file__).resolve().parent / "beam_film"
SAME_TOUCH = round(1 / DT)


def touches(hits):
    """Every touch as (first step, last step, fastest m/s). Letting go for under a second is still the same touch."""
    runs = []
    for k, hit in enumerate(hits):
        if hit > 0 and runs and k - runs[-1][1] <= SAME_TOUCH:
            runs[-1] = (runs[-1][0], k, max(runs[-1][2], hit))
        elif hit > 0:
            runs.append((k, k, hit))
    return runs


def row(flown):
    found = touches(flown["hits"])
    hard = sum(fastest > GENTLE for *_, fastest in found)
    return {"seed": flown["seed"], "hard_hits": hard, "soft_touches": len(found) - hard, "hardest_m_s": max(flown["hits"]), "touching_s": round(sum(h > 0 for h in flown["hits"]) * DT, 1),
            "floor_seen_m2": flown["floor_seen_m2"], "top_speed_m_s": max(flown["speed"]), "lies": len(trip.lies(flown))}


def pick(rows):
    good = [r for r in rows if not r["hard_hits"] and not r["lies"]]
    return max(good, key=lambda r: (r["floor_seen_m2"], -r["seed"]))["seed"] if good else None


def one(job):
    sensors, seed, out = job
    flown = trip.fly(seed, PLAN, sensors, seconds=SECONDS)
    (out / f"{sensors}_{seed}.json").write_text(json.dumps(flown, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    return row(flown)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    KEPT.mkdir(exist_ok=True)
    table = {"home": PLAN, "seconds": SECONDS, "brain": trip.BRAIN.name, "hard_is_over_m_s": GENTLE}
    with ProcessPoolExecutor(2) as pool:
        for sensors in ("nose", "both"):
            rows = list(pool.map(one, [(sensors, seed, out) for seed in SEEDS]))
            table[sensors] = {"flights": len(rows), "flights_with_a_hard_hit": sum(r["hard_hits"] > 0 for r in rows), "picked": pick(rows), "rows": rows}
            print(sensors, {k: v for k, v in table[sensors].items() if k != "rows"}, *rows, sep="\n", flush=True)
            if table[sensors]["picked"]:
                (KEPT / f"{sensors}.json").write_bytes((out / f"{sensors}_{table[sensors]['picked']}.json").read_bytes())
    (KEPT / "table.json").write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
