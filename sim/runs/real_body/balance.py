"""Does she hang level? Puts the middle of every weighed part of body.json where layout.json says and works out her nose dip and side lean.
Run: python balance.py   (or python balance.py path/to/body.json)

The balloon, its foil and its lift all sit at her middle, so only the taped-on parts tilt her: she turns until their
shared middle hangs straight under hers. Skin shape: a foil balloon's curve has cos(lean) = (out / radius)^2, the same shape
as sim/runs/physics/physics_facts.md math 1.
"""
import json
import math
import sys

import body

LAYOUT = json.loads((body.HERE / "layout.json").read_text(encoding="utf-8"))


def drop(radius, lean, steps=400):
    turn = lean / steps
    return radius / 2 * turn * sum(math.sqrt(math.cos((k + 0.5) * turn)) for k in range(steps))


def half_thick(radius):
    return drop(radius, math.pi / 2)


def skin(radius, below):
    low, high = 0.0, math.pi / 2
    for _ in range(50):
        middle = (low + high) / 2
        low, high = (middle, high) if drop(radius, middle) < below else (low, middle)
    return radius * math.sqrt(math.cos(low)), math.degrees(low)


def spot(ring, around_deg, slide_mm, up_mm, lift_mm):
    """Meters forward, left and below her middle, for a spot near her ring. ring is skin()'s answer there."""
    out, lean, around = ring[0], math.radians(ring[1]), math.radians(around_deg)
    slide, reach = slide_mm / 1000, out + (lift_mm * math.cos(lean) + up_mm * math.sin(lean)) / 1000
    return (reach * math.cos(around) - slide * math.sin(around), reach * math.sin(around) + slide * math.cos(around),
            LAYOUT["ring_below_seam_m"] + (lift_mm * math.sin(lean) - up_mm * math.cos(lean)) / 1000)


def middle_mm(part):
    """From a part's place on the ring to its own middle: left along the ring, up her skin, straight out."""
    if part["name"].startswith("flap_"):
        flap = LAYOUT["flap"]
        slide, up, lift = flap["hinge_mm"]
        return slide, up, lift + 1000 * (flap["starts_m"] + flap["long_m"] / 2)
    return part.get("slide_mm", 0), part.get("up_mm", 0), LAYOUT["sizes_mm"][part["size"]][2] / 2


def places(values, end):
    ring = skin(values["body_radius_m"], LAYOUT["ring_below_seam_m"])
    found = []
    for part in LAYOUT["parts"]:
        at = ((0.0, 0.0, LAYOUT["ring_below_seam_m"]) if isinstance(part["around_deg"], str)
              else spot(ring, part["around_deg"], *middle_mm(part)))
        found.append((values[part["grams_from"]][end] * part["share"], *at))
    return found


def tilt(parts):
    grams, forward, left, below = (sum(part[0] * (1 if k == 0 else part[k]) for part in parts) for k in range(4))
    if below <= 0:
        raise ValueError(f"the {grams:.1f} g of parts sit above her middle, so she would flip over")
    return math.degrees(math.atan2(forward, below)), math.degrees(math.atan2(left, below))


def clay_spot(parts, clay):
    return tuple(-100 * sum(part[0] * part[k] for part in parts) / clay for k in (1, 2))


def flap_gap(values, around_deg):
    """Smallest angle, seen from above, between where a sensor at around_deg looks and any spot her front left flap sweeps."""
    out, _ = skin(values["body_radius_m"], LAYOUT["ring_below_seam_m"])
    motor = math.radians(next(p["around_deg"] for p in LAYOUT["parts"] if p["name"] == "motor_front_left"))
    look, flap = math.radians(around_deg), LAYOUT["flap"]
    found = []
    for swing in range(-flap["swing_deg"], flap["swing_deg"] + 1, 2):
        way = motor + math.radians(swing)
        for k in range(21):
            reach = flap["starts_m"] + flap["long_m"] * k / 20
            x = out * (math.cos(motor) - math.cos(look)) + reach * math.cos(way)
            y = out * (math.sin(motor) - math.sin(look)) + reach * math.sin(way)
            found.append(abs(math.degrees(math.remainder(math.atan2(y, x) - look, math.tau))))
    return min(found)


def widest_sensor_spot(values):
    spot = 0
    while flap_gap(values, spot + 1) > values["sensor_fov_deg"] / 2:
        spot += 1
    return spot


def words(nose, side):
    return f"nose {abs(nose):.1f} deg {'down' if nose > 0 else 'up'}, {'left' if side > 0 else 'right'} side {abs(side):.1f} deg down"


def report(path=None):
    values = body.load(path)
    radius = values["body_radius_m"]
    out, lean = skin(radius, LAYOUT["ring_below_seam_m"])
    lines = [f"Balloon {200 * radius:.1f} cm wide, {200 * half_thick(radius):.1f} cm thick. The ring sits {100 * out:.1f} cm out, "
             f"where the skin faces {lean:.1f} deg down.", ""]
    for end, name in enumerate(("light", "heavy")):
        parts = places(values, end)
        clay = values["lift_g"] - body.parts_g(values)[end]
        lines.append(f"{name} parts, no clay: {words(*tilt(parts))}")
        if clay > 0:
            under = (clay, 0.0, 0.0, half_thick(radius))
            forward, left = clay_spot(parts, clay)
            lines += [f"  {clay:.1f} g clay under her belly: {words(*tilt([*parts, under]))}",
                      f"  dead level with that clay {abs(forward):.1f} cm {'forward' if forward > 0 else 'back'} and "
                      f"{abs(left):.1f} cm {'left' if left > 0 else 'right'} of her belly middle"]
    drawn = next(p["around_deg"] for p in LAYOUT["parts"] if p["name"] == "sensor2")
    lines += ["", f"Sensor 2 sits {drawn} deg left of the nose. Her front left flap stays {flap_gap(values, drawn):.0f} deg away from the middle of "
              f"its view, and its view ends {values['sensor_fov_deg'] / 2} deg out.",
              f"It can slide out to {widest_sensor_spot(values)} deg. Past that her own flap swings into its view."]
    return "\n".join([*lines, "", "GUESS until the parts are weighed and taped on: angles come from MJ's drawing."])


if __name__ == "__main__":
    print(report(sys.argv[1] if len(sys.argv) > 1 else None))
