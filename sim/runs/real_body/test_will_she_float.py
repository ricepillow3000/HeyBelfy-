import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]

import will_she_float


def body_with(tmp_path, lift, parts):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    for key in [k for k in raw if k.startswith("part_")]:
        raw[key]["value"] = [0, 0]
    raw["lift_g"]["value"] = lift
    for name, grams in parts.items():
        raw[name] = {"value": grams, "unit": "g", "status": "GUESS", "source": "test"}
    path = tmp_path / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def test_each_row_is_lift_minus_parts_and_the_battery_can_grow_by_the_spare(tmp_path):
    out = will_she_float.table(body_with(tmp_path, 50, {"part_battery_g": [8.0, 10.0], "part_motors_g": [30.0, 40.0]}))
    assert "| light | 38.0 | +12.0 spare, battery up to 20.0 | +28.0 spare, battery up to 36.0 |" in out
    assert "| heavy | 50.0 | +0.0 spare, battery up to 10.0 | +16.0 spare, battery up to 26.0 |" in out


def test_parts_heavier_than_the_lift_show_as_minus_spare(tmp_path):
    out = will_she_float.table(body_with(tmp_path, 40, {"part_battery_g": [8.0, 8.0], "part_motors_g": [35.0, 35.0]}))
    assert "| middle | 43.0 | -3.0 spare, battery up to 5.0 |" in out


def test_every_cut_in_parts_and_weight_is_read_in_order_with_its_grams():
    found = will_she_float.cuts(will_she_float.NOTES.read_text(encoding="utf-8"))
    assert [(low, high) for _, low, high in found] == [(1, 1), (7, 8), (3, 4), (9, 9)]
