"""Writes BLUEPRINT.md, the one page every helper reads, from body.json and blueprint_words.md. The page is never edited by hand.
Run: python blueprint.py           writes the page
     python blueprint.py --check   fails, naming the number, when the page is old, when a guess that steers a flight has no low and high, when a
                                   chosen number isn't her chip's, or when real_body.py or fast.py types one of these numbers differently.
A number steers a flight when real_body.py or fast.py reads it. x_range_unit holds the low and high of x_unit. x_flat_unit is a second sum for x_unit."""
import ast
import hashlib
import json
import re
import sys
from collections import Counter
from contextlib import suppress

import body

HERE, INO = body.HERE, body.HERE.parents[2] / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino"
CHIP = {**{name.lower(): rf"const \w+ {name} = ([\d.]+)f?;" for name in ("STOP_MM", "SLOW_MM", "ESCAPE_MS", "QUIET_MS", "RAMP_PER_S", "FLAP_HZ")},
        "default_power": r'arg\("speed"\)\.toFloat\(\) : ([\d.]+)f', "escape_power": r"fwd = -([\d.]+)f;", "escape_turn": r"turn = ([\d.]+)f \* escapeTurn",
        "slow_share": r"fwd \*= ([\d.]+)f", "slow_turn": r"-([\d.]+)f \* TOF_ANGLED_SIDE", "sensor_far_mm": r"distMm\[i\] = (\d{2,});"}
GROUPS = {"Her size, lift and weight": ("balloon", "moving", "lift", "part"), "How she moves": ("thrust", "drag", "top", "turn", "spin", "flap"),
          "Doors": ("door", "width"), "Her distance sensors": ("sensor", "sensor2"), "The room's air": ("draft",), "Wi-Fi": ("wifi",)}
ON_HER, CHOSEN, OTHER = "What's on her today", "Chosen in her chip's program", "Everything else"


def read(name):
    return (HERE / name).read_text(encoding="utf-8")


def low_high(raw, key):
    return next((entry["value"] for name, entry in raw.items() if "_range" in name and name.replace("_range", "") == key), None)


def steers(raw, code):
    keys = {key for key in raw if f'"{key}"' in code} | {key for made, parts in body.DERIVED.items() if f'"{made}"' in code for key in parts}
    return keys | ({key for key in raw if key.startswith(("part_", "lift_"))} if "spare_g(" in code else set())


def kind(entry):
    return "CHOSEN" if entry["source"] == INO.name else entry["status"]


def group(key, entry):
    if kind(entry) == "CHOSEN":
        return CHOSEN
    if key.endswith("_present") or key == "battery_v":
        return ON_HER
    return next((title for title, words in GROUPS.items() if key.split("_")[0] in words), OTHER)


def row(raw, key, flown):
    entry, how = raw[key], {"CHOSEN": "her program", "MEASURED": "done"}
    value, ends = entry["value"], low_high(raw, key) or ["", ""]
    if type(value) is list:
        value, ends = value[0] if value[0] == value[1] else "in between", value
    said = ("no", "yes")[value] if type(value) is bool else value
    return f"| `{key}` | {said} | {ends[0]} | {ends[1]} | {entry['unit'].split(',')[0]} | {kind(entry)} | {'yes' if key in flown else ''} | {how.get(kind(entry)) or entry['measure']} |"


def door(raw):
    gap, still, flapping = (raw[key]["value"] for key in ("door_open_m", "width_still_m", "width_flapping_m"))
    sure = ", ".join(sorted({raw[key]["status"] for key in ("door_open_m", "width_still_m", "width_flapping_m")}))
    fits = "Yes." if max(still, flapping) < gap else "Only with her flaps still." if still < gap else "No."
    return f"**Does she fit through a door? {fits}** The door is {gap} m open. She's {flapping} m wide while flapping and {still} m with her flaps still. How sure: {sure}. Our flights don't know about the flaps yet. They fly a bare balloon, {2 * body.load()['body_radius_m']:.2f} m wide."


def clashes(raw):
    for key in raw:
        if "_flat_" in key and "_range" not in key:
            old = key.replace("_flat", "")
            new = raw[key]["value"]
            low, high = low_high(raw, old) or (new, new)
            yield (f"- `{old}` is {raw[old]['value']} {raw[old]['unit']}. `{key}` is {new}{'' if low <= new <= high else f', outside our own low and high, {low} to {high}'}. "
                   f"To settle it: {raw[key]['measure']}.")


def fingerprint(raw):
    return hashlib.sha256(json.dumps({key: entry["value"] for key, entry in raw.items()}, sort_keys=True).encode()).hexdigest()[:8]


def page(raw, code):
    flown, shown = steers(raw, code), [key for key in raw if "_range" not in key or key.replace("_range", "") not in raw]
    count, tables = Counter(kind(raw[key]) for key in shown), []
    for title in (*GROUPS, ON_HER, OTHER, CHOSEN):
        if rows := [row(raw, key, flown) for key in shown if group(key, raw[key]) == title]:
            tables.append(f"### {title}\n\n| Number | Value | Low | High | Unit | How sure | Steers a flight | How to measure it |\n|---|---|---|---|---|---|---|---|\n" + "\n".join(rows))
    words = {"FINGERPRINT": fingerprint(raw), "DOOR": door(raw), "CLASHES": "\n".join(clashes(raw)), "TABLES": "\n\n".join(tables),
             "MEASURED": count["MEASURED"], "CHOSEN": count["CHOSEN"], "GUESSED": count["GUESS"]}
    return re.sub(r"\{([A-Z]+)\}", lambda hole: str(words[hole[1]]), read("blueprint_words.md"))


def typed(code):
    for line in ast.parse(code).body:
        for name in line.targets if isinstance(line, ast.Assign) else ():
            pairs = zip(name.elts, line.value.elts) if isinstance(name, ast.Tuple) and isinstance(line.value, ast.Tuple) else [(name, line.value)]
            for one, value in pairs:
                with suppress(ValueError):
                    said = ast.literal_eval(value)
                    yield one.id, list(said) if isinstance(said, tuple) else said


def problems(raw, saved, codes, ino):
    code, ino = "\n".join(codes.values()), re.sub("//.*", "", ino)
    if saved != (new := page(raw, code)):
        moved = {key for line in {*new.splitlines()} ^ {*saved.splitlines()} for key in re.findall(r"^\| `(\w+)`", line)}
        yield f"BLUEPRINT.md is old{': ' + ', '.join(sorted(moved)) if moved else ''}. Run blueprint.py"
    for key in sorted(steers(raw, code) - {"balloon_count"}):
        if raw[key]["status"] == "GUESS" and type(raw[key]["value"]) in (int, float) and not low_high(raw, key):
            yield f"{key} is a guess that steers a flight, and it has no low and high"
    for key in [key for key in raw if kind(raw[key]) == "CHOSEN"]:
        found = {float(number) for number in re.findall(CHIP.get(key, "(?!)"), ino)}
        if found != {raw[key]["value"]}:
            yield f"{key} is {raw[key]['value']} in body.json and {sorted(found) or 'nowhere'} in {INO.name}"
    for file, text in codes.items():
        for name, value in typed(text):
            ours = {key: raw[key]["value"] for key in raw if f"{key}_".startswith(f"{name.lower()}_") and type(raw[key]["value"]) in ((list,) if type(value) is list else (int, float))}
            if ours and value not in ours.values():
                yield f"{file} types {name} = {value}, but body.json has {ours}"


def main(args):
    body.load()
    raw, codes = json.loads(read("body.json")), {name: read(name) for name in ("real_body.py", "fast.py")}
    if "--check" not in args:
        (HERE / "BLUEPRINT.md").write_text(page(raw, "\n".join(codes.values())), encoding="utf-8", newline="\n")
        print(f"Wrote BLUEPRINT.md, fingerprint {fingerprint(raw)}")
        return 0
    wrong = list(problems(raw, read("BLUEPRINT.md"), codes, INO.read_text(encoding="utf-8")))
    print("\n".join(wrong) or "The blueprint is true today.")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
