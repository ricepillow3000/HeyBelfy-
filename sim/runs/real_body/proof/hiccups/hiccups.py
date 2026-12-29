"""How often does her board stop by itself in the air because Wi-Fi lost a request?

sim_brain.py's own Pilot flies pretend_pico.py's Pico with a brain that only picks forward, so every time her board goes
idle by itself in flight is an accident. The clock is pretend, so a busy computer can't change the numbers: a request
takes --delay, a lost one takes the laptop's whole wait plus 10 ms, and the board loops every 10 ms.
"before" is sim_brain.py from commit --was. The others are today's file, as it is and with --waits in place of its own
(seconds for the first try, then for the second).

Run: python hiccups.py --minutes 60 --loss 0.02 --delay 50 --waits 0.2 0.2
"""
import argparse
import importlib.util
import os
import pathlib
import subprocess
import sys
import tempfile
import types
from urllib.parse import parse_qsl, urlsplit

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SIM_BRAIN = "hardware/prototype-1/laptop/sim_brain.py"
sys.path[:0] = [str(HERE.parents[1]), str(ROOT / "sim" / "python"), str(ROOT / "robot")]

from pretend_pico import IDLE, MANUAL, Pico, settings

LATE_S = 0.01


class Board(Pico):
    told, flying, alone, idle_ms = False, False, 0, 0

    def cmd(self, args):
        self.told, self.flying = True, self.flying or args["go"] == "forward"
        answer = super().cmd(args)
        self.told = False
        return answer

    def set_mode(self, mode, fwd=0.0, turn=0.0):
        self.alone += mode == IDLE and self.mode == MANUAL and not self.told
        super().set_mode(mode, fwd, turn)


class Air:
    """The pretend clock, and the Wi-Fi between the laptop and her board."""

    def __init__(self, loss, delay_s, minutes):
        self.now, self.end, self.loss, self.delay, self.rng = 0.0, minutes * 60, loss, delay_s, np.random.default_rng(1)
        self.asked = self.lost = 0
        mess = {**settings(), "front_present": True, "left_present": True, "buzzer_present": False, "battery_v": 0.0}
        self.board = Board(lambda: round(self.now * 1000), None, self.rng, mess)
        self.board.last_print = 10 ** 12

    def wait(self, seconds):
        until = self.now + max(seconds, 0.0)
        while self.board.last + 10 <= until * 1000:
            self.now = (self.board.last + 10) / 1000
            self.board.loop()
            self.board.idle_ms += 10 * (self.board.flying and self.board.mode == IDLE)
        self.now = until
        return self.is_set()

    def is_set(self):
        return self.now >= self.end

    def monotonic(self):
        return self.now

    def urlopen(self, url, timeout):
        self.asked += 1
        lost = self.rng.random() < self.loss
        self.lost += lost
        if lost or self.delay / 2 >= timeout:
            self.wait(timeout + LATE_S)
            raise TimeoutError("timed out")
        self.wait(self.delay / 2)
        url = urlsplit(url)
        answer = self.board.answer(url.path, dict(parse_qsl(url.query)))[2]
        if self.delay >= timeout:
            self.wait(timeout + LATE_S - self.delay / 2)
            raise TimeoutError("timed out")
        self.wait(self.delay / 2)
        return types.SimpleNamespace(read=answer.encode)


def fly(name, tree, waits, args):
    air = Air(args.loss, args.delay / 1000, args.minutes)
    spec = importlib.util.spec_from_file_location("this_sim_brain", tree / SIM_BRAIN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time, module.print = air, lambda *words: None
    module.urllib = types.SimpleNamespace(request=air)
    if waits:
        module.WAITS_S = waits
    pilot, starts = module.Pilot(module.Body("belfy"), flaps=True), []
    pilot.closing = air
    pilot.fly_until_closed(types.SimpleNamespace(reset=lambda: starts.append(1), observe=lambda look: look, pick=lambda look: 1), os.devnull)
    print(f"{name:<17} {air.lost:>4} of {air.asked:<5} requests lost | her board stopped by itself {air.board.alone / args.minutes:5.2f} times a minute, "
          f"{air.board.idle_ms / args.minutes / 600:5.2f}% of the time | memory wiped {(len(starts) - 1) / args.minutes:6.2f} times a minute", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minutes", type=float, default=60)
    parser.add_argument("--loss", type=float, default=settings()["wifi_loss_rate"])
    parser.add_argument("--delay", type=float, default=settings()["wifi_delay_ms"], help="ms from asking to the answer")
    parser.add_argument("--waits", type=float, nargs=2, default=[0.2, 0.2])
    parser.add_argument("--was", default="8081522")
    args = parser.parse_args()
    was = subprocess.run(["git", "show", f"{args.was}:{SIM_BRAIN}"], cwd=ROOT, capture_output=True, check=True).stdout
    print(f"{args.loss:.0%} of requests lost, answers take {args.delay:g} ms, {args.minutes:g} minutes each")
    with tempfile.TemporaryDirectory() as old_tree:
        old = pathlib.Path(old_tree) / SIM_BRAIN
        old.parent.mkdir(parents=True)
        old.write_bytes(was)
        fly("before", pathlib.Path(old_tree), None, args)
    fly("waits {:g} + {:g} s".format(*args.waits), ROOT, args.waits, args)
    fly("now", ROOT, None, args)


if __name__ == "__main__":
    main()
