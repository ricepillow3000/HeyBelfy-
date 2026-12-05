import math
import pathlib
import re

DOC = (pathlib.Path(__file__).resolve().parents[1] / "reality-check.md").read_text(encoding="utf-8")
LIFT_G_PER_L = 1.204 - 0.1664


def _surface_m2(a, b, c):
    p = 1.6075
    return 4 * math.pi * (((a * b) ** p + (a * c) ** p + (b * c) ** p) / 3) ** (1 / p)


def test_every_lift_row_matches_the_physics():
    rows = re.findall(r"\| (\d+) x (\d+) x (\d+) cm[^|]*\| (\d+) L \| (\d+) g \| about (\d+) g \| \*\*about (\d+) g\*\* \|", DOC)
    assert len(rows) == 4, "the lift table lost a row; keep all four body sizes"
    for L, W, H, liters, lift, skin, left in rows:
        a, b, c = int(L) / 200, int(W) / 200, int(H) / 200
        v = 4 / 3 * math.pi * a * b * c * 1000
        s = _surface_m2(a, b, c) * 40
        assert int(liters) == round(v), f"{L} cm body: helium should be {round(v)} L"
        assert int(lift) == round(v * LIFT_G_PER_L), f"{L} cm body: lift should be {round(v * LIFT_G_PER_L)} g"
        assert int(skin) == round(s), f"{L} cm body: foil skin should be about {round(s)} g"
        assert int(left) == round(v * LIFT_G_PER_L - s), f"{L} cm body: parts budget should be {round(v * LIFT_G_PER_L - s)} g"


def test_latex_claim_matches_the_physics():
    latex_g_m2 = 0.0002 * 950 * 1000
    skin_90cm = _surface_m2(0.45, 0.275, 0.275) * latex_g_m2
    assert "190 g/m²" in DOC and round(latex_g_m2) == 190
    assert "about 260 g" in DOC and abs(skin_90cm - 260) < 10, f"latex skin on 90 cm body is {skin_90cm:.0f} g"
