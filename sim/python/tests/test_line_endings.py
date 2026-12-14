import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[3]


def test_godot_files_keep_mac_line_endings_on_windows():
    out = subprocess.run(["git", "check-attr", "eol", "--", "sim/godot/main.tscn", "sim/godot/main.gd"],
                         cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout
    assert out.count("eol: lf") == 2, (
        "Windows turns the HUD's line breaks into two, so the help text covers the mood line: "
        "keep 'sim/godot/** text eol=lf' in .gitattributes")


def test_godot_pictures_and_models_are_never_treated_as_text():
    files = [str(p.relative_to(ROOT)) for p in (ROOT / "sim" / "godot").rglob("*") if p.suffix in (".jpg", ".png", ".glb")]
    out = subprocess.run(["git", "check-attr", "binary", "--", *files],
                         cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout
    assert files and out.count("binary: set") == len(files), (
        "git would rewrite line endings inside these pictures and break them: mark each type binary in .gitattributes\n" + out)
