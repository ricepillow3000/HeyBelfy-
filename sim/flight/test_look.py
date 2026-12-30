"""What we draw fills the boxes she bumps into, and nothing else sticks out. Run: python test_look.py"""

import numpy as np
import pytest

pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

import scene
from belfy3d import HERE, ROOM, TALL


def covers(points, low, high, flat):
    a, b = (k for k in range(3) if k != flat)
    grid = np.zeros((40, 40), bool)
    lo, hi = points.min(1), points.max(1)
    at = [(np.arange(40) + 0.5) / 40 * (high[k] - low[k]) + low[k] for k in (a, b)]
    for x0, x1, y0, y1 in zip(lo[:, a], hi[:, a], lo[:, b], hi[:, b], strict=True):
        grid[np.ix_((at[0] >= x0 - 0.004) & (at[0] <= x1 + 0.004), (at[1] >= y0 - 0.004) & (at[1] <= y1 + 0.004))] = True
    return grid.mean()


def test_look(homes=60):
    saved = np.load(HERE / "homes_score_0.71.npz")["home"]
    out, least, seen, far, count = 0.0, 1.0, 1.0, 0.0, 0
    for home in saved[:: len(saved) // homes][:homes]:
        wide, deep, n, walls = float(home[0]), float(home[1]), int(home[4]), int(home[5])
        rows = home[7 : 7 + 4 * n].reshape(-1, 4).astype(float)
        solid = [((*r[:2], 0), (*r[2:], ROOM if k < walls else TALL)) for k, r in enumerate(rows)]
        solid += [((-0.1, -0.1, 0), (0, deep + 0.1, ROOM)), ((wide, -0.1, 0), (wide + 0.1, deep + 0.1, ROOM))]
        solid += [((0, -0.1, 0), (wide, 0, ROOM)), ((0, deep, 0), (wide, deep + 0.1, ROOM))]
        solid = np.array(solid)
        pieces = scene.furnished(home)
        for k, (low, high) in enumerate(solid):
            mine = [p for p in pieces if p.box == k]
            assert mine, f"box {k} has nothing drawn in it"
            points = scene.blocks(np.array([p.low for p in mine]), np.array([p.high for p in mine]), 0.004)[0]
            points = points.reshape(len(mine), 24, 3)
            lo, hi = points.min((0, 1)), points.max((0, 1))
            out = max(out, (low - lo).max(), (hi - high).max())
            least = min(least, ((hi - lo) / (high - low)).min())
            seen = min(seen, *(covers(points, low, high, flat) for flat in range(3)))
            count += 1
        for p in (p for p in pieces if p.box is None):
            grid = np.stack(np.meshgrid(*(np.linspace(a, b, 9) for a, b in zip(p.low, p.high, strict=True))), -1).reshape(-1, 1, 3)
            gap = np.linalg.norm(np.maximum(np.maximum(solid[:, 0] - grid, grid - solid[:, 1]), 0), axis=2).min(1)
            far = max(far, np.minimum(gap, np.abs(grid[:, 0, 2])).max())
    print(f"{homes} homes, {count} boxes: sticks out {out * 100:.2f} cm, fills {least:.1%} of the smallest side,")
    print(f"covers {seen:.1%} of the emptiest view, flat things reach {far * 100:.1f} cm from a wall or floor")
    assert out <= 0.01 and least >= 0.9 and seen >= 0.9 and far <= 0.031


if __name__ == "__main__":
    test_look()
    print("pass")
