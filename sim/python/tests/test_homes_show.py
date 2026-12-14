import json
import pathlib

import pytest

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"
HOME_FILES = [p for p in (GODOT / "tests/homes_sample.json", GODOT / "fixtures/homes.json") if p.exists()]
HOME_KEYS = {"seed", "level", "size", "walls", "furniture", "decor", "start", "nest"}


def test_main_handles_the_home_arg_and_decor_builds_homes():
    main = (GODOT / "main.gd").read_text(encoding="utf-8")
    assert '"--home="' in main and "func show_home(" in main and "func homes(" in main, "main.gd must parse --home=SEED:LEVEL and have show_home and homes (HB-117)"
    build_room = main.split("func _build_room()", 1)[1].split("\nfunc ", 1)[0]
    assert "$Decor.build(s, belfy.boxes, home)" in build_room, "dress a home from the same belfy.boxes she bumps into, so furniture can't drift from physics (HB-117)"
    assert '"home"' in (GODOT / "demo.gd").read_text(encoding="utf-8"), "demo.gd needs a home demo to take pictures (HB-117)"
    home_lines = [ln for ln in main.splitlines() if "home" in ln.lower()]
    assert home_lines and not any("#" in ln for ln in home_lines), "main.gd: no code comments on the home lines (John 2026-12-14)"
    for path in ("tests/test_homes.gd", "decor.gd"):
        assert "#" not in (GODOT / path).read_text(encoding="utf-8"), f"{path}: no code comments (John 2026-12-14)"


@pytest.mark.parametrize("path", HOME_FILES, ids=lambda p: p.name)
def test_every_home_has_the_keys_godot_reads(path):
    decor = (GODOT / "decor.gd").read_text(encoding="utf-8")
    homes = json.loads(path.read_text(encoding="utf-8"))["homes"]
    assert homes, f"{path.name} has no homes"
    for home in homes:
        assert HOME_KEYS <= home.keys(), f"{path.name}: a home is missing {HOME_KEYS - home.keys()}"
        for f in home["furniture"]:
            assert {"type", "rect", "wall"} <= f.keys() and f["wall"] in ("N", "E", "S", "W"), f"{path.name}: bad furniture {f}"
            assert f'"{f["type"]}"' in decor, f"decor.gd has no look for furniture type {f['type']}"
        for d in home["decor"]:
            assert f'"{d["type"]}"' in decor, f"decor.gd has no look for decor type {d['type']}"
            assert ("on" in d) or ("rect" in d) or ("at" in d and "wall" in d), f"{path.name}: decor {d} says nowhere where it goes"
