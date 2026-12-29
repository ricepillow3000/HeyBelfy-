"""Draws practice houses from above and counts their pieces. Run: python top_view.py OUT.png COUNTS.txt"""
import collections
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
import homes

HOSTS = ("tv_stand", "kitchen_counter", "stove", "dining_table")
SHOW, COUNT = range(10000, 10006), range(10000, 10200)


def draw(ax, home):
    ax.add_patch(Rectangle((0, 0), *home["size"], color="#f4efe6", lw=0))
    for x0, y0, x1, y1 in home["walls"]:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color="#4a4a4a", lw=0))
    for p, solid in sorted(zip(home["furniture"], homes.solid(home)), key=lambda q: q[0]["height"]):
        x0, y0, x1, y1 = p["rect"]
        color = "#cfe3f1" if not solid else "#e58b6b" if p["type"] not in homes.SOFT else "#f3c56b"
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=color, edgecolor="#333", lw=0.5, ls="--" if p.get("underside") else "-", alpha=0.85, zorder=2))
        up = y1 - y0 > x1 - x0
        away = -0.36 * min(x1 - x0, y1 - y0) * np.array(homes.NORMAL[p["wall"]]) * (p["type"] in HOSTS)
        ax.text((x0 + x1) / 2 + away[0], (y0 + y1) / 2 + away[1], p["type"].replace("_", " "), fontsize=5, ha="center", va="center", rotation=90 * up)
    for kind, (x0, y0, x1, y1) in zip(home["kinds"], home["rooms"]):
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, kind.replace("_", " ").upper(), fontsize=13, ha="center", va="center", color="#1b4f72", alpha=0.45, zorder=1.5)
    ax.plot(*home["start"], "o", color="green", ms=4)
    ax.plot(*home["nest"], "*", color="purple", ms=7)
    ax.set(xlim=(0, home["size"][0]), ylim=(0, home["size"][1]), aspect="equal", title=f"seed {home['seed']}: {home['size'][0]:.1f} x {home['size'][1]:.1f} m")
    ax.title.set_fontsize(13)
    ax.axis("off")


def main(out, counts):
    fig, axes = plt.subplots(3, 2, figsize=(26, 23))
    for ax, seed in zip(axes.flat, SHOW):
        draw(ax, homes.make_home(seed, homes.HOUSEHOLD))
    fig.suptitle("Practice houses from above. Red: solid and hard. Yellow: solid and soft. Blue: low, she flies over it. Dashed: hangs. Green dot: start. Star: nest.", fontsize=16, y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.975))
    fig.savefig(out, dpi=110)
    made = [homes.make_home(seed, homes.HOUSEHOLD) for seed in COUNT]
    rooms = collections.Counter(k for home in made for k in home["kinds"])
    pieces, solid = collections.Counter(), collections.Counter()
    for home in made:
        for p, s in zip(home["furniture"], homes.solid(home)):
            pieces[p["type"]] += 1
            solid[p["type"]] += s
    lines = [f"{len(made)} practice houses, seeds {COUNT[0]} to {COUNT[-1]}, {sum(pieces.values())} pieces, {sum(solid.values())} solid", "", "room: how many"]
    lines += [f"{k}: {n}" for k, n in rooms.most_common()] + ["", "piece: how many, how many are solid boxes for her"]
    lines += [f"{k}: {n}, {solid[k]}" for k, n in pieces.most_common()]
    pathlib.Path(counts).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(lines[0])


if __name__ == "__main__":
    main(*sys.argv[1:])
