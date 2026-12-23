"""Writes body36.json: today's body.json with one 36 inch round balloon, numbers from balloon.py 36 1 side_by_side (HB-395, until HB-393 lands)."""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import balloon

raw = json.loads((HERE.parent / "body.json").read_text(encoding="utf-8"))
note = "balloon.py 36 1 side_by_side (HB-395 copy, until HB-393 switches body.json to one 36 inch balloon)"
raw["balloon_diameter_in"] = {"value": 36, "unit": "inch", "status": "GUESS", "source": "John's shopping list: 36 inch round balloons (HB-393)"}
raw["balloon_count"] = {"value": 1, "unit": "balloons", "status": "GUESS", "source": "John's shopping list: one 36 inch round balloon (HB-393)"}
for key, value in balloon.numbers(36, 1, "side_by_side").items():
    raw[key] = {**raw[key], "value": value, "status": "GUESS", "source": note}
(HERE / "body36.json").write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8", newline="\n")
