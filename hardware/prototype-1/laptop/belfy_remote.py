"""Belfy's brain on the laptop (Prototype 1, Pico 2 W body).

It listens with the laptop's mic. When you call "Hey Belfy" (or clap), it tells Belfy
to chirp and wiggle. A small window gives you buttons and keys to drive her.

Run:   python belfy_remote.py            (finds her at belfy.local)
       python belfy_remote.py --ip 192.168.1.50
Keys:  w forward, a left, d right, s back (hold them), r wander, h hello, space STOP
"""

import argparse
import json
import threading
import time
import tkinter as tk
import urllib.parse
import urllib.request

from hear import Ears

MOVES = {"w": "forward", "s": "back", "a": "left", "d": "right"}


class Belfy:
    def __init__(self, host):
        self.base, self.last = f"http://{host}", None

    def send(self, **cmd):
        self.last = cmd.get("go")

        def go():
            try:
                urllib.request.urlopen(f"{self.base}/cmd?{urllib.parse.urlencode(cmd)}", timeout=1).read()
            except OSError as err:
                print("send failed:", err)
        threading.Thread(target=go, daemon=True).start()

    def status(self):
        try:
            return json.loads(urllib.request.urlopen(f"{self.base}/status", timeout=1).read())
        except (OSError, ValueError):
            return None


def tick_gos(held, last):
    """What one 0.15 s tick sends: every held move, or stop again while STOP was the last thing sent, so a STOP lost on bad wifi still lands."""
    return [MOVES[k] for k in sorted(held)] or (["stop"] if last == "stop" else [])


def listen(belfy, label):
    """Runs in the background: the laptop mic, about 20 readings a second."""
    try:
        import numpy as np
        import sounddevice as sd
    except ImportError:
        label.config(text="Mic off: run  pip install -r requirements.txt")
        return
    ears = Ears()
    with sd.InputStream(channels=1, samplerate=16000, blocksize=800) as mic:
        while True:
            block, _ = mic.read(800)
            level = float(np.sqrt(np.mean(block ** 2)))
            if ears.hear(level, time.monotonic()):
                print("Heard you!")
                belfy.send(go="hello")


def main():
    parser = argparse.ArgumentParser(description="Belfy remote")
    parser.add_argument("--ip", default="belfy.local", help="Belfy's address, printed at boot")
    args = parser.parse_args()
    belfy = Belfy(args.ip)

    root = tk.Tk()
    root.title("Belfy")
    status = tk.Label(root, text="looking for Belfy...", font=("Arial", 12), justify="left")
    status.pack(padx=12, pady=8)
    mic_label = tk.Label(root, text="Mic on: say Hey Belfy or clap", fg="gray")
    mic_label.pack()
    row = tk.Frame(root)
    row.pack(pady=8)
    for text, go in [("hello", "hello"), ("wander", "wander"), ("STOP", "stop")]:
        tk.Button(row, text=text, width=8, command=lambda g=go: belfy.send(go=g)).pack(side="left", padx=4)

    held = set()

    def key_down(e):
        k = e.keysym.lower()
        if k in MOVES:
            held.add(k)
        elif k == "r":
            belfy.send(go="wander")
        elif k == "h":
            belfy.send(go="hello")
        elif k == "space":
            held.clear()
            belfy.send(go="stop")

    def key_up(e):
        held.discard(e.keysym.lower())

    def tick():
        for go in tick_gos(held, belfy.last):
            belfy.send(go=go)
        root.after(150, tick)

    def refresh():
        def get():
            st = belfy.status()
            text = "Belfy not found. Same Wi-Fi? Try --ip" if st is None else (
                f"mode: {st['mode']}\nfront: {st['forward_mm']} mm   angled: {st['angled_mm']} mm\n"
                f"battery: {st['battery_v']} V   Wi-Fi: {st['rssi']} dBm")
            root.after(0, lambda: status.config(text=text))
        threading.Thread(target=get, daemon=True).start()
        root.after(700, refresh)

    root.bind("<KeyPress>", key_down)
    root.bind("<KeyRelease>", key_up)
    threading.Thread(target=listen, args=(belfy, mic_label), daemon=True).start()
    tick()
    refresh()
    root.protocol("WM_DELETE_WINDOW", lambda: (belfy.send(go="stop"), time.sleep(0.3), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
