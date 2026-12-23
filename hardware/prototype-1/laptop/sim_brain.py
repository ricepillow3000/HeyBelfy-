"""Belfy's real-room brain, flying on nothing but the two distance sensors on her Pico.

Every 0.3 s it reads both sensors, picks a move and shows it in a window.
The real flaps stay off unless you add --flaps. If her front sensor stops answering, she stops until it's back.
Without her left sensor she flies on the front one alone, and her brain reads nothing there on her left, like her reflex does.

Run:  python sim_brain.py            (finds her at belfy.local)
      python sim_brain.py --ip 192.168.1.50
"""

import argparse
import json
import pathlib
import sys
import tempfile
import threading
import time
import tkinter as tk
import urllib.request
from http.client import HTTPException

REPO = pathlib.Path(__file__).resolve().parents[3]
REAL_BODY = REPO / "sim" / "runs" / "real_body"
sys.path[:0] = [str(REPO / "robot"), str(REPO / "sim" / "python"), str(REAL_BODY)]

from brain import MOVES, Brain
from real_body import TICK, status_look
from run import run

BRAIN = REAL_BODY / "real_body_brain.json"
LOG = pathlib.Path(tempfile.gettempdir()) / "belfy_sim_brain.log"
NO_ANSWER = (OSError, HTTPException)


class Grounded(Exception):
    pass


class Closed(Exception):
    pass


class Body:
    def __init__(self, host):
        self.base, self.news = f"http://{host}", None

    def _get(self, path):
        return urllib.request.urlopen(self.base + path, timeout=1).read()

    def poll(self):
        try:
            self.news = json.loads(self._get("/status"))
        except (*NO_ANSWER, ValueError):
            self.news = None

    def tell(self, go):
        try:
            self._get(f"/cmd?go={go}")
        except NO_ANSWER as err:
            print("send failed:", err)


def why_grounded(status):
    if status is None:
        return "Looking for Belfy's body. Is she on the same Wi-Fi? Try --ip"
    return None if status["tof_ok"][0] else "Staying put. No answer from her front sensor. Check the wires"


class Pilot:
    def __init__(self, body, flaps, tick=TICK):
        self.body, self.flaps, self.tick = body, flaps, tick
        self.due, self.closing = 0.0, threading.Event()
        self.move = self.before = None

    def sense(self):
        if self.closing.wait(self.due - time.monotonic()):
            raise Closed
        self.due = time.monotonic() + self.tick
        self.body.poll()
        if self.closing.is_set():
            raise Closed
        status = self.body.news
        if why := why_grounded(status):
            raise Grounded(why)
        look = status_look(status, self.move, self.before)
        self.before = status
        return look, None

    def send(self, move):
        self.move = move
        if self.flaps:
            self.body.tell(MOVES[move] if move else "stop")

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
    return why_grounded(status) or (
        f"move: {MOVES[pilot.move or 0]}   flaps: {'ON' if pilot.flaps else 'off'}\n"
        f"front: {status['forward_mm']} mm   left: {status['angled_mm']} mm")


def main():
    parser = argparse.ArgumentParser(description="Belfy's real-room brain")
    parser.add_argument("--ip", default="belfy.local", help="Belfy's address, printed at boot")
    parser.add_argument("--flaps", action="store_true", help="also send each move to the real flaps")
    args = parser.parse_args()
    pilot, brain = Pilot(Body(args.ip), args.flaps), Brain(BRAIN)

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
