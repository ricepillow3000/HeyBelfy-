import pathlib
import re

BRAND_TESTS = pathlib.Path(__file__).resolve().parents[2] / "brand" / "tests"


def test_every_module_level_helper_is_used():
    dead = []
    for path in sorted(BRAND_TESTS.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        for name in re.findall(r"^def (_\w+)", text, re.M):
            if len(re.findall(rf"\b{name}\b", text)) == 1:
                dead.append(f"{path.name}: delete {name}, nothing uses it")
    assert dead == []
