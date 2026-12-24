"""How long a whole practice round takes, every way taking turns. Run make_switch.py first, then: python round.py TURNS ROUNDS old quick card card_quick
The first round of every turn doesn't count, because everything is still warming up. The last one doesn't either, because nothing marks its end."""
import ctypes
import importlib
import os
import pathlib
import statistics
import sys
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / "sim_to_real")]
import card_flock
import flock
import torch

torch.cuda.set_per_process_memory_fraction(0.4)
PLACE = flock.town(range(46500, 46530), doors=flock.DOORS)
flock.town = lambda *_, **__: PLACE
marks = []


def timed(cls):
    class Timed(cls):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.count = 0

        def step(self, moves):
            if self.count % 64 == 0:
                torch.cuda.synchronize()
                marks.append(time.perf_counter())
            self.count += 1
            super().step(moves)
    return Timed


for module in (flock, card_flock):
    module.Flock = timed(module.Flock)
turns, rounds, names = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
got = {name: [] for name in names}
for turn in range(turns):
    for name in names[turn % len(names):] + names[:turn % len(names)]:
        school = importlib.import_module(f"school_{name}")
        marks.clear()
        torch.cuda.reset_peak_memory_stats()
        school.learn("nose", turn, 65536 * rounds, range(46500, 46530), flock.DOORS, dict(school.HOW), HERE / "out" / f"{name}.json")
        spent = [b - a for a, b in zip(marks, marks[1:])]
        got[name].append(spent[1:])
        print(name, [round(x, 2) for x in spent], f"card memory {torch.cuda.max_memory_allocated() / 1e6:.0f} MB", flush=True)
for name, turn in got.items():
    x = [s for spent in turn for s in spent]
    each = " ".join(f"{statistics.median(s):.2f}" for s in turn)
    print(f"{name}: middle {statistics.median(x):.3f} s, from {min(x):.3f} to {max(x):.3f}, {65536 / statistics.median(x):.0f} tries a second, {len(x)} rounds in {turns} turns, each turn's middle {each}")
for slow in names:
    for fast in names:
        if names.index(slow) < names.index(fast):
            pairs = [statistics.median(a) / statistics.median(b) for a, b in zip(got[slow], got[fast])]
            whole = [statistics.median([s for spent in got[k] for s in spent]) for k in (slow, fast)]
            print(f"{fast} is {whole[0] / whole[1]:.2f} times as fast as {slow}, turn by turn {min(pairs):.2f} to {max(pairs):.2f}")
