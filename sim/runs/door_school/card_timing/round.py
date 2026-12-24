import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import ctypes, statistics, sys, time
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, W + "/door_school", W + "/sim_to_real"]
import pathlib, torch, flock, card_flock, school_old, school_card
torch.cuda.set_per_process_memory_fraction(0.4)
place = flock.town(range(46500, 46530), doors=flock.DOORS)
flock.town = lambda *_, **__: place
marks = []
def timed(cls):
    class Timed(cls):
        def __init__(self, *a, **k): super().__init__(*a, **k); self.count = 0
        def step(self, m):
            if self.count % 64 == 0: torch.cuda.synchronize(); marks.append(time.perf_counter())
            self.count += 1; super().step(m)
    return Timed
flock.Flock, card_flock.Flock = timed(flock.Flock), timed(card_flock.Flock)
turns, rounds = int(sys.argv[1]), int(sys.argv[2])
got = {"cores": [], "card": []}
for turn in range(turns):
    for name, school in (("cores", school_old), ("card", school_card)):
        marks.clear(); torch.cuda.reset_peak_memory_stats()
        how = dict(school.HOW)
        school.learn("nose", turn, 65536 * rounds, range(46500, 46530), flock.DOORS, how, pathlib.Path(HERE) / "out" / f"{name}.json")
        spent = [b - a for a, b in zip(marks, marks[1:])]
        got[name] += spent[1:]
        print(name, [round(x, 2) for x in spent], f"card memory {torch.cuda.max_memory_allocated() / 1e6:.0f} MB", flush=True)
for name, x in got.items():
    print(name, "middle", round(statistics.median(x), 3), "s, from", round(min(x), 3), "to", round(max(x), 3), "tries a second", round(65536 / statistics.median(x)), len(x), "rounds")
print("times faster", round(statistics.median(got["cores"]) / statistics.median(got["card"]), 2))
