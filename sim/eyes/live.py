import argparse
import math
import statistics
import sys
import time
from collections import Counter, deque
from pathlib import Path

import cv2

from eyes import Eyes


class Steady:
    """Keeps about a second of answers and gives the one that holds."""

    def __init__(self, seconds=1.0):
        self.seconds = seconds
        self.window = deque()
        self.last = None

    def add(self, label, now):
        """Takes the newest answer and returns the steady one."""
        self.window.append((now, label))
        while self.window[0][0] < now - self.seconds:
            self.window.popleft()
        counts = Counter(seen for _, seen in self.window)
        top = max(counts.values())
        tied = {seen for seen, count in counts.items() if count == top}
        if self.last not in tied:
            self.last = next(seen for _, seen in reversed(self.window) if seen in tied)
        return self.last


class Where:
    """Keeps about a second of faces and gives the middle bearing and distance."""

    def __init__(self, seconds=1.0):
        self.seconds = seconds
        self.window = deque()

    def add(self, now, sin, cos, meters):
        """Remembers one face, a zero distance means no face."""
        if meters:
            self.window.append((now, math.degrees(math.atan2(sin, cos)), meters))

    def middle(self, now):
        """The (degrees, meters) medians, or zeros when no face was seen lately."""
        while self.window and self.window[0][0] < now - self.seconds:
            self.window.popleft()
        if not self.window:
            return 0.0, 0.0
        return statistics.median(d for _, d, _ in self.window), statistics.median(m for _, _, m in self.window)


def camera_frames(index):
    """Yields (time, frame) from the camera until it stops."""
    camera = cv2.VideoCapture(index)
    try:
        if not camera.isOpened():
            sys.exit("no camera found")
        print("camera on, press Ctrl+C to stop", file=sys.stderr)
        while True:
            ok, frame = camera.read()
            if not ok:
                return
            yield time.monotonic(), frame
    finally:
        camera.release()


def folder_frames(folder, fps):
    """Yields (fake time, image) for each .jpg or .png in the folder, by name."""
    names = sorted(path for path in Path(folder).iterdir() if path.suffix.lower() in (".jpg", ".png"))
    for number, path in enumerate(names):
        image = cv2.imread(str(path))
        if image is not None:
            yield number / fps, image


def run(frames, eyes, say):
    """Says "<feeling> <doing> <bearing> <meters>" each time the line changes."""
    feelings, doings, where = Steady(), Steady(), Where()
    spoken = None
    for now, frame in frames:
        label, doing, sin, cos, meters = eyes.sense(frame)
        where.add(now, sin, cos, meters)
        steady = doings.add(doing, now)
        degrees, far = where.middle(now) if steady != "gone" else (0.0, 0.0)
        line = f"{feelings.add(label, now)} {steady} {round(degrees / 10) * 10} {round(far * 4) / 4:.2f}"
        if line != spoken:
            say(line)
            spoken = line


def main(argv=None):
    parser = argparse.ArgumentParser(description="Belfy's eyes, live.")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--folder")
    parser.add_argument("--fps", type=float, default=10)
    args = parser.parse_args(argv)
    frames = folder_frames(args.folder, args.fps) if args.folder else camera_frames(args.camera)
    try:
        run(frames, Eyes(), lambda word: print(word, flush=True))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
