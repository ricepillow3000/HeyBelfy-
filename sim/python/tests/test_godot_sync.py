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


def test_godot_room_has_the_mood_keys_and_you_marker():
    main = (GODOT / "main.gd").read_text(encoding="utf-8")
    scene = (GODOT / "main.tscn").read_text(encoding="utf-8")
    belfy = GD.read_text(encoding="utf-8")
    for key in ("KEY_H", "KEY_1", "KEY_2", "KEY_3", "KEY_0", "KEY_T"):
        assert key in main, f"main.gd should handle {key} (hello, vibes, skip a day)"
    assert "BelfyMood.target_for" in main, "pick where she goes with BelfyMood.target_for so caring always wins"
    assert "BelfySave.load_state" in main and "BelfySave.save_state" in main, "load her mood on start, save it on hello and quit"
    assert '[node name="You"' in scene, "add a You marker (your desk spot) to main.tscn"
    assert '[node name="Mood" type="Label" parent="HUD"' in scene, "add a Mood label to the HUD"
    help_text = re.search(r'^text = "([^"]*)"', scene.split('[node name="Help"', 1)[1], re.M).group(1)
    for key in ("H", "1", "2", "3", "0", "T"):
        assert re.search(rf"\b{key}:", help_text), f"the Help line should explain the {key} key"
    outside_step = re.sub(r"func step\(.*?(?=\nfunc |\Z)", "", belfy, flags=re.S)
    assert not re.search(r"\b(pos|vel)\s*[+\-*/]?=", outside_step), "SAFETY: only step() may move her, so the speed cap always holds"


def test_time_away_counts_even_when_godot_is_stopped():
    main = (GODOT / "main.gd").read_text(encoding="utf-8")
    ready = main.split("func _ready()", 1)[1].split("\nfunc ", 1)[0]
    assert "BelfySave.save_state" in ready, "save right after loading, so the Stop button can't lose the time away"
    assert "BelfyMood.turn_away" in main, "show each pout level with BelfyMood.turn_away"
