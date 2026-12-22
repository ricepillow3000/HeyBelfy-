"""Flies the same 25 s trip to any Belfy, real or pretend, through her laptop code's own Belfy class.

    python flight_log.py --to 192.168.1.50 --log real.jsonl --listen 127.0.0.1:8081
    python twin_flight.py --ip 127.0.0.1:8081

The trip is PREREG.md's round 2 twin check: hello, every move, an unknown command, wander, ping, stop and chirp. A held
key is sent every 0.15 s like belfy_remote.py does, and the gaps between keys are 0.2 s or 1.5 s, far from her 0.5 s
timeout. Wander and stop go twice, 0.2 s apart, so one lost message only moves them a little. It asks /status every
0.1 s, each ask on its own so a lost one doesn't hold up the next. twin_room.py's room walks up to her while she
wanders, while she's idle and while she's held forward. It only runs while body.json says her flap motors are off.
"""

import argparse
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "hardware" / "prototype-1" / "laptop")]

from belfy_remote import Belfy

import body

HOLD_EVERY, SECONDS, EVERY, AGAIN = 0.15, 25.0, 0.1, 0.2


def held(go, start, end):
    return [(start + k * HOLD_EVERY, go) for k in range(int((end - start) / HOLD_EVERY + 1e-9) + 1)]


def twice(go, at):
    return [(at, go), (at + AGAIN, go)]


TRIP = [(0.5, "hello"), *held("forward", 4.0, 5.5), *held("left", 5.7, 6.6), (7.6, "fly"), *held("back", 8.1, 9.0),
        *held("right", 9.2, 10.1), *twice("wander", 11.6), (14.5, "ping"), *twice("stop", 15.0), (15.5, "chirp"),
        (17.0, "hello"), *held("forward", 20.5, 22.6), (24.0, "stop")]


def fly(ip, trip=TRIP, seconds=SECONDS, every=EVERY):
    belfy, pace, asks = Belfy(ip), threading.Event(), []
    steps = sorted([(k * every, None) for k in range(round(seconds / every) + 1)] + list(trip), key=lambda step: step[0])
    start = time.monotonic()
    for at, go in steps:
        pace.wait(max(0.0, start + at - time.monotonic()))
        if go:
            belfy.send(go=go)
        else:
            asks.append(threading.Thread(target=belfy.status, daemon=True))
            asks[-1].start()
    for ask in asks:
        ask.join()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fly PREREG.md's twin check trip to any Belfy")
    parser.add_argument("--ip", required=True, help="where to send it, like flight_log.py's --listen address")
    parser.add_argument("--body", help="another body.json, to check her flap motors are off")
    args = parser.parse_args(argv)
    if body.load(args.body)["flap_motors_present"]:
        raise SystemExit("body.json says her flap motors are fitted, so this trip would really flap them. It only runs with them off.")
    print(f"Flying the {SECONDS:.0f} s twin trip to {args.ip}", flush=True)
    fly(args.ip)
    print("Done. Stop flight_log.py with Ctrl+C.", flush=True)


if __name__ == "__main__":
    main()
