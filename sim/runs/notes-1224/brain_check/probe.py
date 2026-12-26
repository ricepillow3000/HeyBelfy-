import ctypes, os, sys, hashlib
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
os.environ["OPENBLAS_NUM_THREADS"] = "1"
D = "C:/Users/john4/Claude/Projects/HeyBelfy-door-check/sim/runs/door_school/"
sys.path.insert(0, D)
import numpy as np
import school, flock

def run(place, who, power, change=None, dice=None, middle=True, seed=0):
    n = len(place.size)
    crew = flock.Flock(place, n, seed, "front", power, middle, 0.0)
    crew.begin(range(n), range(n), *school.TRIPS["whole house"])
    met = np.array([hashlib.sha256(b"".join(p[e].tobytes() for p in (crew.now, crew.drawn, crew.knobs, crew.draft))).hexdigest()[:8] for e in range(n)])
    if dice is not None:
        crew.rng = np.random.default_rng(dice)
    who.reset(n)
    rooms, hits, fly = np.zeros(n, int), np.zeros(n, int), np.ones(n, bool)
    log = []
    while fly.any():
        seen = crew.looks.copy().clip(-5, 5)
        front, escape = crew.now[:, 16].copy(), crew.now[:, 8] > 0
        move = np.asarray(who.pick(change(seen) if change else seen))
        log.append((np.where(fly, move.reshape(n, -1)[:, 0], -1), front, escape, seen[:, [0, 10, 20, 30]].min(1) * 4))
        crew.step(move)
        rooms += crew.news * fly
        hits += crew.hits * fly
        fly &= ~crew.over
    m, f, x, low = map(np.array, zip(*log))
    return dict(rooms=rooms, hits=hits, met=met, moves=m, front=f, escape=x, low=low, xy=crew.now[:, :2].copy())

