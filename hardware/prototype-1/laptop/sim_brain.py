"""Belfy's real-room brain, flying on nothing but the two distance sensors on her Pico.

Every 0.3 s it reads both sensors, picks a move and shows it in a window, next to what her board says it's doing.
The real flaps stay off unless you add --flaps. If either sensor stops answering, she stops until it's back.
With only the front sensor on her, add --one-eye. Her brain then reads nothing there on her left, like her reflex does.
Never add it with two sensors on her: when their SHUT wires are missing she looks one eyed and her front distance is wrong.
Her board stops the flaps after 0.5 s without a move, so a lost request is sent again after 0.15 s, soon enough
to beat that. One missed answer about her sensors is forgiven.
When her board says her 60 seconds are up, she gets 6 s of stop, because it wants 5 s of real rest before she flies again.

Run:  python sim_brain.py            (finds her at belfy.local)
      python sim_brain.py --ip 192.168.1.50 --one-eye
"""

import argparse
import json
import pathlib
import sys
import tempfile
import threading
import time
import urllib.request
from http.client import HTTPException

REPO = pathlib.Path(__file__).resolve().parents[3]
REAL_BODY = REPO / "sim" / "runs" / "real_body"
sys.path[:0] = [str(REPO / "robot"), str(REPO / "sim" / "python"), str(REAL_BODY)]

from brain import MOVES, Brain
from real_body import TICK, check_brain, status_look
from run import run

BRAIN = REAL_BODY / "real_body_brain.json"
LOG = pathlib.Path(tempfile.gettempdir()) / "belfy_sim_brain.log"
NO_ANSWER = (OSError, HTTPException)
WAITS_S = 0.15, 0.35
TIRED, REST_S = "60 seconds are up", 6
NO_LEFT = ("Staying put. No answer from her left sensor.\n"
           "Check both SHUT wires, Pico pins 9 and 10.\n"
           "Only a front sensor on her? Start with --one-eye")
LEFT_DIED = "Her left sensor died, so she stopped.\nCheck its wires, then turn her off and on"


class Grounded(Exception):
    pass


class Closed(Exception):
    pass


class Body:
    def __init__(self, host):
        self.base, self.news, self.missed = f"http://{host}", None, 0

    def _get(self, path, still_wanted=lambda: True):
        first, again = WAITS_S
        try:
            return urllib.request.urlopen(self.base + path, timeout=first).read()
        except NO_ANSWER:
            if not still_wanted():
                raise
            return urllib.request.urlopen(self.base + path, timeout=again).read()

    def poll(self):
        try:
            self.news, self.missed = json.loads(self._get("/status")), 0
        except (*NO_ANSWER, ValueError):
            self.missed += 1
            if self.missed > 1:
                self.news = None

    def tell(self, go, still_wanted=lambda: True):
        try:
            self._get(f"/cmd?go={go}", still_wanted)
        except NO_ANSWER as err:
            print("send failed:", err)


class Pilot:
    def __init__(self, body, flaps, tick=TICK, one_eye=False):
        self.body, self.flaps, self.tick, self.one_eye, self.left_worked = body, flaps, tick, one_eye, False
        self.due, self.rest_until, self.closing = 0.0, 0.0, threading.Event()
        self.move = self.before = None

    def why_grounded(self, status):
        if status is None:
            return "Looking for Belfy's body. Is she on the same Wi-Fi? Try --ip"
        front, left = status["tof_ok"]
        if not front:
            return "Staying put. No answer from her front sensor. Check the wires"
        if left:
            return None
        return LEFT_DIED if self.left_worked else None if self.one_eye else NO_LEFT

    def fresh_status(self):
        while True:
            if self.closing.wait(self.due - time.monotonic()):
                raise Closed
            self.due = time.monotonic() + self.tick
            self.body.poll()
            if self.closing.is_set():
                raise Closed
            status = self.body.news
            if status and status["tof_ok"][1]:
                self.left_worked = True
            if why := self.why_grounded(status):
                raise Grounded(why)
            if not self.body.missed:
                return status

    def sense(self):
        status = self.fresh_status()
        if self.flaps and self.move and status.get("why", "").startswith(TIRED):
            self.move, self.rest_until = 0, time.monotonic() + REST_S
        look = status_look(status, self.move, self.before)
        self.before = status
        return look, None

    def send(self, move):
        self.move = move = 0 if self.closing.is_set() or time.monotonic() < self.rest_until else move
        if self.flaps:
            self.body.tell(MOVES[move] if move else "stop", lambda: not (move and self.closing.is_set()))

    def fly_until_closed(self, brain, log=LOG):
        try:
            while True:
                try:
                    self.move = self.before = None
                    run(brain, self.sense, self.send, log)
                except Grounded:
                    pass
        except Closed:
            pass


def words(pilot):
    status = pilot.body.news
    if why := pilot.why_grounded(status):
        return why
    if pilot.rest_until > time.monotonic():
        return "Resting. She will flap again by herself in a few seconds.\nPress STOP if you want her to stay still"
    left = f"{status['angled_mm']} mm" if status["tof_ok"][1] else "no sensor"
    return (f"brain picks: {MOVES[pilot.move or 0]}   sending it to her: {'yes' if pilot.flaps else 'no'}\n"
            f"her board: {status['mode']}\nfront: {status['forward_mm']} mm   left: {left}")


def main():
    import tkinter as tk
    parser = argparse.ArgumentParser(description="Belfy's real-room brain")
    parser.add_argument("--ip", default="belfy.local", help="Belfy's address, printed at boot")
    parser.add_argument("--flaps", action="store_true", help="also send each move to the real flaps")
    parser.add_argument("--one-eye", action="store_true", help="fly with only the front sensor on her, never with two sensors")
    args = parser.parse_args()
    check_brain(BRAIN)
    pilot, brain = Pilot(Body(args.ip), args.flaps, one_eye=args.one_eye), Brain(BRAIN)

    root = tk.Tk()
    root.title("Belfy: her real-room brain")
    label = tk.Label(root, font=("Arial", 16), justify="left", width=50, height=3)
    label.pack(padx=12, pady=8)

    def refresh():
        label.config(text=words(pilot) if flying.is_alive() else "Her brain stopped. Close this and start it again")
        root.after(50, refresh)

    def close():
        pilot.closing.set()
        root.destroy()

    tk.Button(root, text="STOP", font=("Arial", 24), command=close).pack(fill="x", padx=12, pady=12)
    root.bind("<space>", lambda _: close())
    root.protocol("WM_DELETE_WINDOW", close)
    flying = threading.Thread(target=pilot.fly_until_closed, args=(brain,), daemon=True)
    flying.start()
    refresh()
    root.mainloop()
    flying.join()


if __name__ == "__main__":
    main()
