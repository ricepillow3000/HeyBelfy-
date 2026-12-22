"""Puts two flight logs from flight_log.py side by side, prints a table and saves a picture.

    python compare.py real.jsonl sim.jsonl --png compare.png
"""

import argparse
import json
import pathlib
import statistics
from collections import Counter

SLOW_MM = 900
MOVES = ("stop", "forward", "back", "left", "right")
SENSORS = (("front", "forward_mm", 0), ("left", "angled_mm", 1))
COLORS = ("#257de0", "#f47230")

ROWS = [
    ("requests", "requests", "{}"),
    ("bad lines", "bad_lines", "{}"),
    ("lost requests", "lost", "{}"),
    ("lost share", "lost_share", "{:.1%}"),
    ("round trip median ms", "rtt_median_ms", "{:.1f}"),
    ("round trip worst ms", "rtt_max_ms", "{:.1f}"),
    ("front distance mean m", "front_mean_m", "{:.2f}"),
    ("front distance spread m", "front_spread_m", "{:.2f}"),
    ("left distance mean m", "left_mean_m", "{:.2f}"),
    ("left distance spread m", "left_spread_m", "{:.2f}"),
    ("reflex on share", "reflex_share", "{:.1%}"),
    ("reflex starts", "reflex_starts", "{}"),
    ("coasting share", "coasting_share", "{:.1%}"),
    ("walls getting close", "walls_close", "{}"),
    ("slowing after wall s", "slow_after_wall_s", "{:.2f}"),
]


def parsed(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


FIELDS = {"t", "path", "query", "status_code", "body", "rtt_ms"}


def usable(r):
    return isinstance(r, dict) and FIELDS <= r.keys() and isinstance(r["t"], (int, float)) and isinstance(r["query"], dict)


def load(path):
    lines = [parsed(line) for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    records = sorted((r for r in lines if usable(r)), key=lambda r: r["t"])
    return records, len(lines) - len(records)


def answered(records):
    return [r for r in records if r["path"] == "/status" and r["status_code"] == 200]


def statuses(records):
    return [(r["t"], s) for r in answered(records) if (s := parsed(r["body"])) is not None]


def readings(sts, name, i):
    return [(t, s[name] / 1000) for t, s in sts if s["tof_ok"][i] and 0 < s[name] < 9999]


def slow_after_wall(sts):
    delays, starts, start, was_close = [], 0, None, False
    for t, s in sts:
        nearest = min([s[name] for _, name, i in SENSORS if s["tof_ok"][i]], default=9999)
        close = nearest < SLOW_MM
        push = (s["power_left"] + s["power_right"]) / 2
        if start and push < start[1]:
            delays.append(t - start[0])
            start = None
        if not close:
            start = None
        elif not was_close and push > 0:
            start, starts = (t, push), starts + 1
        was_close = close
    return starts, delays


def summarize(records, bad_lines=0):
    sts = statuses(records)
    rtts = [r["rtt_ms"] for r in records if r["status_code"]]
    lost = sum(1 for r in records if not r["status_code"])
    commands = Counter(r["query"].get("go") for r in records if r["path"] == "/cmd")
    moves = sum(commands[m] for m in MOVES)
    escaping = [s["escaping"] for _, s in sts]
    starts, delays = slow_after_wall(sts)
    out = {
        "requests": len(records),
        "bad_lines": bad_lines + len(answered(records)) - len(sts),
        "lost": lost,
        "lost_share": lost / len(records) if records else None,
        "rtt_median_ms": statistics.median(rtts) if rtts else None,
        "rtt_max_ms": max(rtts, default=None),
        "reflex_share": sum(escaping) / len(escaping) if escaping else None,
        "reflex_starts": sum(1 for a, b in zip([False, *escaping], escaping) if b and not a),
        "commands": dict(commands),
        "coasting_share": commands["stop"] / moves if moves else None,
        "walls_close": starts,
        "slow_after_wall_s": statistics.median(delays) if delays else None,
    }
    for label, name, i in SENSORS:
        ms = [m for _, m in readings(sts, name, i)]
        out[f"{label}_mean_m"] = statistics.mean(ms) if ms else None
        out[f"{label}_spread_m"] = statistics.pstdev(ms) if ms else None
    return out


def table(names, summaries):
    goes = sorted({go for s in summaries for go in s["commands"]})
    rows = [(label, [None if s[key] is None else fmt.format(s[key]) for s in summaries]) for label, key, fmt in ROWS]
    rows += [(f"sent {go}", [str(s["commands"].get(go, 0)) for s in summaries]) for go in goes]
    lines = [f"{'':<26}" + "".join(f"{n:>14}" for n in names)]
    lines += [f"{label:<26}" + "".join(f"{v or '-':>14}" for v in values) for label, values in rows]
    return "\n".join(lines)


def picture(names, logs, png):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    panels = [(f"{label} distance (m)", lambda recs, n=name, i=i: readings(statuses(recs), n, i)) for label, name, i in SENSORS]
    panels.append(("round trip (ms)", lambda recs: [(r["t"], r["rtt_ms"]) for r in recs if r["status_code"]]))
    for ax, (title, points) in zip(axes, panels):
        for name, recs, color in zip(names, logs, COLORS):
            xy, t0 = points(recs), recs[0]["t"] if recs else 0
            ax.plot([x - t0 for x, _ in xy], [y for _, y in xy], color=color, linewidth=2, label=name)
        ax.set_title(title, loc="left", fontsize=11, color="#191919")
        ax.grid(color="#e6e6e6", linewidth=0.8)
        ax.tick_params(colors="#666666")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].legend(frameon=False)
    axes[-1].set_xlabel("seconds since her first request", color="#666666")
    fig.tight_layout()
    fig.savefig(png, dpi=120)
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare two Belfy flight logs")
    parser.add_argument("logs", nargs=2, help="two JSON lines files from flight_log.py, like real.jsonl sim.jsonl")
    parser.add_argument("--png", default="compare.png", help="where to save the picture")
    args = parser.parse_args(argv)
    names = [pathlib.Path(p).stem for p in args.logs]
    loaded = [load(p) for p in args.logs]
    logs = [recs for recs, _ in loaded]
    print(table(names, [summarize(recs, bad) for recs, bad in loaded]))
    picture(names, logs, args.png)
    print(f"Saved {args.png}")


if __name__ == "__main__":
    main()
