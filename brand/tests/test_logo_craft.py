import functools
import math
import pathlib
import re
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOGO = ROOT / "brand" / "belfy-logo.svg"
NS = "{http://www.w3.org/2000/svg}"
EYE_INK = "#141C33"
CHEEK = "#FF9DB8"


@functools.cache
def _svg():
    return ET.parse(LOGO).getroot()


def _all(tag):
    return list(_svg().iter(NS + tag))


def _box(el):
    d = el.get("d")
    assert set(re.findall(r"[A-Za-z]", d)) <= {"M", "Q", "Z"}, "the box below reads plain x y pairs, so the drawing keeps to M, Q and Z"
    nums = [float(v) for v in re.findall(r"-?\d+\.?\d*", d)]
    return min(nums[::2]), min(nums[1::2]), max(nums[::2]), max(nums[1::2])


def _center(el):
    left, top, right, bottom = _box(el)
    return (left + right) / 2, (top + bottom) / 2


def _face():
    def parts(name, fill):
        return sorted((p for p in _all("path") if p.get("class") == name and p.get("fill") == fill), key=lambda p: _center(p)[0])

    eyes, cheeks, mouth = parts("eye", EYE_INK), parts("cheek", CHEEK), parts("mouth", EYE_INK)
    assert (len(eyes), len(cheeks), len(mouth)) == (2, 2, 1), "she has two eyes, two pink cheeks and one mouth"
    return eyes, cheeks, mouth[0]


def test_her_face_is_all_there_and_in_the_right_places():
    eyes, cheeks, mouth = _face()
    (left, left_y), (right, right_y) = (_center(e) for e in eyes)
    x, y = _center(mouth)
    assert left < x < right and y > max(left_y, right_y), "her mouth sits under her eyes, between them"
    assert _center(cheeks[0])[0] < x < _center(cheeks[1])[0], "one cheek on each side of her mouth"
    for eye, cheek in zip(eyes, cheeks):
        assert _center(cheek)[1] > _center(eye)[1], "each cheek sits lower than its eye"


def test_face_still_reads_at_40_pixels():
    eyes, _, _ = _face()
    px = 40 / float(_svg().get("viewBox").split()[2])
    boxes = [_box(e) for e in eyes]
    tall = min(bottom - top for _, top, _, bottom in boxes) * px
    gap = (boxes[1][0] - boxes[0][2]) * px
    assert tall >= 4, f"eyes are only {tall:.1f}px tall at 40px"
    assert gap >= 2, f"eyes almost merge at 40px (gap {gap:.1f}px)"


def _lab(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    X = (0.4124 * lin[0] + 0.3576 * lin[1] + 0.1805 * lin[2]) / 0.95047
    Y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    Z = (0.0193 * lin[0] + 0.1192 * lin[1] + 0.9505 * lin[2]) / 1.08883
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in (X, Y, Z)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def test_no_two_colors_are_almost_the_same():
    colors = sorted({c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", LOGO.read_text())})
    near = [(a, b) for i, a in enumerate(colors) for b in colors[i + 1:] if math.dist(_lab(a), _lab(b)) < 5]
    assert not near, f"near-duplicate colors look accidental, pick one of each pair: {near}"


def test_every_size_uses_the_same_drawing():
    assert len(_all("svg")) == 1, "keep one logo drawing and scale it, never hand-copied sizes"


def test_no_blur_filter_anywhere():
    text = LOGO.read_text()
    assert "feGaussianBlur" not in text and "<filter" not in text and "filter=" not in text, "no blur or glow: John asked for flat, crisp shapes"


def test_every_colour_is_flat():
    assert "Gradient" not in LOGO.read_text(), "solid colour inside his lines: no gloss, rim or shine"


def test_everything_defined_is_used():
    text = LOGO.read_text()
    unused = [i for i in re.findall(r'\sid="([^"]+)"', text) if f"url(#{i})" not in text]
    assert not unused, f"nothing on the drawing uses these, delete them: {unused}"


def test_nothing_is_drawn_outside_the_picture():
    x, y, w, h = (float(v) for v in _svg().get("viewBox").split())
    far = [p.get("class") or p.get("fill") for p in _all("path") if not (x <= _box(p)[0] and y <= _box(p)[1] and _box(p)[2] <= x + w and _box(p)[3] <= y + h)]
    assert not far, f"these reach outside the picture, so they get cut off or paint nothing visible: {far}"


def test_every_logo_file_is_johns_drawing():
    drawn = set(re.findall(r' d="([^"]+)"', LOGO.read_text()))
    files = sorted((ROOT / "brand").glob("belfy-logo*.svg"))
    assert [f.name for f in files] == ["belfy-logo-lavender-clear.svg", "belfy-logo-lavender.svg", "belfy-logo.svg"]
    for f in files:
        text = f.read_text()
        assert set(re.findall(r' d="([^"]+)"', text)) == drawn, f"{f.name} is not his drawing"
        assert "Gradient" not in text and "stroke" not in text, f"{f.name} still has the old glass"
