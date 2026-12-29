import math
import pathlib
import re

HARDWARE = pathlib.Path(__file__).resolve().parents[2] / "hardware" / "prototype-1"
PAGES = {p.name: p.read_text(encoding="utf-8") for p in sorted(HARDWARE.glob("*.md"))}
BUY, WIRING = PAGES["shopping-list.md"], PAGES["wiring.md"]


def _lines_with(words):
    return [f"{name}: {line}" for name, page in PAGES.items() for line in page.splitlines() if re.search(words, line, re.I)]


def _lift_g(helium, foil_g_m2):
    flat = 36 * 0.0254 / 2
    return 1.02 * helium * 2745.8 * (flat / 1.3110) ** 3 - 2 * math.pi * flat ** 2 * foil_g_m2


def test_a_store_fills_her_not_a_throwaway_tank():
    assert not re.search(r"^ *([-*+] |\d+\. |\|).*helium tank", BUY, re.I | re.M), "a party tank can be 80 percent helium, and then she can't lift her own parts"
    assert "what percent helium" in BUY, "tell John to ask the store what percent helium it uses"
    for helium in (1, 0.95, 0.8):
        lift = f"{_lift_g(helium, 40):.0f} to {_lift_g(helium, 35):.0f} g"
        assert lift in BUY, f"at {helium:.0%} helium the lift should be {lift}"


def test_motor_wire_colors_match_the_real_motor():
    assert not _lines_with(r"yellow ?(/|or) ?white"), "the FS0307 has brown, red and orange wires"
    assert re.search(r"orange\W+is signal\W+red\W+is 5 V\W+brown\W+is ground", WIRING, re.I), "swapped red and brown puts 5 V on a motor backward"
    assert "5 V OUT --> red wire" in WIRING, "red goes to 5 V in the drawing too"
    assert not _lines_with(r"\bred\b[^,.|]*\b(GND|ground)\b|\bbrown\b[^,.|]*(\bOUT\b|\b5 V\b)"), "red goes to 5 V and brown to ground"


def test_parts_go_below_the_seam():
    assert not _lines_with(r"along the middle seam"), "on the seam she can flip over: MJ's drawing says 5 cm below it"
    assert "5 cm below the seam" in WIRING


def test_the_battery_is_unplugged_before_anything_touches_the_foil():
    assert not _lines_with(r"switch off\W+then tape"), "switch OFF leaves the battery wire live up to the switch: say unplug the battery"
