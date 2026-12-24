"""Where one practice round's time goes, for both ways, taking turns. Run make_switch.py first, then: python parts.py TURNS ROUNDS old card_quick [busy]
Each part waits for the card before its clock stops, so the parts add up but the whole is a bit slower than in round.py.
card_play has 2 parts: flying a whole piece from the recording, and learning. With busy it doesn't wait. It counts how long the card really worked and how often it was asked to."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import collections
import ctypes
import pathlib
import statistics
import sys
import time

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / "sim_to_real")]
import flock
import torch

MARKS = [("            seen, told = (torch", "before", "new trips"), ("            with torch.no_grad():\n                memory = [m * (1", "before", "telling"), ("                move = will.sample()\n", "after", "picking moves"),
         ("            got += crew.news\n", "before", "flying"), ("            fresh", "before", "adding up and notes"), ("        seen, told, begun, taught", "before", "new trips"),
         ('        for _ in range(how["passes"]):', "before", "adding up and notes"), ("        passed, spent, decisions = passed", "before", "learning")]
PLAYED = [("        start, seen, told, begun", "before", "adding up and notes"), ("        ended = ended.cpu().numpy()\n", "before", "a whole piece, played back"), ("        passed, spent, decisions = passed", "before", "learning")]
PLACE = flock.town(range(46500, 46530), doors=flock.DOORS)
flock.town = lambda *_, **__: PLACE


def marked(name):
    text = (HERE / f"school_{name}.py").read_text(encoding="utf-8")
    for line, where, part in PLAYED if name == "card_play" else MARKS:
        assert text.count(line) == 1, line
        pad = line[:len(line) - len(line.lstrip())]
        text = text.replace(line, f'{pad}mark("{part}")\n{line}' if where == "before" else f'{line}{pad}mark("{part}")\n')
    space = {"__name__": f"school_{name}", "__file__": str(HERE / f"school_{name}.py")}
    exec(compile(text, f"school_{name}", "exec"), space)
    return space


class Clock:
    def __init__(self, wait):
        self.wait, self.rounds = wait, []
        self.last = time.perf_counter()

    def __call__(self, part):
        if self.wait:
            torch.cuda.synchronize()
        now = time.perf_counter()
        if not self.rounds or "learning" in self.rounds[-1]:
            self.rounds.append(collections.Counter())
        self.rounds[-1][part] += now - self.last
        self.last = now


def main():
    turns, rounds, busy = int(sys.argv[1]), int(sys.argv[2]), "busy" in sys.argv
    got = {name: [] for name in sys.argv[3:] if name != "busy"}
    for turn in range(turns):
        for name in got:
            school, clock = marked(name), Clock(not busy)
            school["mark"] = clock
            how = dict(school["HOW"])
            go = lambda: school["learn"]("nose", turn, 65536 * rounds, range(46500, 46530), flock.DOORS, how, HERE / "out" / f"{name}.json")
            if busy:
                with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CUDA], acc_events=True) as seen:
                    began = time.perf_counter()
                    go()
                    torch.cuda.synchronize()
                    whole = time.perf_counter() - began
                work = collections.Counter()
                count = 0
                for event in seen.events():
                    if event.device_type == torch.autograd.DeviceType.CUDA:
                        work[event.name] += event.device_time_total / 1e6
                        count += 1
                print(name, f"{rounds} rounds {whole:.2f} s, the card worked {sum(work.values()):.2f} s in {count} jobs", {k: round(v, 3) for k, v in work.most_common(8)}, flush=True)
            else:
                go()
            got[name] += clock.rounds[1:]
    for name, all_rounds in got.items():
        print(f"\n{name}, {len(all_rounds)} rounds, seconds a round: middle (least to most)")
        for part in sorted(set().union(*all_rounds)):
            x = [r[part] for r in all_rounds]
            print(f"  {part:27} {statistics.median(x):.3f} ({min(x):.3f} to {max(x):.3f})")
        x = [sum(r.values()) for r in all_rounds]
        print(f"  {'all of it':27} {statistics.median(x):.3f} ({min(x):.3f} to {max(x):.3f})", flush=True)


main()
