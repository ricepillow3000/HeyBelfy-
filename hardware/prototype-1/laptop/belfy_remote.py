"""Belfy's brain on the laptop (Prototype 1, Pico 2 W body).

It listens with the laptop's mic. When you call "Hey Belfy" (or clap), it tells Belfy
to chirp and wiggle. A small window gives you buttons and keys to drive her.
Every run saves her numbers and your presses in a new file in the flights folder next to this one. It never saves sound.

Run:   python belfy_remote.py            (finds her at belfy.local)
       python belfy_remote.py --ip 192.168.1.50
Keys:  w forward, a left, d right, s back (hold them), r wander, h hello, space STOP
"""

import argparse
import csv
import json
import pathlib
import queue
import threading
import time
import urllib.parse
import urllib.request
from http.client import HTTPException

from hear import Ears

MOVES = {"w": "forward", "s": "back", "a": "left", "d": "right"}
FLIGHTS = pathlib.Path(__file__).resolve().parent / "flights"
TRY_AGAIN_S = 1.0
NUMBERS = ["mode", "forward_mm", "angled_mm", "battery_v", "power_left", "power_right", "escaping", "rssi", "uptime_s", "why", "version"]


class Diary:
    """Saves one line each time she answers or you press something. Its own thread does the saving, so a slow disk can't hold up STOP.
    If it can't save, it says so once and keeps trying."""

    def __init__(self):
        self.rows, self.path = queue.Queue(), None
        self.writer = threading.Thread(target=self.write, daemon=True)
        self.writer.start()

    def add(self, event, status=None):
        self.rows.put([time.strftime("%Y-%m-%d %H:%M:%S"), f"{time.monotonic():.2f}", event, *((status or {}).get(k, "") for k in NUMBERS)])

    def close(self, wait_s):
        self.rows.put(None)
        self.writer.join(wait_s)

    def write(self):
        told = False
        while (row := self.rows.get()) is not None:
            while True:
                try:
                    self.save(row)
                    break
                except OSError as err:
                    if not told:
                        print("Can't save this flight yet, still trying:", err)
                    told = True
                    time.sleep(TRY_AGAIN_S)

    def save(self, row):
        if self.path is None:
            self.path = self.new_file()
            print("Saving this flight in", self.path)
        with self.path.open("a", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(row)

    def new_file(self):
        FLIGHTS.mkdir(exist_ok=True)
        name, copy = time.strftime("%Y-%m-%d_%H-%M-%S"), 1
        while True:
            path = FLIGHTS / (f"{name}.csv" if copy == 1 else f"{name}_{copy}.csv")
            try:
                with path.open("x", encoding="utf-8", newline="") as f:
                    csv.writer(f).writerow(["time", "seconds", "event", *NUMBERS])
                return path
            except FileExistsError:
                copy += 1


class Belfy:
    """Sends her commands. A pressed STOP goes out every tick until she answers one that nothing older can land after,
    and held keys wait for that. Any other press waits for older messages still on their way, and only the newest press waits."""

    def __init__(self, host):
        self.base, self.lock = f"http://{host}", threading.Lock()
        self.stopping, self.waiting = False, None
        self.sent, self.flying, self.unsure = 0, {}, 0

    def press(self, go):
        if go == "stop":
            self.stopping, self.waiting = True, None
        else:
            self.waiting = go
        self.tick()

    def tick(self, held=()):
        if self.stopping:
            self.send(go="stop")
        elif held:
            for k in sorted(held):
                self.send(go=MOVES[k])
        elif self.waiting and set(self.flying.values()) <= {self.waiting}:
            go, self.waiting = self.waiting, None
            self.send(go=go)

    def send(self, **cmd):
        with self.lock:
            self.sent += 1
            number = self.sent
            self.flying[number] = cmd.get("go")
        self.deliver(number, cmd)

    def deliver(self, number, cmd):
        def go():
            answered = False
            try:
                urllib.request.urlopen(f"{self.base}/cmd?{urllib.parse.urlencode(cmd)}", timeout=1).read()
                answered = True
            except (OSError, HTTPException) as err:
                print("send failed:", err)
            self.landed(number, answered)
        threading.Thread(target=go, daemon=True).start()

    def landed(self, number, answered):
        with self.lock:
            if self.flying.pop(number) != "stop":
                self.unsure = self.sent
            elif answered and number > self.unsure and set(self.flying.values()) <= {"stop"}:
                self.stopping = False

    def status(self):
        try:
            return json.loads(urllib.request.urlopen(f"{self.base}/status", timeout=1).read())
        except (OSError, ValueError):
            return None


def listen(belfy, label, diary):
    """Runs in the background: the laptop mic, about 20 readings a second."""
    try:
        import numpy as np
        import sounddevice as sd
    except ImportError:
        label.config(text="Mic off: run  pip install -r requirements.txt")
        return
    ears = Ears()
    try:
        with sd.InputStream(channels=1, samplerate=16000, blocksize=800) as mic:
            label.config(text="Mic on: say Hey Belfy or clap")
            while True:
                block, _ = mic.read(800)
                level = float(np.sqrt(np.mean(block ** 2)))
                if ears.hear(level, time.monotonic()):
                    print("Heard you!")
                    diary.add("heard you")
                    if not belfy.stopping:
                        belfy.send(go="hello")
    except sd.PortAudioError as err:
        print("mic failed:", err)
        label.config(text="Mic off: she can't hear you. Plug in a mic and start this again")


def main():
    import tkinter as tk
    parser = argparse.ArgumentParser(description="Belfy remote")
    parser.add_argument("--ip", default="belfy.local", help="Belfy's address, printed at boot")
    args = parser.parse_args()
    belfy, diary = Belfy(args.ip), Diary()

    root = tk.Tk()
    root.title("Belfy")
    status = tk.Label(root, text="looking for Belfy...", font=("Arial", 12), justify="left")
    status.pack(padx=12, pady=8)
    mic_label = tk.Label(root, text="Mic off: she can't hear you yet", fg="gray")
    mic_label.pack()
    row = tk.Frame(root)
    row.pack(pady=8)
    down, held = set(), set()

    def press(go):
        if go == "stop":
            held.clear()
        belfy.press(go)
        diary.add(go)

    for text, go in [("hello", "hello"), ("wander", "wander"), ("STOP", "stop")]:
        tk.Button(row, text=text, width=8, takefocus=0, command=lambda g=go: press(g)).pack(side="left", padx=4)

    def key_down(e):
        k = e.keysym.lower()
        if k == "space":
            press("stop")
        elif k not in down:
            down.add(k)
            if k in MOVES:
                held.add(k)
                diary.add(MOVES[k])
            elif k == "r":
                press("wander")
            elif k == "h":
                press("hello")

    def key_up(e):
        down.discard(e.keysym.lower())
        held.discard(e.keysym.lower())

    def tick():
        belfy.tick(held)
        root.after(150, tick)

    def refresh():
        def get():
            st = belfy.status()
            diary.add("no answer" if st is None else "numbers", st)
            text = "Belfy not found. Same Wi-Fi? Try --ip" if st is None else (
                f"mode: {st['mode']}\nfront: {st['forward_mm']} mm   angled: {st['angled_mm']} mm\n"
                f"battery: {st['battery_v']} V   Wi-Fi: {st['rssi']} dBm"
                + (f"\nshe stopped: {st['why']}" if st.get("why") else ""))
            root.after(0, lambda: status.config(text=text))
        threading.Thread(target=get, daemon=True).start()
        root.after(700, refresh)

    root.bind("<KeyPress>", key_down)
    root.bind("<KeyRelease>", key_up)
    root.bind("<FocusOut>", lambda _: held.clear())
    threading.Thread(target=listen, args=(belfy, mic_label, diary), daemon=True).start()
    tick()
    refresh()
    root.protocol("WM_DELETE_WINDOW", lambda: (belfy.send(go="stop"), time.sleep(0.3), diary.close(1), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
