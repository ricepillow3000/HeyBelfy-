"""Draw a real apartment from above, before and after, with every piece named but the pictures on the walls, from the house files real_home.py writes.

Run: python top_view.py site210_3c3b1d6c site85_10aa8e7b
"""
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NEW, OLD, FLOOR, WALL, WINDOW = "#f4a259", "#a9bcd0", "#fbf7ef", "#6b6b6b", "#bfe3f2"


def box(ax, r, **look):
    ax.add_patch(Rectangle(r[:2], r[2] - r[0], r[3] - r[1], **look))


def draw(ax, house, before):
    for r in house["walls"]:
        box(ax, r, color=WALL, lw=0)
    for r in [x for k in ("rooms", "doors") for room in house[k] for x in room["rects"]]:
        box(ax, r, color=FLOOR, lw=0)
    for r in [x for w in house["windows"] for x in w["rects"]]:
        box(ax, r, color=WINDOW, lw=0)
    for i, p in enumerate(house["furniture"]):
        p["top"] = p["lift"] + p["height"] + max([d["height"] for d in house["decor"] if d.get("on") == i], default=0)
    pieces = [p for p in house["furniture"] if not p["type"].startswith("art")] + [{**d, "lift": 0, "top": d["height"]} for d in house["decor"] if d["type"] == "floor_lamp"]
    for room in house["rooms"]:
        x0, y0, x1, y1 = max(room["rects"], key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
        spots = [(x0 + 0.1 + i * 0.1, y0 + 0.1 + j * 0.1) for j in range(int((y1 - y0 - 0.4) * 10)) for i in range(max(1, int((x1 - x0 - 1.5) * 10)))]
        x, y = next((s for s in spots if not any(p["rect"][0] < s[0] + 1.4 and p["rect"][2] > s[0] and p["rect"][1] < s[1] + 0.35 and p["rect"][3] + (p["type"] == "towel_rail") * 0.3 > s[1] for p in pieces)), spots[0])
        ax.text(x, y, room["type"].replace("_", " ").lower(), fontsize=11, color="#8a7a5c", weight="bold", va="bottom")
    for p in sorted(pieces, key=lambda p: p["lift"]):
        x0, y0, x1, y1 = p["rect"]
        high = p["lift"] > 1
        solid = p["lift"] < 1.65 and p["top"] > 0.85
        box(ax, p["rect"], facecolor="none" if high else NEW if p["type"] not in before else OLD, edgecolor="#a3123a" if high else "#222222", lw=1.4 if high else 0.8, ls="--" if high else "-", alpha=1 if solid else 0.45)
        out = {"S": (0, -1), "N": (0, 1), "W": (-1, 0), "E": (1, 0)}[p["wall"]] if high and p["type"] != "hanging_lamp" else (0, 0)
        rail = p["type"] == "towel_rail"
        out = (-out[0], -out[1]) if rail else out
        at = ((x0 + x1) / 2 + out[0] * ((x1 - x0) / 2 + 0.17), (y0 + y1) / 2 + out[1] * ((y1 - y0) / 2 + 0.17))
        dy = 0.13 if p["type"] == "hanging_lamp" else -0.2 if p["type"] == "dining_table" else 0
        ax.text(at[0], at[1] + dy, p["type"].replace("_", "\n" if out == (0, 0) and max(x1 - x0, y1 - y0) < 1.1 and p["type"] != "hanging_lamp" else " "), fontsize=7.5, linespacing=0.9, ha="center", va="center", rotation=90 if y1 - y0 > 1.15 * (x1 - x0) else 0,
                color="white" if out != (0, 0) and not rail else "#a3123a" if high else "black")
    for p in house["people"]:
        ax.plot(*p["at"], "o", ms=11, color="#3a7d44")
        ax.text(*p["at"], "person", fontsize=7, ha="center", va="center")
    ax.plot(*house["nest"], "*", ms=15, color="#d7263d")
    ax.text(house["nest"][0], house["nest"][1] - 0.25, "charger", fontsize=7, ha="center", va="center")
    ax.set_xlim(0, house["size"][0])
    ax.set_ylim(0, house["size"][1])
    ax.set_aspect("equal")
    ax.axis("off")


def main():
    for name in sys.argv[1:]:
        files = [HERE / f"before_{name}.json", ROOT / "sim" / "godot" / "fixtures" / f"real_{name}.json"]
        before, after = (json.loads(f.read_text(encoding="utf-8")) for f in files)
        old = {p["type"] for p in before["furniture"]} | {"floor_lamp", "kitchen_counter"}
        wide, high = after["size"]
        fig, axes = plt.subplots(1, 2, figsize=(2 * wide * 0.95, high * 0.95 + 1), dpi=100)
        for ax, house, title in zip(axes, (before, after), ("before", "after")):
            draw(ax, house, old)
            ax.set_title(f"{name.split('_')[0]}, {title}", fontsize=16)
        fig.text(0.5, 0.01, "orange = new, blue = was there, red dashes = hangs, pale = lower than Belfy flies, so she floats over it (a tv or lamp on top counts), pale blue in a wall = window. Pictures on walls are not drawn.   Floor plan: Swiss Dwellings by Archilyse AG, CC BY 4.0", ha="center", fontsize=11)
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        png = HERE / f"{name}.png"
        fig.savefig(png, bbox_inches="tight")
        plt.close(fig)
        froms = "".join(f"from: {f.relative_to(ROOT).as_posix()}\n" for f in files)
        pathlib.Path(f"{png}.proof.txt").write_text(f"made by: python sim/runs/household_apartments/top_view.py {name}\n{froms}", encoding="utf-8", newline="\n")
        print("wrote", png)


if __name__ == "__main__":
    main()
