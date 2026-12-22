"""Belfy's trained sim brain flies a pretend room while two of her feelers are the real sensors on the Pico.

Hold a hand in front of a real sensor and the pretend Belfy feels it. She chirps for real when she lands on her nest.
The real flaps stay off unless you add --flaps, because the real Belfy can't tell where she is in a room yet.

Run:  python sim_brain.py            (finds her at belfy.local)
      python sim_brain.py --ip 192.168.1.50
"""

import argparse
import json
import math
import pathlib
import sys
import tempfile
import threading
import time
import tkinter as tk
import urllib.request
from http.client import HTTPException

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / "robot"), str(REPO / "sim" / "python")]

from belfy_env import DT, FEELER_RANGE, GOAL_RADIUS, RADIUS, BlankRoomEnv
from brain import MOVES, Brain
from run import run

BRAIN = REPO / "sim" / "godot" / "brain" / "belfy_brain.json"
LOG = pathlib.Path(tempfile.gettempdir()) / "belfy_sim_brain.log"
FRONT, LEFT_FRONT = 13, 14
STALE_S = 1.0
BOXES = 3
NO_ANSWER = (OSError, HTTPException)
PIXELS = 120


class TripOver(Exception):
    pass


def mix(look, status):
    mixed = np.array(look, dtype=np.float32)
    for slot, name, ok in zip((FRONT, LEFT_FRONT), ("forward_mm", "angled_mm"), status["tof_ok"]):
        if ok:
            mixed[slot] = min(mixed[slot], (status[name] / 1000 + RADIUS) / FEELER_RANGE)
    return mixed


class Body:
    def __init__(self, host, clock=time.monotonic):
        self.base, self.clock = f"http://{host}", clock
        self.news = None

    def _get(self, path):
        return urllib.request.urlopen(self.base + path, timeout=1).read()

    def poll(self):
        try:
            self.news = self.clock(), json.loads(self._get("/status"))
        except (*NO_ANSWER, ValueError):
            pass

    def latest(self):
        if self.news is None or self.clock() - self.news[0] > STALE_S:
            return None
        return self.news[1]

    def tell(self, go):
        try:
            self._get(f"/cmd?go={go}")
        except NO_ANSWER as err:
            print("send failed:", err)


class Half:
    def __init__(self, body, flaps, seed=None, tick=DT):
        self.body, self.flaps, self.tick = body, flaps, tick
        self.due, self.closing = 0.0, threading.Event()
        self.env = BlankRoomEnv(n_boxes=BOXES)
        self.look, _ = self.env.reset(seed=seed)
        self.move, self.over, self.landings = None, False, 0

    def next_tick(self):
        if self.closing.wait(self.due - self.body.clock()):
            raise TripOver
        self.due = self.body.clock() + self.tick
        self.body.poll()

    def sense(self):
        self.next_tick()
        status = self.body.latest()
        if status is None:
            raise ConnectionError("Belfy's body went quiet")
        if self.over:
            raise TripOver
        if self.move is not None:
            self.look, _, landed, late, _ = self.env.step(self.move)
            self.over = landed or late
            if landed:
                self.landings += 1
                self.body.tell("chirp")
        return mix(self.look, status), None

    def send(self, move):
        self.move = move
        if self.flaps:
            status = self.body.latest()
            safe = status is not None and all(status["tof_ok"])
            self.body.tell(MOVES[move] if move and safe else "stop")

    def fly(self, brain, log=LOG):
        try:
            while self.body.latest() is None:
                self.next_tick()
            self.look, _ = self.env.reset()
            self.move, self.over = None, False
            run(brain, self.sense, self.send, log)
        except TripOver:
            pass

    def fly_until_closed(self, brain, log=LOG):
        while not self.closing.is_set():
            try:
                self.fly(brain, log)
            except ConnectionError as err:
                print(err)


def draw(canvas, label, half, body):
    env, status = half.env, body.latest()
    canvas.delete("all")

    def at(x, y):
        return x * PIXELS, (env.room[1] - y) * PIXELS

    def circle(p, r, **style):
        canvas.create_oval(*at(p[0] - r, p[1] + r), *at(p[0] + r, p[1] - r), **style)
    for x0, y0, x1, y1 in env.boxes:
        canvas.create_rectangle(*at(x0, y1), *at(x1, y0), fill="#b08968", outline="")
    circle(env.goal, GOAL_RADIUS, fill="#ffd166", outline="")
    circle(env.pos, RADIUS, fill="#8ecae6", outline="#219ebc", width=2)
    if status is None:
        label.config(text="Looking for Belfy's body. Is she on the same Wi-Fi? Try --ip")
        return
    for slot, name, ok in zip((0, 1), ("forward_mm", "angled_mm"), status["tof_ok"]):
        reach = status[name] / 1000 + RADIUS
        if ok and reach < FEELER_RANGE:
            a = env.heading + slot * math.pi / 4
            tip = env.pos + reach * np.array([math.cos(a), math.sin(a)])
            canvas.create_line(*at(*env.pos), *at(*tip), fill="#e63946", width=4)
            circle(tip, 0.06, fill="#e63946", outline="")
    flaps = "off" if not half.flaps else "ON" if all(status["tof_ok"]) else "stopped, a sensor isn't answering"
    label.config(text=f"move: {MOVES[half.move or 0]}   landings: {half.landings}   flaps: {flaps}\n"
                      f"real front: {status['forward_mm']} mm   real left: {status['angled_mm']} mm")


def main():
    parser = argparse.ArgumentParser(description="Belfy's sim brain with her real sensors")
    parser.add_argument("--ip", default="belfy.local", help="Belfy's address, printed at boot")
    parser.add_argument("--flaps", action="store_true", help="also send each move to the real flaps, bench only")
    args = parser.parse_args()
    body, brain = Body(args.ip), Brain(BRAIN)
    half = Half(body, args.flaps)

    root = tk.Tk()
    root.title("Belfy: sim brain, real sensors")
    label = tk.Label(root, font=("Arial", 13), justify="left")
    label.pack(padx=12, pady=8)
    canvas = tk.Canvas(root, width=half.env.room[0] * PIXELS, height=half.env.room[1] * PIXELS, bg="#f8f5f0")
    canvas.pack(padx=12, pady=12)

    def refresh():
        draw(canvas, label, half, body)
        root.after(50, refresh)

    def close():
        half.closing.set()
        root.destroy()

    flying = threading.Thread(target=half.fly_until_closed, args=(brain,), daemon=True)
    flying.start()
    refresh()
    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()
    flying.join()


if __name__ == "__main__":
    main()
