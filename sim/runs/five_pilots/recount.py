"""Counts everything again from the saved paths, with none of the code that flew or drew them. Run: python recount.py trips.npz

Whole in a room here means: her middle is in the room and her round balloon touches no doorway. cross_house.py follows her from door to door instead."""
import json
import sys

import numpy as np

with np.load(sys.argv[1]) as f:
    about = json.loads(f["about"].item())
    logs = {k: f[k] for k in f.files if "|" in k}

got, starts, wide, close = {}, {}, 0, 9.0
for key, log in logs.items():
    seed, pilot = key.split("|")
    home, x, y = about["homes"][seed], log[:, 0], log[:, 1]
    away = lambda r: np.sqrt(np.clip(np.maximum(r[0] - x, x - r[2]), 0, None) ** 2 + np.clip(np.maximum(r[1] - y, y - r[3]), 0, None) ** 2)
    clear = np.min([away(d) for d in home["doors"]], axis=0) >= home["radius"] - 0.001
    inside = [clear & np.any([away(r) == 0 for r in rects], axis=0) for rects in home["rooms"]]
    began = next(k for k, rects in enumerate(home["rooms"]) if any(away(r)[0] == 0 for r in rects))
    entered = {k: int(np.argmax(i)) for k, i in enumerate(inside) if i.any() and k != began}
    wide += sum(max(d[2] - d[0], d[3] - d[1]) > 1.2 for d in home["doors"])
    close = min(close, min(float(away(b).min()) for b in home["boxes"]), float(np.min([x, y, home["size"][0] - x, home["size"][1] - y])))
    got[key] = (len(entered), int((log[:, 4] > 0).sum()), len(log), entered)
    starts.setdefault(seed, set()).add((x[0], y[0], log[0, 2]))

print("trips", len(got), "homes", len(starts), "looks", {g[2] for g in got.values()}, "minutes", {(g[2] - 1) * about["tick_s"] / 60 for g in got.values()})
print("same start for all 5 in every home:", all(len(s) == 1 for s in starts.values()))
print("wide openings:", wide, "| her middle's closest to anything:", round(close, 3), "m, her balloon is", about["homes"]["44700"]["radius"], "m")
shown = next(s for s in sorted(starts) if any(got[f"{s}|{p}"][0] for p in about["pilots"]))
print("first home with a new room:", shown)
saved = {(str(r["home"]), r["pilot"]): (r["new"], r["hard"]) for r in about["rows"]}
print("trips where this count and the saved one differ:", [(k, got["|".join(k)][:2], v) for k, v in saved.items() if got["|".join(k)][:2] != v])
for p in about["pilots"]:
    n = [got[f"{s}|{p}"][0] for s in starts]
    mean = sum(n) / len(n)
    give = 1.96 * (sum((v - mean) ** 2 for v in n) / (len(n) - 1)) ** 0.5 / len(n) ** 0.5
    here = got[f"{shown}|{p}"]
    print(f"{p}: here {here[0]} new, {here[1]} hard, got in at {[round(t * about['tick_s']) for t in here[3].values()]} s | {len(n)} homes {mean:.2f} ({max(0, mean - give):.2f} to {mean + give:.2f}), some in {sum(v > 0 for v in n)}, hard {sum(got[f'{s}|{p}'][1] for s in starts)}")
w, f = (np.array([got[f"{s}|{p}"][0] for s in starts], float) for p in ("forward", "wall"))
d = w - f
print(f"always forward minus fixed wall, home by home: {d.mean():+.2f} ({d.mean() - 1.96 * d.std(ddof=1) / len(d) ** 0.5:+.2f} to {d.mean() + 1.96 * d.std(ddof=1) / len(d) ** 0.5:+.2f})")
