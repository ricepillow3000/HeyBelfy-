"""One whole real practice run, flown every way with one round each in turns, so they all meet the same PC. Every round of every lesson counts, and so does getting ready. Only building the homes doesn't, because every way needs the same ones.

Run: python whole_run.py 30 0 old quick card_play     (million decisions, seed, then ways from make_switch.py. The last one is compared with the others)"""
import ctypes
import os
import pathlib
import statistics
import sys
import threading
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / "sim_to_real")]
import flock
import make_switch
import torch

HOMES = range(46_500, 47_100)
torch.cuda.set_per_process_memory_fraction(0.4)


class Turns:
    """Only one way works at a time. Each keeps its own dice, because the card has only one set."""

    def __init__(self, names):
        self.names, self.now, self.broke, self.baton = list(names), names[0], None, threading.Condition()

    def pass_on(self, name, done=False):
        with self.baton:
            if self.now == name:
                self.now = self.names[(self.names.index(name) + 1) % len(self.names)]
            if done:
                self.names.remove(name)
            self.baton.notify_all()

    def wait(self, name):
        with self.baton:
            self.baton.wait_for(lambda: self.now == name or self.broke)
        if self.broke:
            raise SystemExit(f"{name} stops, because another way broke: {self.broke}")


class Way:
    def __init__(self, name, turns, tries, seed):
        self.name, self.turns, self.rounds, self.dice, self.began = name, turns, [], None, None
        text = make_switch.school(name)
        for line, before in (("    torch.manual_seed(seed)\n", "    TAKE()\n"), ("        for group in teacher.param_groups:\n", "        TAKE()\n"), ("        passed, spent, decisions = passed", "        GIVE(stage)\n")):
            assert text.count(line) == 1, line
            text = text.replace(line, before + line)
        self.school = {"__name__": f"school_{name}", "__file__": str(HERE.parent / "school.py"), "TAKE": self.take, "GIVE": self.give}
        exec(compile(text, f"school_{name}", "exec"), self.school)
        self.order = "nose", seed, tries, HOMES, flock.DOORS, dict(self.school["HOW"]), HERE / "out" / f"{name}_{seed}.json"

    def take(self):
        if self.began:
            return
        self.turns.wait(self.name)
        if self.dice is not None:
            torch.cuda.set_rng_state(self.dice)
        torch.cuda.synchronize()
        self.began = time.perf_counter(), time.process_time()

    def give(self, stage):
        torch.cuda.synchronize()
        self.rounds.append((stage, time.perf_counter() - self.began[0], time.process_time() - self.began[1]))
        self.dice, self.began = torch.cuda.get_rng_state(), None
        self.turns.pass_on(self.name)

    def go(self):
        try:
            self.school["learn"](*self.order)
        except BaseException as wrong:
            self.turns.broke = self.turns.broke or f"{self.name}: {wrong!r}"
            raise
        finally:
            self.turns.pass_on(self.name, done=True)


def main():
    tries, seed, names = int(float(sys.argv[1]) * 1e6), int(sys.argv[2]), sys.argv[3:]
    place, turns = flock.town(HOMES, doors=flock.DOORS), Turns(names)
    flock.town = lambda *_, **__: place
    ways = [Way(name, turns, tries, seed) for name in names]
    threads = [threading.Thread(target=way.go) for way in ways]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if turns.broke:
        raise SystemExit(f"broke, so there's no number: {turns.broke}")
    for way in ways:
        clock, core = (sum(r[k] for r in way.rounds) for k in (1, 2))
        print(f"{way.name}: {len(way.rounds)} rounds, {clock:.0f} s on the clock, {core:.0f} s with a core, the first round {way.rounds[0][1]:.1f} s")
        for stage in sorted({r[0] for r in way.rounds}):
            spent = [r[1] for r in way.rounds if r[0] == stage]
            print(f"  lesson {stage}: {len(spent)} rounds, {sum(spent):.0f} s, middle {statistics.median(spent):.3f} s, {min(spent):.3f} to {max(spent):.3f}")
    fast, tenth = ways[-1], len(ways[-1].rounds) // 10 or 1
    for way in ways[:-1]:
        clock, core = (sum(r[k] for r in way.rounds) / sum(r[k] for r in fast.rounds) for k in (1, 2))
        parts = [sum(r[1] for r in way.rounds[k:k + tenth]) / sum(r[1] for r in fast.rounds[k:k + tenth]) for k in range(0, len(fast.rounds), tenth)]
        print(f"a whole run of {tries / 1e6:g} million decisions is {clock:.2f} times as fast with {fast.name} as with {way.name}, {core:.2f} times by seconds with a core. Tenth by tenth: {' '.join(f'{x:.2f}' for x in parts)}")


if __name__ == "__main__":
    main()
