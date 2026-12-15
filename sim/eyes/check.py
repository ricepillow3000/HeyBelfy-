import argparse
import math
import statistics
import sys
from collections import Counter
from contextlib import closing
from itertools import islice
from time import sleep

import cv2

import live
from eyes import FOV_DEG, Eyes

SIDE = math.degrees(math.atan(0.5 / 2))
SPOTS = (
    ("stand 1 m straight ahead of the camera", 1.0, 0.0),
    ("stand 2 m straight ahead of the camera", 2.0, 0.0),
    ("stand 3 m straight ahead of the camera", 3.0, 0.0),
    ("stand 2 m ahead and 0.5 m to your right (as you face the camera)", 2.0, SIDE),
    ("stand 2 m ahead and 0.5 m to your left (as you face the camera)", 2.0, -SIDE),
    ("step out of the room so nobody is in view", None, None),
)
FEELING_WORDS = ("happy", "sad", "neutral", "no_face")
FEELING_STEPS = tuple((f"{meters} m {word}", meters, word) for meters in (1, 2) for word in FEELING_WORDS[:3])


def score(spot, readings):
    """Scores one spot from sense() tuples: median misses for a person, false faces for the empty room."""
    _, meters, bearing = spot
    seen = [reading for reading in readings if reading[1] != "gone"]
    result = {"frames": len(readings), "gone": len(readings) - len(seen), "distance_error": None, "bearing_error": None, "false_faces": None}
    if bearing is None:
        result["false_faces"] = len(seen)
    elif seen:
        result["distance_error"] = statistics.median(reading[4] - meters for reading in seen)
        result["bearing_error"] = statistics.median(abs(math.degrees(math.atan2(reading[2], reading[3])) - bearing) for reading in seen)
    return result


def table(scores):
    """A markdown table with one row per spot."""
    lines = ["| Spot | Frames | No face | Distance off (m) | Direction off (deg) | False faces |", "|---|---|---|---|---|---|"]
    for spot, got in zip(SPOTS, scores):
        misses = ["-" if got[key] is None else f"{got[key]:.2f}" for key in ("distance_error", "bearing_error")]
        faces = "-" if got["false_faces"] is None else got["false_faces"]
        lines.append(f"| {spot[0]} | {got['frames']} | {got['gone']} | {misses[0]} | {misses[1]} | {faces} |")
    return "\n".join(lines)


def feelings_table(counts):
    """A markdown table of the feeling words read per asked face."""
    lines = ["| Spot | Read right | happy | sad | neutral | no_face |", "|---|---|---|---|---|---|"]
    for (label, _, word), got in zip(FEELING_STEPS, counts):
        cells = " | ".join(str(got[key]) for key in FEELING_WORDS)
        lines.append(f"| {label} | {got[word]}/{sum(got.values())} | {cells} |")
    return "\n".join(lines)


def countdown(wait):
    """Prints the go-to-your-mark countdown."""
    print("go to your mark:", flush=True)
    for left in range(wait, 0, -1):
        print(left, flush=True)
        sleep(1)


def main():
    parser = argparse.ArgumentParser(description="Check Belfy's eyes with a real camera.")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--frames", type=int, default=30)
    parser.add_argument("--wait", type=int, default=10)
    parser.add_argument("--feelings", action="store_true")
    args = parser.parse_args()
    camera = cv2.VideoCapture(args.camera)
    opened = camera.isOpened()
    camera.release()
    if not opened:
        sys.exit("no camera found")
    eyes = Eyes()
    scores = []
    counts = []
    try:
        if args.feelings:
            for number, (label, meters, word) in enumerate(FEELING_STEPS, 1):
                input(f"Step {number} of {len(FEELING_STEPS)}: stand {meters} m from the camera and make a {word} face. Press Enter, then you get {args.wait} seconds to get there. ")
                countdown(args.wait)
                with closing(live.camera_frames(args.camera)) as frames:
                    counts.append(Counter(eyes.sense(frame)[0] for _, frame in islice(frames, args.frames)))
                print("got it")
            print(feelings_table(counts))
            print("One person, acted faces, nothing tuned: this is a check, not a score.")
            return
        for number, spot in enumerate(SPOTS, 1):
            input(f"Step {number} of {len(SPOTS)}: {spot[0]}. Press Enter, then you get {args.wait} seconds to get there. ")
            countdown(args.wait)
            with closing(live.camera_frames(args.camera)) as frames:
                scores.append(score(spot, [eyes.sense(frame) for _, frame in islice(frames, args.frames)]))
            print("got it")
    except KeyboardInterrupt:
        return
    print(table(scores))
    print(f"Direction off also includes the gap between your webcam's view angle and the ESP32 camera's {FOV_DEG} degrees.")


if __name__ == "__main__":
    main()
