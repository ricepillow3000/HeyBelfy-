"""The big check from CARD_RULE.md: does the card fly her like flock.py, in 201 homes for whole trips, and on average over 1,200 trips?

Run: python card_check.py            (add a planted mistake's name from test_card_flock.py, in quotes, to see if this check notices it)
It flies the same dice, homes, moves and bodies both ways, one trip each. A trip that ended doesn't count any more."""
import ctypes
import os
import sys
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import test_card_flock as T

C, F = T.C, T.F
CLOSE, WHOLE, CHUNK = 200, 500, 100
ROOMS_AND_HITS_MAY_DIFFER = 0.02


def flights(town, n, seed, moves, middle, source, eyes="front"):
    """Both ways, move by move: how far apart, what happened, and who was still on her trip before the move."""
    homes, lesson, body = np.arange(n) % len(town.size), (np.inf, np.pi, 600), {"middle": middle, "eyes": eyes}
    pair = T.Cores(town, n, seed, **body), C.Flock(town, n, seed, source=source, **body)
    for crew in pair:
        crew.begin(np.ones(n, bool), homes, *lesson)
    flying = np.ones(n, bool)
    for move in [None, *moves]:
        if move is not None:
            for crew in pair:
                crew.step(move)
        core, card = pair[0].seen(), T.card_seen(pair[1])
        yield T.off(core, card), core, card, flying
        flying = flying & (core.counts[:, 2] == 0) & (card.counts[:, 2] == 0)


def side_by_side(source, eyes, seed):
    """201 homes, three trips in each: one middle body and two drawn ones."""
    town, far, first, trips = T.place(range(10_000, 10_067)), {}, [], 0
    for middle, n in ((True, len(town.size)), (False, 2 * len(town.size))):
        apart, last, length = np.full(n, -1), np.zeros(n), np.zeros(n, int)
        for k, (off, core, _, flying) in enumerate(flights(town, n, seed + middle, T.moves_for(n, WHOLE, seed), middle, source, eyes)):
            length += flying
            bad = np.zeros(n, bool)
            for name, x in off.items():
                x = np.nan_to_num(x, nan=np.inf)
                bad |= flying & (x > T.MOST[name])
                if k <= CLOSE:
                    far[name] = max(far.get(name, 0), float(x[flying].max(initial=0)))
            new = bad & (apart < 0)
            for e in np.flatnonzero(new):
                first.append(f"{'middle' if middle else 'drawn'} trip {e}, move {k}: she was {last[e]:.1e} off a move before, now {off['where she is'][e]:.1e} m, hits so far {core.counts[e, 0]:.0f}, over the limit: {', '.join(name for name in off if off[name][e] > T.MOST[name])}")
            apart[new], last = k, np.maximum.reduce([off["where she is"], off["which way she points"], off["how fast she flies and turns"]])
        trips += n
        print(f"  {n} {'middle' if middle else 'drawn'} bodies: {int((apart >= 0).sum())} trips drifted apart, {int(((apart >= 0) & (apart <= CLOSE)).sum())} of them in the first {CLOSE} moves. The trips lasted {length.min() - 1} to {length.max() - 1} moves", flush=True)
    print(f"  the farthest apart in the first {CLOSE} moves, over {trips} trips in {len(town.size)} homes:")
    for name, x in far.items():
        print(f"    {name:32} {x:.1e}  may be {T.MOST[name]:g}  {'ok' if x <= T.MOST[name] else 'TOO FAR'}")
    print("\n".join(f"  apart: {line}" for line in first[:20]), flush=True)
    return all(x <= T.MOST[name] for name, x in far.items())


def averages(source):
    """1,200 whole trips in 1,200 other homes, the middle body on half of them."""
    rows = []
    for start in range(10_100, 10_500, CHUNK):
        town = T.place(range(start, start + CHUNK))
        n = len(town.size)
        got = np.zeros((2, 2, n))
        for off, core, card, flying in flights(town, n, start, T.moves_for(n, WHOLE, start), None, source):
            for way, seen in enumerate((core, card)):
                got[way] += seen.counts[:, :2].T * flying
        rows.append(got)
        print(f"  homes {start} to {start + CHUNK - 1}: hits and new rooms a trip {got[0].mean(1).round(4)} on the core, {got[1].mean(1).round(4)} on the card", flush=True)
    rows = np.concatenate(rows, 2)
    sums, ends = rows.mean(2), rows.shape[2]
    good = True
    for k, name in enumerate(("hard hits", "new rooms")):
        gap = abs(sums[0, k] - sums[1, k])
        good &= bool(gap <= ROOMS_AND_HITS_MAY_DIFFER)
        print(f"  {name} a trip over {ends} trips: {sums[0, k]:.4f} on the core, {sums[1, k]:.4f} on the card, {gap:.4f} apart, may be {ROOMS_AND_HITS_MAY_DIFFER}. {int((rows[0, k] != rows[1, k]).sum())} trips ended with a different count")
    return good


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
    began, source = time.time(), C.SOURCE
    if len(sys.argv) > 1:
        right, wrong = T.MISTAKES[sys.argv[1]]
        assert source.count(right) == 1
        source = source.replace(right, wrong)
        print(f"planted: {sys.argv[1]}")
    good = []
    for name, check in {"one nose sensor": lambda: side_by_side(source, "front", 11), "both sensors": lambda: side_by_side(source, "28", 12), "averages": lambda: averages(source)}.items():
        print(name, flush=True)
        good.append(check())
        print(f"  {'PASSED' if good[-1] else 'FAILED'} after {time.time() - began:.0f} s", flush=True)
    print("the big check", "PASSED" if all(good) else "FAILED")
    sys.exit(not all(good))


if __name__ == "__main__":
    main()
