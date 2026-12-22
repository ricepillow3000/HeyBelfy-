"""Belfy's real body numbers, from body.json next to this file.

load() gives plain key -> value, plus body_radius_m worked out from balloon_diameter_in: a foil balloon made of two flat
circles puffs up to radius = flat radius / 1.3110 (sim/runs/physics/physics_facts.md math 1).
A file without a value for every key in the body.json next to this file fails at load, naming the missing keys.
status(key) says GUESS or MEASURED. A worked-out number is as sure as the balloon size it comes from.
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
DERIVED = {"body_radius_m": "balloon_diameter_in"}


def _raw(path):
    return json.loads(pathlib.Path(path or HERE / "body.json").read_text(encoding="utf-8"))


def load(path=None):
    raw = _raw(path)
    missing = [key for key in _raw(None) if not isinstance(raw.get(key), dict) or "value" not in raw[key]]
    if missing:
        raise ValueError(f"{path} has no value for {', '.join(missing)}")
    values = {key: entry["value"] for key, entry in raw.items()}
    values["body_radius_m"] = values["balloon_diameter_in"] * 0.0254 / 2 / 1.3110
    return values


def status(key, path=None):
    return _raw(path)[DERIVED.get(key, key)]["status"]
