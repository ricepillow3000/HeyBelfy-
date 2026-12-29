"""Is Belfy ready to fly? Prints a go or no-go list. It only reads, so her flaps never move.
Run: python ready.py                      the numbers in body.json and layout.json
     python ready.py --ip 192.168.1.50    also asks her real Pico for /status, the one page this opens

It takes --ip to get a GO. hardware/prototype-1/PARTS-DAY.md says how to get each number.
USB_V is a GUESS: a full battery is 4.2 V (adafruit.com/product/3898), and with USB in the battery check sees about 4.7 V.
"""
import argparse
import http.client
import json
import math
import re
import statistics
import sys
import textwrap
import urllib.request

import balance
import body

INO = body.HERE.parents[2] / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino"
LOW_BATT_V = float(re.search(r"LOW_BATT_V = ([\d.]+)f;", INO.read_text(encoding="utf-8"))[1])
USB_V = 4.35
LOOKS = 5
WAIT_S = 1


def before_flight(key):
    return key.startswith("part_") or key in ("balloon_diameter_in", "balloon_count", "lift_g", "sensor2_left_deg")


def guesses(values, path):
    left = [key for key in values if body.status(key, path) == "GUESS"]
    return [key for key in left if before_flight(key)], [key for key in left if not before_flight(key) and key not in body.DERIVED]


def measured(values, path):
    todo = guesses(values, path)[0]
    return not todo, f"Still a GUESS in body.json, measure these: {', '.join(todo)}" if todo else "Every number she needs before flight is MEASURED"


def fitted(values):
    off = [key for key, value in values.items() if (key.endswith("_present") or key == "battery_v") and not value]
    return not off, f"Not on her yet, says body.json: {', '.join(off)}" if off else "Every part is on her"


def floats(values, path):
    light, heavy = body.parts_g(values)
    spare = values["lift_g"] - heavy
    weigh = f"The balloon lifts {values['lift_g']:.1f} g ({body.status('lift_g', path)}) and her parts weigh {light:.1f} to {heavy:.1f} g"
    if spare <= 0:
        return False, f"{weigh}, {-spare:.1f} g too heavy. will_she_float.py shows what to cut"
    return True, f"She floats. {weigh}, so there's {spare:.1f} g left for clay"


def level(values):
    reach = 100 * balance.skin(values["body_radius_m"], balance.LAYOUT["ring_below_seam_m"])[0]
    said, ok = ["Clay can make her level"], True
    for end, grams in enumerate(body.parts_g(values)):
        parts, clay = balance.places(values, end), values["lift_g"] - grams
        if clay <= 0:
            return False, "No room for clay, so she can't be made level yet"
        forward, left = balance.clay_spot(parts, clay)
        ok = ok and math.hypot(forward, left) < reach
        said.append(f"With {grams:.1f} g of parts: {balance.words(*balance.tilt(parts))}. {clay:.1f} g of clay goes {abs(forward):.1f} cm "
                    f"{'forward' if forward > 0 else 'back'} and {abs(left):.1f} cm {'left' if left > 0 else 'right'} of her belly middle")
    return ok, "\n".join(dict.fromkeys(said)) if ok else "Clay can't level her. Move the battery toward the side that's up"


def sensor2_clear(values):
    at, drawn = values["sensor2_left_deg"], next(p["around_deg"] for p in balance.LAYOUT["parts"] if p["name"] == "sensor2")
    widest = balance.widest_sensor_spot(values)
    if at > widest:
        return False, f"Sensor 2 sits {at} deg left, so her own flap gets in its way. Slide it to {widest} deg or less"
    if at != drawn:
        return False, f"Sensor 2 is {at} deg left in body.json but {drawn} in layout.json. Write the real one in both"
    return True, f"Sensor 2 sits {at} deg left, clear of her flap. {widest} is the most"


def look(ip):
    try:
        with urllib.request.urlopen(f"http://{ip.removeprefix('http://').rstrip('/')}/status", timeout=WAIT_S) as answer:
            said = json.loads(answer.read())
        return said["tof_ok"], (said["forward_mm"], said["angled_mm"]), said["battery_v"]
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        return None


def sees(values, name, hole, answers, mm):
    low, high, far = 1000 * values["sensor_min_m"], 1000 * values["sensor_max_m"], values["sensor_far_mm"]
    if not all(answers):
        return False, f"{name} isn't answering. Check its 5 wires, most of all SHUT in hole {hole}. Then switch her off and on"
    if mm == far:
        return True, f"{name} sees open air, nothing within {high / 1000:.0f} m"
    if not low <= mm <= high:
        return False, f"{name} reads {mm} mm, which makes no sense. Clean its eye, point it at a wall 1 to 2 m away and check SHUT in hole {hole}"
    close = f". Closer than {values['stop_mm']} mm she backs away, so give her room" if mm < values["stop_mm"] else ""
    return True, f"{name} reads {mm} mm{close}"


def battery(volts):
    if volts == 0:
        return False, "No battery reading. Is the switch ON? Check the two 100k resistors at hole 31"
    if volts > USB_V:
        return False, f"{volts:.2f} V is USB power, not the battery. Unplug the USB cable, then switch the battery on"
    if volts <= LOW_BATT_V:
        return False, f"The battery is at {volts:.2f} V and her flaps stop under {LOW_BATT_V} V. Charge it"
    return True, f"The battery is at {volts:.2f} V. Her flaps stop under {LOW_BATT_V} V"


def live(values, ip):
    heard = [seen for seen in (look(ip) for _ in range(LOOKS)) if seen]
    answered = 2 * len(heard) > LOOKS, f"Her Pico answered {len(heard)} of {LOOKS} times at {ip}"
    if not answered[0]:
        return [(False, f"{answered[1]}. Is she on, with a steady green light, on the same Wi-Fi?")]
    oks, distances, volts = zip(*heard)
    eyes = [sees(values, name, hole, [ok[i] for ok in oks], statistics.median_low(mm[i] for mm in distances))
            for i, (name, hole) in enumerate((("Sensor 1 (front)", 9), ("Sensor 2 (left)", 10)))]
    return [answered, *eyes, battery(min(volts))]


def show(ok, words):
    lines = [piece for line in words.split("\n") for piece in textwrap.wrap(line, 110)]
    print(f"[{' GO  ' if ok else 'NO-GO'}] " + "\n        ".join(lines))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Is Belfy ready to fly? It only reads, so her flaps never move")
    parser.add_argument("--ip", help="her address, like 192.168.1.50")
    parser.add_argument("--body", help="another body.json to check")
    args = parser.parse_args(argv)
    try:
        values = body.load(args.body)
    except ValueError as wrong:
        print(f"NO-GO: body.json has a mistake in it. {wrong}")
        return 1
    rows = [measured(values, args.body), fitted(values), floats(values, args.body), level(values), sensor2_clear(values)]
    rows += live(values, args.ip) if args.ip else [(False, "Her real Pico wasn't asked. Run this again with --ip and her address")]
    for ok, words in rows:
        show(ok, words)
    later = guesses(values, args.body)[1]
    if later:
        print("\n".join(["", *textwrap.wrap(f"Also a GUESS, but she can fly without them: {', '.join(later)}", 118)]))
    stops = sum(not ok for ok, _ in rows)
    print(f"\nNO-GO: {stops} to fix first." if stops else "\nGO: ready for her first float, on a string.")
    return 1 if stops else 0


if __name__ == "__main__":
    sys.exit(main())
