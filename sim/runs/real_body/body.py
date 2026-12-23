"""Belfy's real body numbers, from body.json next to this file.

load() gives plain key -> value, plus two worked-out numbers:
  body_radius_m, one balloon's radius from balloon_diameter_in: a foil balloon made of two flat circles puffs up to
      radius = flat radius / 1.3110 (sim/runs/physics/physics_facts.md math 1).
  body_offsets_m, where each balloon's middle sits along her heading from her middle, front first: side_by_side lines
      balloon_count balloons up edge to edge, one ahead of the next; stacked puts them on top of each other in one spot.
A file without a value for every key in the body.json next to this file fails at load, naming the missing keys, and so
does a balloon_count that isn't a whole number 1 or more, a balloon_layout that isn't side_by_side or stacked, a
part_..._g that isn't [light, heavy] grams, or any value that isn't the same kind as the one in the body.json next to this
file: a real number for a number, true or false for true or false, a list as long for a list.
parts_g(values) adds up every part_..._g entry, [light, heavy]. Adding a part is adding its one entry.
spare_g(values) is lift_g minus the middle of that: under 0 she is too heavy to float.
status(key) says GUESS or MEASURED. A worked-out number is MEASURED only when every entry it comes from is.
"""
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
DERIVED = {"body_radius_m": ("balloon_diameter_in",), "body_offsets_m": ("balloon_diameter_in", "balloon_count", "balloon_layout")}
LAYOUTS = ("side_by_side", "stacked")


def offsets(radius, count, layout):
    return [0.0] if layout == "stacked" else [radius * (count - 1 - 2 * k) for k in range(count)]


def _raw(path):
    return json.loads(pathlib.Path(path or HERE / "body.json").read_text(encoding="utf-8"))


def _like(value, example):
    if type(example) in (int, float):
        return type(value) in (int, float) and math.isfinite(value)
    if type(example) is list:
        return type(value) is list and len(value) == len(example) and all(map(_like, value, example))
    return type(value) is type(example)


def load(path=None):
    raw = _raw(path)
    missing = [key for key in _raw(None) if not isinstance(raw.get(key), dict) or "value" not in raw[key]]
    if missing:
        raise ValueError(f"{path} has no value for {', '.join(missing)}")
    values = {key: entry["value"] for key, entry in raw.items()}
    if type(values["balloon_count"]) is not int or values["balloon_count"] < 1:
        raise ValueError(f"{path} has balloon_count {values['balloon_count']!r}, not a whole number 1 or more")
    if values["balloon_layout"] not in LAYOUTS:
        raise ValueError(f"{path} has balloon_layout {values['balloon_layout']!r}, not one of {', '.join(LAYOUTS)}")
    wrong = [key for key, entry in _raw(None).items() if not _like(values[key], entry["value"])]
    wrong += [k for k, v in values.items() if k.startswith("part_") and k not in wrong and not (_like(v, [0, 0]) and 0 <= v[0] <= v[1])]
    if wrong:
        raise ValueError(f"{path} has {', '.join(wrong)} written the wrong way: a part is true or false, a part's weight is "
                         "[light, heavy] grams, battery_v is volts")
    values["body_radius_m"] = values["balloon_diameter_in"] * 0.0254 / 2 / 1.3110
    values["body_offsets_m"] = offsets(values["body_radius_m"], values["balloon_count"], values["balloon_layout"])
    return values


def parts_g(values):
    return [sum(v[end] for k, v in values.items() if k.startswith("part_")) for end in (0, 1)]


def spare_g(values):
    return values["lift_g"] - sum(parts_g(values)) / 2


def status(key, path=None):
    raw = _raw(path)
    return "MEASURED" if all(raw[k]["status"] == "MEASURED" for k in DERIVED.get(key, (key,))) else "GUESS"
