import numpy as np
import belfy_env as E

CELL = 0.05
UNKNOWN, OPEN, WALL = 0, 1, 2
WINDOW = 10
BIG = 0.3
NEAR = 20
STEPS = [(di, dj, np.hypot(di, dj) * CELL) for di in (-1, 0, 1) for dj in (-1, 0, 1) if di or dj]
REACH = int(round((E.RADIUS - 0.03) / CELL))
DISK = [(di, dj) for di in range(-REACH, REACH + 1) for dj in range(-REACH, REACH + 1) if di * di + dj * dj <= REACH * REACH]


def shift_pairs(n, di, dj):
    nx, ny = n
    return (slice(max(di, 0), nx + min(di, 0)), slice(max(dj, 0), ny + min(dj, 0))), \
           (slice(max(-di, 0), nx + min(-di, 0)), slice(max(-dj, 0), ny + min(-dj, 0)))


class FeelerMap:
    def __init__(self, room, lead=0.0):
        self.lead = lead
        self.n = tuple(np.ceil(np.asarray(room, float) / CELL).astype(int))
        self.grid = np.zeros(self.n, np.int8)
        self.stop, self.age = None, 99

    def cell(self, p):
        return tuple(np.clip((np.asarray(p, float) / CELL).astype(int), 0, np.array(self.n) - 1))

    def see(self, pos, heading, dists, max_range=E.FEELER_RANGE):
        for a, d in zip(heading + np.arange(len(dists)) * (2 * np.pi / len(dists)), dists):
            u = np.array([np.cos(a), np.sin(a)])
            pts = pos + np.arange(0.0, d, CELL / 2)[:, None] * u
            i, j = np.clip((pts / CELL).astype(int), 0, np.array(self.n) - 1).T
            self.grid[i, j] = np.where(self.grid[i, j] == WALL, WALL, OPEN)
            if d < max_range - 1e-6:
                self.grid[self.cell(pos + (d + CELL / 2) * u)] = WALL

    def _ok(self, *keep):
        bad = np.zeros(self.n, bool)
        wall = self.grid == WALL
        for di, dj in DISK:
            src, dst = shift_pairs(self.n, di, dj)
            bad[dst] |= wall[src]
        for p in keep:
            ci, cj = self.cell(p)
            bad[max(ci - REACH, 0):ci + REACH + 1, max(cj - REACH, 0):cj + REACH + 1] = False
        return ~bad

    def _field(self, src, ok):
        d = np.where(src & ok, 0.0, np.inf)
        while True:
            old = d.copy()
            for di, dj, c in STEPS:
                a, b = shift_pairs(self.n, di, dj)
                np.minimum(d[b], d[a] + c, out=d[b])
            d[~ok] = np.inf
            if np.array_equal(old, d):
                return d

    def _unknown_share(self, unknown):
        s = np.pad(unknown.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        nx, ny = self.n
        i0, i1 = np.clip(np.arange(nx) - WINDOW, 0, nx), np.clip(np.arange(nx) + WINDOW + 1, 0, nx)
        j0, j1 = np.clip(np.arange(ny) - WINDOW, 0, ny), np.clip(np.arange(ny) + WINDOW + 1, 0, ny)
        count = s[i1][:, j1] - s[i0][:, j1] - s[i1][:, j0] + s[i0][:, j0]
        return count / ((2 * WINDOW + 1) ** 2)

    def _clear(self, p, q, ok):
        steps = max(int(np.linalg.norm(q - p) / (CELL / 2)), 1)
        i, j = np.array([self.cell(p + (q - p) * t) for t in np.linspace(0, 1, steps + 1)]).T
        return bool(ok[i, j].all())

    def next_stop(self, pos, nest):
        self.age += 1
        if self.age < 5 and self.stop is not None:
            return self.stop
        self.age = 0
        if nest is not None:
            ok = self._ok(pos, nest)
            src = np.zeros(self.n, bool)
            src[self.cell(nest)] = True
            goal = np.asarray(nest, float)
        else:
            ok = self._ok(pos)
            unknown = self.grid == UNKNOWN
            near_unknown = np.zeros(self.n, bool)
            for di, dj, _ in STEPS:
                a, b = shift_pairs(self.n, di, dj)
                near_unknown[b] |= unknown[a]
            src = (self.grid == OPEN) & near_unknown & (self._unknown_share(unknown) >= BIG)
            ci, cj = self.cell(pos)
            ii, jj = np.ogrid[:self.n[0], :self.n[1]]
            src &= (ii - ci) ** 2 + (jj - cj) ** 2 > NEAR ** 2
            goal = None
        d = self._field(src, ok)
        here = self.cell(pos)
        if not np.isfinite(d[here]):
            self.stop = goal if goal is not None else np.asarray(pos, float)
            return self.stop
        path = [here]
        while d[path[-1]] > 0 and len(path) < 400:
            ci, cj = path[-1]
            nxt = min(((ci + di, cj + dj) for di, dj, _ in STEPS if 0 <= ci + di < self.n[0] and 0 <= cj + dj < self.n[1]), key=lambda c: d[c])
            if d[nxt] >= d[path[-1]]:
                break
            path.append(nxt)
        points = [(np.array(c) + 0.5) * CELL for c in path]
        if goal is not None and d[path[-1]] == 0:
            points[-1] = goal
        self.stop = points[0]
        for p in reversed(points):
            if self._clear(np.asarray(pos, float), p, ok):
                self.stop = p
                break
        ahead = self.stop - np.asarray(pos, float)
        if goal is None and 0 < np.linalg.norm(ahead) < self.lead:
            self.stop = np.asarray(pos, float) + ahead / np.linalg.norm(ahead) * self.lead
        return self.stop
