import pathlib
import re

import belfy_env

GD = pathlib.Path(__file__).resolve().parents[2] / "godot" / "belfy.gd"


def test_godot_belfy_uses_the_same_physics_numbers_as_python():
    consts = dict(re.findall(r"^const ([A-Z_]+) := ([0-9.]+)", GD.read_text(encoding="utf-8"), re.M))
    assert {"ROOM", "RADIUS", "MAX_SPEED", "THRUST", "DRAG", "TURN_RATE"} <= consts.keys(), "belfy.gd lost a physics const"
    for name, value in consts.items():
        if hasattr(belfy_env, name):
            assert float(value) == getattr(belfy_env, name), f"{name} is {value} in belfy.gd but {getattr(belfy_env, name)} in belfy_env.py; change both together"
