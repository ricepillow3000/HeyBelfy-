import pathlib
import re

import belfy_env

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"
GD = GODOT / "belfy.gd"


def test_godot_belfy_uses_the_same_physics_numbers_as_python():
    consts = dict(re.findall(r"^const ([A-Z_]+) := ([0-9.]+)", GD.read_text(encoding="utf-8"), re.M))
    assert {"RADIUS", "MAX_SPEED", "THRUST", "DRAG", "TURN_RATE"} <= consts.keys(), "belfy.gd lost a physics const"
    for name, value in consts.items():
        if hasattr(belfy_env, name):
            assert float(value) == getattr(belfy_env, name), f"{name} is {value} in belfy.gd but {getattr(belfy_env, name)} in belfy_env.py; change both together"


def test_godot_room_starts_the_same_size_as_python():
    m = re.search(r"var room_size := ([0-9.]+)", (GODOT / "main.gd").read_text(encoding="utf-8"))
    assert m and float(m.group(1)) == belfy_env.ROOM, "the Room Size slider should start at belfy_env.ROOM"


def test_godot_mood_uses_the_same_numbers_as_python():
    import belfy_mood
    gd = (GODOT / "belfy_mood.gd").read_text(encoding="utf-8")
    consts = dict(re.findall(r"^const ([A-Z_]+) := ([0-9.]+)", gd, re.M))
    names = {"POUT_PER_DAY", "POUT_MAX", "FORGIVE_START", "FORGIVE_STEP", "FORGIVE_MAX"}
    assert names <= consts.keys(), "belfy_mood.gd lost a mood const"
    for name in names:
        assert float(consts[name]) == getattr(belfy_mood, name), f"{name} differs between belfy_mood.gd and belfy_mood.py; change both together"
