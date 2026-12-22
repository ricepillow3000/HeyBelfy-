"""Flies the same 20 s trip to any Belfy, real or pretend, through her laptop code's own Belfy class.

    python flight_log.py --to 192.168.1.50 --log real.jsonl --listen 127.0.0.1:8081
    python twin_flight.py --ip 127.0.0.1:8081

The trip is PREREG.md's twin check: hello twice, every move, an unknown command, wander, ping, stop and chirp. A held key
is sent every 0.15 s like belfy_remote.py does. It asks /status every 0.1 s, each ask on its own so a lost one doesn't
hold up the next. It only runs while body.json says her flap motors are off, so the motors stay off.
"""

import argparse
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "hardware" / "prototype-1" / "laptop")]

import body
from belfy_remote import Belfy

HOLD_EVERY, SECONDS, EVERY = 0.15, 20.0, 0.1


def held(go, start, end):
    return [(start + k * HOLD_EVERY, go) for k in range(int((end - start) / HOLD_EVERY + 1e-9) + 1)]


TRIP = [(0.5, "hello"), (1.5, "hello"), *held("forward", 4.5, 6.5), (7.0, "fly"), *held("left", 7.5, 8.5), (9.0, "wander"),
        (11.0, "ping"), (12.0, "stop"), (12.5, "chirp"), *held("back", 13.0, 14.0), *held("right", 14.5, 15.5),
        (16.5, "hello"), (19.5, "stop")]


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
