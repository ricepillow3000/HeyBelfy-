import pathlib

README = pathlib.Path(__file__).resolve().parents[2] / "sim" / "README.md"


def test_godot_import_runs_before_the_headless_tests():
    lines = README.read_text(encoding="utf-8").splitlines()
    imports = [i for i, line in enumerate(lines) if "--import" in line]
    tests = [i for i, line in enumerate(lines) if "-s res://tests/" in line]
    assert tests, "sim/README.md lost its Godot test commands"
    assert imports and imports[0] < tests[0], (
        "sim/README.md must run `& $g --headless --path sim/godot --import` before the first "
        "-s res://tests/ line: a fresh copy has no .godot folder, so Godot can't see class names like BelfySave"
    )
