import pathlib
import re

import numpy as np

import belfy_env

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"
GD = GODOT / "belfy.gd"


def test_godot_belfy_uses_the_same_physics_numbers_as_python():
    consts = dict(re.findall(r"^const ([A-Z_]+) := ([0-9.]+)", GD.read_text(encoding="utf-8"), re.M))
    assert {"RADIUS", "MAX_SPEED", "THRUST", "DRAG", "TURN_RATE"} <= consts.keys(), "belfy.gd lost a physics const"
    for name, value in consts.items():
        if hasattr(belfy_env, name):
            assert float(value) == getattr(belfy_env, name), f"{name} is {value} in belfy.gd but {getattr(belfy_env, name)} in belfy_env.py; change both together"


def test_godot_mood_uses_the_same_numbers_as_python():
    import belfy_mood
    gd = (GODOT / "belfy_mood.gd").read_text(encoding="utf-8")
    consts = dict(re.findall(r"^const ([A-Z_]+) := ([0-9.]+)", gd, re.M))
    names = {"POUT_PER_DAY", "POUT_MAX", "FORGIVE_START", "FORGIVE_STEP", "FORGIVE_MAX", "CAME_BACK_DAYS"}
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


def test_godot_fixtures_are_fresh():
    import json

    import make_fixtures
    on_disk = json.loads((GODOT / "fixtures" / "obs_cases.json").read_text(encoding="utf-8"))
    assert make_fixtures.build() == on_disk, "the Godot fixture is stale: run `python make_fixtures.py` in sim/python and commit the new file"


def test_godot_obs_and_boxes_use_the_same_numbers_as_python():
    obs = dict(re.findall(r"^const ([A-Z_]+) := ([0-9.]+)", (GODOT / "belfy_obs.gd").read_text(encoding="utf-8"), re.M))
    main = dict(re.findall(r"^const ([A-Z_]+) := ([0-9.]+)", (GODOT / "main.gd").read_text(encoding="utf-8"), re.M))
    for name in ("ROOM", "MAX_SPEED", "FEELER_RANGE"):
        assert float(obs[name]) == getattr(belfy_env, name), f"{name} differs between belfy_obs.gd and belfy_env.py; change both together"
    for name in ("BOX_CLEARANCE", "GOAL_RADIUS", "GENTLE_SPEED"):
        assert float(main[name]) == getattr(belfy_env, name), f"{name} differs between main.gd and belfy_env.py; change both together"


def test_godot_fixture_has_the_boxes_and_the_awkward_headings():
    import json
    import math
    data = json.loads((GODOT / "fixtures" / "obs_cases.json").read_text(encoding="utf-8"))
    assert len(data["layout"]) == belfy_env.LEVEL2_BOXES
    assert len(data["cases"]) == 30 and all(len(c["obs"]) == belfy_env.LOOK["v1"] and len(c["obs_v2"]) == belfy_env.LOOK["v2"] for c in data["cases"])
    for target in (0.0, math.pi / 2, -math.pi / 2, math.pi):
        assert any(abs(c["heading"] - target) < 0.2 for c in data["cases"]), f"no case near heading {target:.2f}: a flipped axis could slip by"
    v2 = [c for c in data["cases"] + [c for r in data["rooms"] for c in r["cases"]] if c["obs_v2"][4:7] == [0.0, 0.0, 1.0]]
    assert len(v2) >= 5 and sum(c["memory"]["pos"] is not None for c in v2) >= 3, "some v2 cases need the nest hidden by a box, with and without a memory of it"
    beyond, behind, in_the_way, no_memory = data["los"]
    seen = [np.cos(0.4), -np.sin(0.4), 0.5]
    assert np.allclose(beyond["obs_v2"][4:7], seen, atol=1e-5) and np.allclose(behind["obs_v2"][4:7], seen, atol=1e-5), "a box beyond the nest or behind her hides nothing"
    assert in_the_way["obs_v2"][4:7] == [0.0, 0.0, 1.0] and in_the_way["obs_v2"][25:28] != [0.0, 0.0, 1.0] and no_memory["obs_v2"][25:28] == [0.0, 0.0, 1.0]
    assert all(r["touched"] for r in data["rollouts"]), "every rollout should reach a box, or the push-out is never tested"
    for r in data["rollouts"]:
        start = np.array(r["start"]["pos"])
        assert all(belfy_env.BlankRoomEnv._gap(np.array(b), start) >= belfy_env.RADIUS for b in data["layout"]), f"rollout {r['name']} starts inside a box"
    assert any(r["reverts"] > 0 for r in data["rollouts"]), "no rollout fires the squeeze revert (pos = prev), so a broken revert would pass"
    env = belfy_env.BlankRoomEnv()
    seen = 0
    for c in data["cases"]:  # a feeler that sees a box reads shorter than the same feeler with the boxes taken away
        env.pos, env.heading, env.vel, env.goal = np.array(c["pos"]), c["heading"], np.array(c["vel"]), np.array(c["goal"])
        env.boxes = np.zeros((0, 4))
        seen += bool((env._obs()[13:] > np.array(c["obs"][13:]) + 1e-6).any())
    assert seen >= 5, "at least 5 cases should have a feeler touching a box"


def test_godot_room_has_the_brain_key_and_steps_at_the_python_rate():
    main = (GODOT / "main.gd").read_text(encoding="utf-8")
    scene = (GODOT / "main.tscn").read_text(encoding="utf-8")
    assert "KEY_B" in main and "BelfyObs.compute" in main and ".pick(" in main, "main.gd should toggle the brain with B and feed it BelfyObs.compute"
    assert float(re.search(r"^const BRAIN_DT := ([0-9.]+)", main, re.M).group(1)) == belfy_env.DT, "the brain must pick a move every belfy_env.DT seconds, like in training"
    assert "Engine.physics_ticks_per_second" in main and "get_ticks" not in main, "count physics frames for the brain's rhythm, never a wall clock"
    assert "brain: " in main, "show brain: on/off in the HUD"
    assert re.search(r"\bB:", scene.split('[node name="Help"', 1)[1].split("[node", 1)[0]), "the Help line should explain the B key"


def test_the_brain_demo_gives_her_the_same_trip_cap_as_python():
    env = belfy_env.BlankRoomEnv()
    env.reset(seed=0)
    demo = (GODOT / "demo.gd").read_text(encoding="utf-8")
    assert int(re.search(r"^const MAX_BRAIN_STEPS := (\d+)", demo, re.M).group(1)) == env.max_steps, "demo.gd's step limit must match the 4 x 4 m trip cap in belfy_env.py"


def test_the_readme_quotes_her_speed_limit_and_v2_look_size():
    text = (GODOT.parent / "README.md").read_text(encoding="utf-8")
    assert float(re.search(r"speed limit \(([0-9.]+) meters per second\)", text).group(1)) == belfy_env.MAX_SPEED
    assert int(re.search(r"or ([0-9]+) with the v2 senses", text).group(1)) == belfy_env.LOOK["v2"]


def test_godot_fixture_and_obs_carry_the_bump_slot():
    import json
    data = json.loads((GODOT / "fixtures" / "obs_cases.json").read_text(encoding="utf-8"))
    bumps = [c["obs_v2"][15] for c in data["cases"] if c.get("bump") == 1.0]
    assert bumps and set(bumps) == {1.0}, "some v2 fixture cases need bump 1.0, and their slot 15 must read 1.0"
    assert all(c["obs_v2"][15] == 0.0 for c in data["cases"] if not c.get("bump")), "cases without a bump read 0.0 in slot 15"
    assert "bump" in (GODOT / "belfy_obs.gd").read_text(encoding="utf-8"), "belfy_obs.gd must take the bump flag and write it to slot 15"


def test_godot_fixture_carries_the_bump_threshold_from_python():
    import json
    data = json.loads((GODOT / "fixtures" / "obs_cases.json").read_text(encoding="utf-8"))
    assert data["bump_min_speed_change"] == belfy_env.BUMP_MIN_SPEED_CHANGE, "the fixture and belfy_env.py disagree on the bump threshold: run make_fixtures.py"
    assert "normal" in data["bump_rule"] and "tried to move" in data["bump_rule"], "the fixture should say in words what the threshold measures"
    assert "index" in data["bump_contacts"] and "left" in data["bump_contacts"], "the fixture should say how a contact is named"
