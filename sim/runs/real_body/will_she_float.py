"""Will she float? Grams left over for each balloon choice, at the light, middle and heavy ends of her parts.
Run: python will_she_float.py   (or python will_she_float.py path/to/body.json)

Parts: every part_..._g entry in body.json, [light, heavy] grams (body.parts_g).
Lift: one 36 inch round is body.json's lift_g (balloon.py with the foil fitted to the real test) and Qualatex's chart number
from parts-and-weight.md. Two 28 inch is what John and MJ measured (balloon.MEASURED_LIFT).
Cuts: "If it's too heavy, cut in this order" in parts-and-weight.md, each one alone, taken off the heavy end.
"""
import json
import pathlib
import re
import sys

import balloon
import body

NOTES = body.HERE.parents[2] / "hardware" / "prototype-1" / "parts-and-weight.md"
QUALATEX_36_G = 66


def choices(raw, values):
    inches, count, grams = balloon.MEASURED_LIFT
    return [(f'{values["balloon_count"]} x {values["balloon_diameter_in"]} inch, fitted foil', values["lift_g"],
             f'{raw["lift_g"]["status"]}, body.json lift_g, foil {balloon.SKIN_G_M2[1]:.1f} g/m^2'),
            ("1 x 36 inch, Qualatex chart", QUALATEX_36_G, "GUESS, Qualatex chart in parts-and-weight.md, not tested"),
            (f"{count} x {inches} inch, weighed", grams, "MEASURED, progress/2026-12-22-sensor-and-balloons")]


def cuts(text):
    section = text.split("## If it's too heavy, cut in this order", 1)[1].split("\n## ")[0]
    found = re.findall(r"^\d+\. (.+?)\. Saves about ([\d.]+)(?: to ([\d.]+))? g", section, re.M)
    if len(found) != len(re.findall(r"^\d+\. ", section, re.M)):
        raise ValueError('a cut in parts-and-weight.md is not written like "1. Do this. Saves about 3 to 4 g", so I can\'t read its grams')
    return [(what, float(low), float(high or low)) for what, low, high in found]


def span(low, high, sign=""):
    return f"{low:{sign}.1f}" if low == high else f"{low:{sign}.1f} to {high:{sign}.1f}"


def table(path=None):
    raw = json.loads(pathlib.Path(path or body.HERE / "body.json").read_text(encoding="utf-8"))
    values = body.load(path)
    light, heavy = body.parts_g(values)
    battery = values["part_battery_g"]
    ends = [("light", light, battery[0]), ("middle", (light + heavy) / 2, sum(battery) / 2), ("heavy", heavy, battery[1])]
    parts = [k for k in raw if k.startswith("part_")]
    measured = sum(raw[k]["value"][0] for k in parts if raw[k]["status"] == "MEASURED")
    picks = choices(raw, values)
    lines = [f"Parts: {len(parts)} body.json entries, {light:.1f} to {heavy:.1f} g. {measured:.1f} g of it is MEASURED, the rest is GUESS.",
             *(f"Lift, {name}: {grams} g ({sure})" for name, grams, sure in picks), "",
             "| Parts end | Parts (g) | " + " | ".join(f"{name}: spare g, biggest battery g" for name, _, _ in picks) + " |",
             "|---|---|" + "---|" * len(picks)]
    for end, grams, cell in ends:
        row = [f"{lift - grams:+.1f} spare, battery up to {lift - grams + cell:.1f}" for _, lift, _ in picks]
        lines.append(f"| {end} | {grams:.1f} | " + " | ".join(row) + " |")
    lines += ["", "Cuts from parts-and-weight.md, each one alone, on the heavy end:", "",
              "| Cut | Saves (g) | " + " | ".join(f"{name}: spare g" for name, _, _ in picks) + " |",
              "|---|---|" + "---|" * len(picks)]
    for what, low, high in cuts(NOTES.read_text(encoding="utf-8")):
        row = [span(lift - heavy + low, lift - heavy + high, "+") for _, lift, _ in picks]
        lines.append(f"| {what} | {span(low, high)} | " + " | ".join(row) + " |")
    lines += ["", "Lift moves: about 0.4 g per 1 C warmer or cooler (parts-and-weight.md), and helium leaks out over days",
              "(not measured yet: the day 3 and day 7 tests in parts-and-weight.md). Spare under 0 means she sinks."]
    return "\n".join(lines)


if __name__ == "__main__":
    print(table(sys.argv[1] if len(sys.argv) > 1 else None))
