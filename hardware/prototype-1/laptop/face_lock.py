"""Laptop "smart dock" for Belfy Prototype 1.

Watches Belfy's camera over Wi-Fi, finds the nearest face with the same face finder
as sim/eyes (YuNet, runs on this computer, nothing goes online), and steers her to it.

Run:  python face_lock.py --ip 192.168.1.50
Keys in the video window:
  space  search (same as a clap)     w/a/s/d  drive by hand
  x      STOP                        q        quit (also stops Belfy)
"""

import argparse
import json
import math
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import cv2

from decide import FaceLock

EYES_DIR = Path(__file__).resolve().parents[3] / "sim" / "eyes"
sys.path.insert(0, str(EYES_DIR))
from eyes import Eyes


class Belfy:
    def __init__(self, ip):
        self.base = f"http://{ip}"
        self.stream_url = f"http://{ip}:81/stream"

    def send(self, cmd):
        query = urllib.parse.urlencode(cmd)
        try:
            urllib.request.urlopen(f"{self.base}/cmd?{query}", timeout=0.5).read()
        except OSError as err:
            print("send failed:", err)

    def status(self):
        try:
            return json.loads(urllib.request.urlopen(f"{self.base}/status", timeout=0.5).read())
        except (OSError, ValueError):
            return None


class LatestFrame:
    """Reads the video in the background and keeps only the newest picture, so there is no lag."""

    def __init__(self, url):
        self.cap = cv2.VideoCapture(url)
        self.frame = None
        self.lock = threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            ok, frame = self.cap.read()
            if not ok:
                time.sleep(0.2)
                continue
            with self.lock:
                self.frame = frame

    def get(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()


def where(face, width, fov_deg):
    """(bearing_sin, meters) of a YuNet face row. Same math as sim/eyes where_of, with this camera's view angle."""
    focal = (width / 2) / math.tan(math.radians(fov_deg / 2))
    angle = math.atan((width / 2 - face[0] - face[2] / 2) / focal)
    eye_gap_px = max(abs(face[6] - face[4]), 1e-6)
    meters = focal * 0.063 / eye_gap_px  # an adult's eyes are about 63 mm apart
    return math.sin(angle), meters


KEYS = {
    ord("w"): {"go": "forward"}, ord("s"): {"go": "back"},
    ord("a"): {"go": "left"}, ord("d"): {"go": "right"},
    ord(" "): {"go": "search"}, ord("x"): {"go": "stop"},
}


def main():
    parser = argparse.ArgumentParser(description="Belfy face lock")
    parser.add_argument("--ip", required=True, help="Belfy's address, printed on the Serial Monitor at boot")
    parser.add_argument("--fov", type=float, default=66.0, help="camera view angle in degrees (measure yours)")
    parser.add_argument("--hz", type=float, default=8.0, help="how often to steer")
    args = parser.parse_args()

    belfy = Belfy(args.ip)
    video = LatestFrame(belfy.stream_url)
    eyes = Eyes()  # needs sim/eyes/models: run python sim/eyes/fetch.py once
    lock = FaceLock()
    mode, last_status, last_step = "idle", 0.0, 0.0

    while True:
        now = time.monotonic()
        if now - last_status > 0.3:
            st = belfy.status()
            mode = st["mode"] if st else "offline"
            last_status = now

        frame = video.get()
        face = None
        if frame is not None:
            small, row = eyes.find(frame)
            if row is not None:
                face = where(row, small.shape[1], args.fov)
                s = frame.shape[1] / small.shape[1]
                x, y, w, h = (int(v * s) for v in row[:4])
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, f"{face[1]:.1f} m", (x, y - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            cv2.putText(frame, mode, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow("Belfy", frame)

        if now - last_step > 1 / args.hz:
            last_step = now
            cmd = lock.step(mode, face, now)
            if cmd:
                belfy.send(cmd)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            belfy.send({"go": "stop"})
            break
        if key in KEYS:
            belfy.send(KEYS[key])


if __name__ == "__main__":
    main()
