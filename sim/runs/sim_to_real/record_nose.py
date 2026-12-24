"""Writes down what Belfy's nose sensor says at 10 spots, a minute each, so judge_real.py can hold it next to the simulator.

    python record_nose.py                      (finds her at belfy.local)
    python record_nose.py --to 192.168.1.50

It only reads. It asks her /status ten times a second, the question her brain asks, and never sends a move.
Each spot is one new file in Belfy-recordings in your home folder, safe from any repo cleanup. The first line says real or pretend, the true distance and the spot. Every other
line is flight_log.py's, with her answer exactly as it came: {"t", "path", "query", "status_code", "body", "rtt_ms"}.
A file is only named .jsonl once its spot is whole. If she goes quiet for QUIET_S seconds, nothing is saved and the spot starts over.
Belfy's pretend Picos answer as Python servers, so theirs start with pretend_.
Over USB she only prints one reading a second, so this uses Wi-Fi and the cable just powers her.
"""
import argparse
import json
import pathlib
import socket
import sys
import time
import urllib.request
from http.client import HTTPException
from urllib.parse import urlsplit

try:
    import msvcrt
except ImportError:
    msvcrt = None

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "real_body"))

from flight_log import ask_pico

EVERY_S, SECONDS, TIMEOUT_S, QUIET_S = 0.1, 60, 0.9, 5
WALLS_CM = 80, 110, 140, 180, 240
BOX_AHEAD_CM, BOX_ASIDE_CM = 40, 5


def record(ask, clock, wait, seconds, every_s):
    start = clock()
    for k in range(round(seconds / every_s)):
        wait(max(start + k * every_s - clock(), 0))
        sent = clock()
        code, _, body = ask("/status")
        yield {"t": round(sent - start, 4), "path": "/status", "query": {}, "status_code": code,
               "body": body.decode("utf-8", "replace"), "rtt_ms": round((clock() - sent) * 1000, 2)}


def save(path, notes, lines):
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    with open(part, "w", encoding="utf-8", newline="\n") as out:
        for line in (notes, *lines):
            out.write(json.dumps(line) + "\n")
    part.rename(path)


def load(path):
    notes, *lines = map(json.loads, pathlib.Path(path).read_text(encoding="utf-8").splitlines())
    return notes, lines


def find(to):
    try:
        url = urlsplit(to if "//" in to else f"//{to}")
        address = socket.gethostbyname(url.hostname or "") + (f":{url.port}" if url.port else "")
        with urllib.request.urlopen(f"http://{address}/status", timeout=5) as r:
            kind, status = "pretend" if "Python" in r.headers.get("Server", "") else "real", json.loads(r.read())
    except (OSError, HTTPException, ValueError):
        raise SystemExit("I can't find Belfy. Is her green light on, and is this laptop on the same Wi-Fi? Try --to with her address.") from None
    if not status["tof_ok"][0]:
        raise SystemExit("Her nose sensor isn't answering. Unplug her for 5 seconds, plug her back in and start again.")
    return address, kind


def asked(words):
    while msvcrt and msvcrt.kbhit():
        msvcrt.getwch()
    return input(words)


def typed_cm(words, about):
    while True:
        try:
            cm = float(asked(words))
        except ValueError:
            cm = 0
        if abs(cm - about) <= 25:
            return cm
        print(f"Type just the number, in cm, not inches. It should be near {about}.")


def awake(line):
    return line["status_code"] == 200 and json.loads(line["body"])["tof_ok"][0]


def one_spot(address, seconds):
    """A whole spot's lines, or None when she went quiet."""
    lines, last = [], 0.0
    for line in record(lambda path: ask_pico(f"http://{address}{path}", TIMEOUT_S), time.perf_counter, time.sleep, seconds, EVERY_S):
        lines.append(line)
        last = line["t"] if awake(line) else last
        if line["t"] - last > QUIET_S:
            return None
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description="Record Belfy's nose sensor. It only reads")
    parser.add_argument("--to", default="belfy.local", help="Belfy's address, printed when she starts")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path.home() / "Belfy-recordings")
    parser.add_argument("--seconds", type=float, default=SECONDS, help="how long to record each spot")
    args = parser.parse_args(argv)
    address, kind = find(args.to)
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    print(f"Found {'her' if kind == 'real' else 'a PRETEND Belfy, so these files say pretend'}. I only read, she won't move.")
    number = 0
    for about in WALLS_CM:
        for box in (False, True):
            number += 1
            print(f"\nSpot {number} of {2 * len(WALLS_CM)}")
            lines = None
            while lines is None:
                if box:
                    asked(f"Leave her there. Put a box on a chair, {BOX_AHEAD_CM} cm in front of her nose, its edge {BOX_ASIDE_CM} cm left of the line to the wall. Press Enter: ")
                else:
                    cm = typed_cm(f"No box. Put her at the very edge of a table, nose straight at a bare wall about {about} cm away. Measure nose to wall, type the cm, press Enter: ", about)
                print("Recording. Don't touch her.", flush=True)
                lines = one_spot(address, args.seconds)
                if lines is None:
                    print("\aShe went quiet. Check her cable and her green light, then do this spot again.")
            notes = {"kind": kind, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "spot": "box beside" if box else "bare wall",
                     "true_mm": round(cm * 10), "box": box, "seconds": args.seconds, "every_s": EVERY_S}
            save(args.out / f"{kind}_{stamp}_{number:02d}_{cm:g}cm{'_box' if box else ''}.jsonl", notes, lines)
            print(f"\aDone. She answered {sum(r['status_code'] == 200 for r in lines)} of {len(lines)} times.")
    print(f"\nAll done. The {number} files are in {args.out}")


if __name__ == "__main__":
    main()
