"""The ladder's pre-check: fly brains zero-shot on every level of validation rooms and print and draw how they did.
Run: python scoreboard.py passed-backup/<brain>.zip more-brains.zip (paths inside sim/models) --trips 100 --out <png>"""
import argparse
import subprocess
from pathlib import Path

import numpy as np

import homes
import snapshot
from belfy_env import room_scale
from lessons import LESSONS


def score(pick, stack, seeds):
    if not all(s in homes.VALID for s in seeds):
        raise ValueError(f"fly validation rooms only, seeds {homes.VALID.start} to {homes.VALID.stop - 1}")
    rows = []
    for level in range(homes.LEVELS + 1):
        trips = [snapshot.fly(pick, level, s, stack) for s in seeds]
        rows.append({
            "level": level,
            "home": 100 * np.mean([t["reached"] for t in trips]),
            "bumps": np.mean([t["hits"] for t in trips]),
            "steps": np.mean([t["steps"] / room_scale(np.array(t["home"]["size"])) for t in trips]),
            "trips": len(trips),
        })
    return rows


def draw(results):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    width = 0.8 / len(results)
    for ax, key, bar, label in zip(axes, ("home", "bumps"), (LESSONS[-1].min_success, LESSONS[-1].max_hits), ("home % per trip", "bumps per trip")):
        for i, (name, rows) in enumerate(results.items()):
            ax.bar([r["level"] + (i - (len(results) - 1) / 2) * width for r in rows], [r[key] for r in rows], width, label=name)
        ax.axhline(bar, linestyle="--", color="black")
        ax.set(xlabel="level", ylabel=label)
    axes[0].legend(fontsize=7, loc="upper left", bbox_to_anchor=(0, -0.15), ncol=2)
    return fig


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("brains", nargs="+", help="zips inside sim/models")
    ap.add_argument("--trips", type=int, default=100)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    if not 1 <= args.trips <= len(homes.VALID):
        ap.error(f"--trips must be 1 to {len(homes.VALID)}, got {args.trips}")
    results = {}
    for name in args.brains:
        model, stack = snapshot.load(name)
        pick = lambda obs: int(model.predict(obs, deterministic=True)[0])
        results[name] = score(pick, stack, list(homes.VALID)[: args.trips])
        print(name)
        print("level  home%  bumps  steps  trips")
        for r in results[name]:
            print(f"{r['level']:5d}  {r['home']:5.1f}  {r['bumps']:5.2f}  {r['steps']:5.0f}  {r['trips']:5d}")
    commit = subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True, text=True, cwd=Path(__file__).parent).stdout.strip()
    fig = draw(results)
    fig.suptitle(f"{', '.join(Path(n).name for n in results)} @ {commit}")
    fig.savefig(args.out, dpi=110, bbox_inches="tight")
    print("saved", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
