"""Counts how often Belfy's distance sensors give a broken reading. It only asks for /status, so nothing moves.

    python count_zeros.py --ip 192.168.1.50

It asks again as soon as she answers. Her code turns a broken reading into 0. Keep things 10 cm or more from the sensor, because touching it reads 0 too.
Run it before loading proof/bad-readings/two-in-a-row.patch, because that code skips single broken readings.
"""
import argparse
import json
import time
import urllib.request
from http.client import HTTPException

EYES = (("front", "forward_mm"), ("left", "angled_mm"))
NOTHING_NEAR = 9999
READINGS_PER_S = 25


def looks(host, seconds):
    seen, lost, end = [], 0, time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            seen.append(json.loads(urllib.request.urlopen(f"http://{host}/status", timeout=1).read()))
        except (OSError, HTTPException, ValueError):
            lost += 1
    return seen, lost


def words(name, key, eye, seen, seconds):
    if not any(look["tof_ok"][eye] or look[key] != NOTHING_NEAR for look in seen):
        return f"{name}: not answering, so not counted"
    n, zeros = len(seen), sum(look[key] == 0 for look in seen)
    share = f"{zeros} zeros ({100 * zeros / n:.2f}%)" if zeros else f"0 zeros, so very likely under {300 / min(n, READINGS_PER_S * seconds):.2f}%"
    return f"{name}: {n} looks, {share}"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Count Belfy's broken distance readings, with nothing moving")
    parser.add_argument("--ip", default="belfy.local", help="Belfy's address, real or pretend")
    parser.add_argument("--minutes", type=float, default=5)
    args = parser.parse_args(argv)
    seen, lost = looks(args.ip, args.minutes * 60)
    if not seen:
        print(f"No answer from Belfy at {args.ip}. Is she on the same Wi-Fi?")
        return
    for eye, (name, key) in enumerate(EYES):
        print(words(name, key, eye, seen, args.minutes * 60))
    print(f"lost messages: {lost}")


if __name__ == "__main__":
    main()
