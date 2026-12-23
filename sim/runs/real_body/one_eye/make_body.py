"""A copy of body.json for one 36 inch round balloon (balloon.py 36 1 side_by_side), with her left sensor fitted or not.
Run: python make_body.py out.json true|false"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import balloon

raw = json.loads((HERE.parent / "body.json").read_text(encoding="utf-8"))
values = {**balloon.numbers(36, 1, "side_by_side"), "balloon_diameter_in": 36, "balloon_count": 1, "balloon_layout": "side_by_side",
          "left_present": {"true": True, "false": False}[sys.argv[2]]}
for key, value in values.items():
    raw[key]["value"] = value
pathlib.Path(sys.argv[1]).write_text(json.dumps(raw, indent=1) + "\n", encoding="utf-8", newline="\n")
