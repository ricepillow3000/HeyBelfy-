"""Belfy's real body numbers, from body.json next to this file.

load() gives plain key -> value, plus two worked-out numbers:
  body_radius_m, one balloon's radius from balloon_diameter_in: a foil balloon made of two flat circles puffs up to
      radius = flat radius / 1.3110 (sim/runs/physics/physics_facts.md math 1).
  body_offsets_m, where each balloon's middle sits along her heading from her middle, front first: side_by_side lines
      balloon_count balloons up edge to edge, one ahead of the next; stacked puts them on top of each other in one spot.
A file without a value for every key in the body.json next to this file fails at load, naming the missing keys, and so
does a balloon_count that isn't a whole number 1 or more, a balloon_layout that isn't side_by_side or stacked, a
..._present that isn't true or false, a part_..._g or a range that isn't [low, high], or anything else that isn't one real number.
Numbers that can't be true fail too: a size or rate that isn't above 0, a share outside 0 to 1, a stop_mm that isn't under slow_mm.
parts_g(values) adds up every part_..._g entry, [light, heavy]. Adding a part is adding its one entry.
spare_g(values) is lift_g minus the middle of that: under 0 she is too heavy to float.
A GUESS also has a measure field: how to turn it into a real number. blueprint.py writes them all into BLUEPRINT.md.
status(key) says GUESS or MEASURED. A worked-out number is MEASURED only when every entry it comes from is.
"""
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
DERIVED = {"body_radius_m": ("balloon_diameter_in",), "body_offsets_m": ("balloon_diameter_in", "balloon_count", "balloon_layout")}
LAYOUTS = ("side_by_side", "stacked")
SHARES = ("sensor_dropout", "wifi_loss_rate", "default_power", "escape_power", "escape_turn", "slow_share", "slow_turn", "flap_fold")
CAN_BE_0 = (*SHARES, "battery_v", "sensor_noise_m", "wifi_delay_ms", "draft_m_s", "lift_range_g")
LOW_HIGH = (("stop_mm", "slow_mm"), ("sensor_min_m", "sensor_max_m"))


def offsets(radius, count, layout):
    return [0.0] if layout == "stacked" else [radius * (count - 1 - 2 * k) for k in range(count)]


def _raw(path):
    return json.loads(pathlib.Path(path or HERE / "body.json").read_text(encoding="utf-8"))


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _right(key, value):
    if key == "balloon_layout":
        return value in LAYOUTS
    if key.endswith("_present"):
        return type(value) is bool
    if key.startswith("part_") or "_range" in key:
        return type(value) is list and len(value) == 2 and all(map(_number, value)) and 0 <= value[0] <= value[1]
    return _number(value)


def _possible(key, value):
    if key in ("lift_g", "balloon_layout") or key.startswith("part_") or key.endswith("_present"):
        return True
    low, high = value if type(value) is list else (value, value)
    middle = key.replace("_range", "")
    return (low >= 0 if {key, middle} & {*CAN_BE_0} else low > 0) and (middle not in SHARES or high <= 1)


def load(path=None):
    path = path or HERE / "body.json"
    raw = _raw(path)
    missing = [key for key in {**_raw(None), **raw} if not isinstance(raw.get(key), dict) or "value" not in raw[key]]
    if missing:
        raise ValueError(f"{path} has no value for {', '.join(missing)}")
    values = {key: entry["value"] for key, entry in raw.items()}
    if type(values["balloon_count"]) is not int or values["balloon_count"] < 1:
        raise ValueError(f"{path} has balloon_count {values['balloon_count']!r}, not a whole number 1 or more")
    if values["balloon_layout"] not in LAYOUTS:
        raise ValueError(f"{path} has balloon_layout {values['balloon_layout']!r}, not one of {', '.join(LAYOUTS)}")
    wrong = [key for key, value in values.items() if not _right(key, value)]
    if wrong:
        raise ValueError(f"{path} has {', '.join(wrong)} written the wrong way: a part is true or false, a part's weight is "
                         "[light, heavy] grams, a range is [low, high], the rest are plain numbers like battery_v in volts")
    odd = [key for key, value in values.items() if not _possible(key, value)]
    odd += [f"{low} {values[low]} not under {high} {values[high]}" for low, high in LOW_HIGH if values[low] >= values[high]]
    if odd:
        raise ValueError(f"{path} has {', '.join(odd)}, which can't be: a size or rate is above 0, a share is 0 to 1, stop comes before slow")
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
