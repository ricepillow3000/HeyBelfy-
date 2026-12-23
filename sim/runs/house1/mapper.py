import os
import numpy as np
from numba import njit
import belfy_env as E

CELL = 0.05
UNKNOWN, OPEN, WALL = 0, 1, 2
WINDOW = 10
BIG = 0.3
NEAR = 20
HALF = 2.0
MARGIN = 1.0
HIT = int(os.environ.get("MAP_HIT", "3"))
CAP = int(os.environ.get("MAP_CAP", "6"))
DETOUR = 2.0
LOOKS = int(os.environ.get("MAP_LOOKS", "10"))
PATCH = float(os.environ.get("MAP_PATCH", "2.0"))
STEPS = [(di, dj, np.hypot(di, dj) * CELL) for di in (-1, 0, 1) for dj in (-1, 0, 1) if di or dj]
REACH = int(round((E.RADIUS - 0.03) / CELL))
DISK = [(di, dj) for di in range(-REACH, REACH + 1) for dj in range(-REACH, REACH + 1) if di * di + dj * dj <= REACH * REACH]


def shift_pairs(n, di, dj):
    nx, ny = n
    return (slice(max(di, 0), nx + min(di, 0)), slice(max(dj, 0), ny + min(dj, 0))), \
           (slice(max(-di, 0), nx + min(-di, 0)), slice(max(-dj, 0), ny + min(-dj, 0)))


MOVES = np.array([s[:2] for s in STEPS])
COSTS = np.array([s[2] for s in STEPS])


@njit(cache=True)
def _wait(line, waiting, end, i, j):
    if not waiting[i, j]:
        waiting[i, j] = True
        line[end % len(line)] = i * waiting.shape[1] + j
        end += 1
    return end


@njit(cache=True)
def _settle(d, ok, moves, costs):
    nx, ny = d.shape
    line, waiting = np.empty(nx * ny, np.int64), np.zeros((nx, ny), np.bool_)
    head, end = 0, 0
    for i in range(nx):
        for j in range(ny):
            if d[i, j] < np.inf:
                end = _wait(line, waiting, end, i, j)
    while head < end:
        while head < end:
            i, j = divmod(line[head % len(line)], ny)
            head += 1
            waiting[i, j] = False
            for k in range(8):
                p, q = i + moves[k, 0], j + moves[k, 1]
                if 0 <= p < nx and 0 <= q < ny and ok[p, q] and d[i, j] + costs[k] < d[p, q]:
                    d[p, q] = d[i, j] + costs[k]
                    end = _wait(line, waiting, end, p, q)
        for k in range(8):
            di, dj = moves[k, 0], moves[k, 1]
            i0, i1, si = (nx - 1, 0, -1) if di < 0 else (0, nx - di, 1)
            j0, j1, sj = (ny - 1, 0, -1) if dj < 0 else (0, ny - dj, 1)
            for i in range(i0, i1, si):
                for j in range(j0, j1, sj):
                    if d[i + di, j + dj] + costs[k] < d[i, j]:
                        d[i, j] = d[i + di, j + dj] + costs[k]
                        if ok[i, j]:
                            end = _wait(line, waiting, end, i, j)
        for i in range(nx):
            for j in range(ny):
                if not ok[i, j]:
                    d[i, j] = np.inf
    return d


@njit(cache=True)
def _patches(unknown):
    nx, ny = unknown.shape
    size, line = np.zeros((nx, ny), np.int64), np.empty(nx * ny, np.int64)
    for i in range(nx):
        for j in range(ny):
            if not unknown[i, j] or size[i, j]:
                continue
            line[0], size[i, j], head, end = i * ny + j, -1, 0, 1
            while head < end:
                a, b = divmod(line[head], ny)
                head += 1
                for p, q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= p < nx and 0 <= q < ny and unknown[p, q] and not size[p, q]:
                        size[p, q], line[end] = -1, p * ny + q
                        end += 1
            for k in line[:end]:
                size[k // ny, k % ny] = end
    return size


class FeelerMap:
    def __init__(self, center, lead=0.0):
        self.lead = lead
        self.origin = np.asarray(center, float) - HALF
        self.n = (int(round(2 * HALF / CELL)),) * 2
        self.grid = np.zeros(self.n, np.int8)
        self.score = np.zeros(self.n, np.int8)
        self.looks = np.zeros(self.n, np.int16)
        self.stop, self.age = None, 99
        self.last = None, None
        self.people_now = np.zeros(0, int), np.zeros(0, int)

    def _index(self, p):
        return np.floor((np.asarray(p, float) - self.origin) / CELL).astype(int)

    def cell(self, p):
        return tuple(np.clip(self._index(p), 0, np.array(self.n) - 1))

    def _grow(self, lo, hi):
        low, high = self._index(lo - MARGIN), self._index(hi + MARGIN) - np.array(self.n) + 1
        if (low >= 0).all() and (high <= 0).all():
            return
        add_low = np.where(low < 0, -self._index(lo - 2 * MARGIN), 0).clip(0)
        add_high = np.where(high > 0, self._index(hi + 2 * MARGIN) - np.array(self.n) + 1, 0).clip(0)
        self.grid = np.pad(self.grid, list(zip(add_low, add_high)))
        self.score = np.pad(self.score, list(zip(add_low, add_high)))
        self.looks = np.pad(self.looks, list(zip(add_low, add_high)))
        self.origin = self.origin - add_low * CELL
        self.n = self.grid.shape

    def see(self, pos, heading, dists, max_range=E.FEELER_RANGE, people=None):
        dists = np.asarray(dists, float)
        angles = heading + np.arange(len(dists)) * (2 * np.pi / len(dists))
        u = np.stack([np.cos(angles), np.sin(angles)], 1)
        ends = pos + (dists[:, None] + CELL) * u
        self._grow(np.minimum(ends.min(0), pos), np.maximum(ends.max(0), pos))
        top = np.array(self.n) - 1
        counts = np.ceil(dists / (CELL / 2)).astype(int)
        k = np.arange(counts.max(initial=0))
        pts = pos + (k * (CELL / 2))[None, :, None] * u[:, None, :]
        i, j = np.clip(self._index(pts[k[None, :] < counts[:, None]]), 0, top).T
        self.score[i, j] = np.maximum(self.score[i, j] - 1, -CAP)
        hit = dists < max_range - 1e-6
        if people is not None:
            on = hit & people
            self.people_now = tuple(np.clip(self._index(pos + (dists[on, None] + CELL / 2) * u[on]), 0, top).T)
            hit &= ~people
        hi, hj = np.clip(self._index(pos + (dists[hit, None] + CELL / 2) * u[hit]), 0, top).T
        self.score[hi, hj] = np.minimum(self.score[hi, hj] + HIT, CAP)
        i, j = np.concatenate([i, hi]), np.concatenate([j, hj])
        self.grid[i, j] = np.where(self.score[i, j] > 0, WALL, OPEN)
        self._fill(pos, heading, dists)

    def _fill(self, pos, heading, dists):
        n, step = len(dists), 2 * np.pi / len(dists)
        (i0, j0), (i1, j1) = self.cell(pos - dists.max()), self.cell(pos + dists.max())
        view = self.grid[i0:i1 + 1, j0:j1 + 1]
        ii, jj = np.nonzero(view == UNKNOWN)
        rx, ry = self.origin[0] + (ii + i0 + 0.5) * CELL - pos[0], self.origin[1] + (jj + j0 + 0.5) * CELL - pos[1]
        k = np.floor((np.arctan2(ry, rx) - heading) / step).astype(int) % n
        free = np.minimum(dists[k], dists[(k + 1) % n]) * np.cos(step / 2) - CELL
        seen = np.hypot(rx, ry) < free
        view[ii[seen], jj[seen]] = OPEN

    def _ok(self, *keep, people=False):
        bad = np.zeros(self.n, bool)
        wall = self.grid == WALL
        if people:
            wall[self.people_now] = True
        for di, dj in DISK:
            src, dst = shift_pairs(self.n, di, dj)
            bad[dst] |= wall[src]
        for p in keep:
            ci, cj = self.cell(p)
            bad[max(ci - REACH, 0):ci + REACH + 1, max(cj - REACH, 0):cj + REACH + 1] = False
        return ~bad

    def _field(self, src, ok):
        key = (self.n, src.tobytes(), ok.tobytes())
        if self.last[0] == key:
            return self.last[1]
        d = _settle(np.where(src & ok, 0.0, np.inf), ok, MOVES, COSTS)
        self.last = key, d
        return d

    def _unknown_share(self, unknown):
        s = np.pad(unknown.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        nx, ny = self.n
        i0, i1 = np.clip(np.arange(nx) - WINDOW, 0, nx), np.clip(np.arange(nx) + WINDOW + 1, 0, nx)
        j0, j1 = np.clip(np.arange(ny) - WINDOW, 0, ny), np.clip(np.arange(ny) + WINDOW + 1, 0, ny)
        count = s[i1][:, j1] - s[i0][:, j1] - s[i1][:, j0] + s[i0][:, j0]
        return count / ((2 * WINDOW + 1) ** 2)

    def _beside(self, cells):
        near = np.zeros(self.n, bool)
        for di, dj, _ in STEPS:
            a, b = shift_pairs(self.n, di, dj)
            near[b] |= cells[a]
        return near

    def _clear(self, p, q, ok):
        steps = max(int(np.linalg.norm(q - p) / (CELL / 2)), 1)
        i, j = np.clip(self._index(p + (q - p) * np.linspace(0, 1, steps + 1)[:, None]), 0, np.array(self.n) - 1).T
        return bool(ok[i, j].all())

    def next_stop(self, pos, nest):
        self.age += 1
        if self.age < 5 and self.stop is not None:
            return self.stop
        self.age = 0
        keep = (pos, nest) if nest is not None else (pos,)
        ok = self._ok(*keep)
        if nest is not None:
            src = np.zeros(self.n, bool)
            src[self.cell(nest)] = True
            goal = np.asarray(nest, float)
        else:
            unknown = self.grid == UNKNOWN
            src = (self.grid == OPEN) & self._beside(unknown) & (self._unknown_share(unknown) >= BIG)
            ci, cj = self.cell(pos)
            ii, jj = np.ogrid[:self.n[0], :self.n[1]]
            close = (ii - ci) ** 2 + (jj - cj) ** 2 <= NEAR ** 2
            self.looks += src & close
            src &= ~close & (self.looks < LOOKS)
            big = src & self._beside(_patches(unknown) * CELL ** 2 >= PATCH)
            if np.isfinite(self._field(big, ok)[ci, cj]):
                src = big
            goal = None
        d = self._field(src, ok)
        here = self.cell(pos)
        if len(self.people_now[0]):
            around = self._ok(*keep, people=True)
            far = self._field(src, around)
            if far[here] <= d[here] + DETOUR:
                ok, d = around, far
        if not np.isfinite(d[here]):
            self.looks[:] = 0
            self.stop = goal if goal is not None else np.asarray(pos, float)
            return self.stop
        path = [here]
        while d[path[-1]] > 0 and len(path) < 400:
            ci, cj = path[-1]
            nxt = min(((ci + di, cj + dj) for di, dj, _ in STEPS if 0 <= ci + di < self.n[0] and 0 <= cj + dj < self.n[1]), key=lambda c: d[c])
            if d[nxt] >= d[path[-1]]:
                break
            path.append(nxt)
        points = [self.origin + (np.array(c) + 0.5) * CELL for c in path]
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
