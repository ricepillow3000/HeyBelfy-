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


def _num(el, k, d=0.0):
    return float(el.get(k, d))


def _transform(el):
    """Return a function that maps a point through the element's own transform and its parents' (translate/rotate only)."""
    root = _svg()
    parents = {c: p for p in root.iter() for c in p}
    chain = []
    node = el
    while node is not None:
        if node.get("transform"):
            chain.append(node.get("transform"))
        node = parents.get(node)
    ops = []
    for tr in chain:
        for name, args in reversed(re.findall(r"(\w+)\(([^)]*)\)", tr)):
            ops.append((name, [float(a) for a in re.split(r"[\s,]+", args.strip())]))

    def apply(x, y):
        for name, a in ops:
            if name == "translate":
                x, y = x + a[0], y + (a[1] if len(a) > 1 else 0)
            elif name == "rotate":
                cx, cy = (a[1], a[2]) if len(a) == 3 else (0, 0)
                r = math.radians(a[0])
                dx, dy = x - cx, y - cy
                x, y = cx + dx * math.cos(r) - dy * math.sin(r), cy + dx * math.sin(r) + dy * math.cos(r)
        return x, y

    return apply


def _center(el):
    if el.tag == NS + "path":
        pts = _path_points(el)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return _transform(el)(_num(el, "cx"), _num(el, "cy"))


def _path_points(el, n=24):
    d = el.get("d")
    nums = [float(v) for v in re.findall(r"-?\d*\.?\d+", d)]
    cmds = re.findall(r"[MQ]", d)
    assert cmds[0] == "M" and set(cmds[1:]) == {"Q"}, "mouth must be M then Q curves"
    tf = _transform(el)
    x0, y0 = nums[0], nums[1]
    pts = [tf(x0, y0)]
    for i in range(2, len(nums), 4):
        cx, cy, x1, y1 = nums[i:i + 4]
        for k in range(1, n + 1):
            t = k / n
            x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
            y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
            pts.append(tf(x, y))
        x0, y0 = x1, y1
    return pts


def _face():
    seal = [g for g in _all("g") if g.get("class") == "peek"][0]
    eyes = [e for e in seal.iter(NS + "ellipse") if e.get("fill") == EYE_INK and _num(e, "rx") >= 10]
    nose = [e for e in seal.iter(NS + "ellipse") if e.get("fill") == EYE_INK and _num(e, "rx") < 10]
    cheeks = [e for e in seal.iter(NS + "ellipse") if e.get("fill") == CHEEK]
    mouth = [p for p in seal.iter(NS + "path") if p.get("stroke") == EYE_INK]
    assert len(eyes) == 2 and len(nose) == 1 and len(cheeks) == 2 and len(mouth) == 1
    (ax, ay), (bx, by) = sorted(_center(e) for e in eyes)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    L = math.hypot(bx - ax, by - ay)
    u = ((bx - ax) / L, (by - ay) / L)
    return seal, eyes, nose[0], cheeks, mouth[0], (mx, my), u


def _side(p, mid, u):
    return (p[0] - mid[0]) * u[0] + (p[1] - mid[1]) * u[1]


def test_nose_and_mouth_sit_on_the_middle_line_of_the_face():
    _, _, nose, _, mouth, mid, u = _face()
    off = {"nose": _side(_center(nose), mid, u), "mouth": _side(_center(mouth), mid, u)}
    bad = {k: round(v, 2) for k, v in off.items() if abs(v) > 0.5}
    assert not bad, f"looks eyeballed: these sit off the middle line between the eyes (units): {bad}. Place face parts in one face group, mirrored left and right."


def test_mouth_is_a_mirror_image_of_itself():
    _, _, _, _, mouth, mid, u = _face()
    pts = _path_points(mouth)
    v = (-u[1], u[0])
    local = [(_side(p, mid, u), (p[0] - mid[0]) * v[0] + (p[1] - mid[1]) * v[1]) for p in pts]
    worst = 0.0
    for x, y in local:
        worst = max(worst, min(math.hypot(-x - a, y - b) for a, b in local))
    assert worst <= 0.6, f"mouth's left and right halves differ by {worst:.2f} units. Draw one half and mirror it."


def test_cheeks_match_left_and_right():
    _, _, _, cheeks, _, mid, u = _face()
    a, b = sorted(_side(_center(c), mid, u) for c in cheeks)
    assert abs(a + b) <= 0.5, f"cheeks are not the same distance from the middle ({a:.2f} vs {b:.2f})"
    (x1, y1), (x2, y2) = sorted(_center(c) for c in cheeks)
    tilt = math.degrees(math.atan2(y2 - y1, x2 - x1)) - math.degrees(math.atan2(u[1], u[0]))
    assert abs(tilt) <= 1.0, f"cheek line is tilted {tilt:.1f} degrees off the eye line"


def _light():
    seal = [g for g in _all("g") if g.get("class") == "peek"][0]
    shadow = [g for g in seal.iter(NS + "g") if g.get("opacity") and "translate" in (g.get("transform") or "")][0]
    dx, dy = [float(v) for v in re.findall(r"-?\d*\.?\d+", shadow.get("transform"))[:2]]
    n = math.hypot(dx, dy)
    return (-dx / n, -dy / n)


def _toward_light(src, dst, light):
    vx, vy = dst[0] - src[0], dst[1] - src[1]
    n = math.hypot(vx, vy) or 1
    return (vx * light[0] + vy * light[1]) / n


def test_eye_sparkles_face_the_same_light_as_the_shadow():
    seal, eyes, _, cheeks, _, _, _ = _face()
    light = _light()
    whites = [c for c in seal.iter(NS + "circle") if c.get("fill") == "#FFFFFF"]
    bad = []
    for e in eyes:
        ec = _center(e)
        big = max((c for c in whites if math.dist(_center(c), ec) < 12), key=lambda c: _num(c, "r"))
        if _toward_light(ec, _center(big), light) < 0.7:
            bad.append(f"eye at {tuple(round(v) for v in ec)}")
    for ch in cheeks:
        cc = _center(ch)
        glint = min(whites, key=lambda c: math.dist(_center(c), cc))
        if _toward_light(cc, _center(glint), light) < 0.7:
            bad.append(f"cheek at {tuple(round(v) for v in cc)}")
    assert not bad, f"two lights at once: the shadow says light comes from {tuple(round(v, 2) for v in light)}, but these sparkles point another way: {bad}"


def test_fur_shine_faces_the_same_light():
    root = _svg()
    fur = [g for g in root.iter(NS + "radialGradient") if g.get("id", "").endswith("fur")][0]
    seal, *_ = _face()
    head = max(seal.iter(NS + "ellipse"), key=lambda e: _num(e, "rx"))
    hc = _center(head)
    shine = (_num(fur, "cx"), _num(fur, "cy"))
    assert _toward_light(hc, shine, _light()) >= 0.7, f"fur shine at {shine} is not on the lit side of the head"


def test_fin_does_not_just_touch_the_circle_edge():
    seal, *_ = _face()
    fin = [g for g in seal.iter(NS + "g") if g.get("class") == "fin"][0]
    e = fin.find(NS + "ellipse")
    tf = _transform(e)
    cx, cy, rx, ry = (_num(e, k) for k in ("cx", "cy", "rx", "ry"))
    far = max(math.dist(tf(cx + rx * math.cos(t / 90 * math.pi), cy + ry * math.sin(t / 90 * math.pi)), (100, 100)) for t in range(180))
    gap = 100 - far
    assert gap >= 4 or gap <= -4, f"fin comes within {gap:.1f} units of the edge: either keep it clearly inside or clearly cut off"


def test_face_still_reads_at_40_pixels():
    _, eyes, nose, _, _, _, _ = _face()
    px = 40 / 200
    tall = min(2 * _num(e, "ry") for e in eyes) * px
    a, b = (_center(e) for e in eyes)
    gap = (math.dist(a, b) - 2 * max(_num(e, "rx") for e in eyes)) * px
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
    colors = sorted(set(c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", LOGO.read_text())))
    near = [(a, b) for i, a in enumerate(colors) for b in colors[i + 1:] if math.dist(_lab(a), _lab(b)) < 5]
    assert not near, f"near-duplicate colors look accidental, pick one of each pair: {near}"


def test_every_size_uses_the_same_drawing():
    assert len(_all("svg")) == 1, "keep one logo drawing and scale it, never hand-copied sizes"


def test_no_blur_filter_anywhere():
    text = LOGO.read_text()
    assert "feGaussianBlur" not in text and "<filter" not in text and "filter=" not in text, "no blur or glow: John asked for flat, crisp shapes"


def test_every_gradient_is_used():
    text = LOGO.read_text()
    ids = [g.get("id") for tag in ("linearGradient", "radialGradient") for g in _all(tag)]
    unused = [i for i in ids if f"url(#{i})" not in text]
    assert not unused, f"these gradients are never painted, delete them: {unused}"


def test_the_blue_disc_has_no_shine_layers():
    root = _svg()
    disc = next(g for g in root.iter(NS + "g") if g.get("clip-path"))
    behind = list(disc)[:[c.get("class") for c in disc].index("peek")]
    grads = {g.get("id"): g for tag in ("linearGradient", "radialGradient") for g in _all(tag)}
    peri = _lab("#87A0FF")[0]
    bad = []
    for el in behind:
        if el.get("stroke"):
            bad.append(f"a rim line on {el.tag[len(NS):]}")
        fill = el.get("fill", "")
        if not fill.startswith("url(#"):
            continue
        for stop in grads[fill[5:-1]].iter(NS + "stop"):
            c = stop.get("stop-color").upper()
            r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
            if b < max(r, g) or _lab(c)[0] > peri:
                bad.append(f"{c} in {el.get('fill')}")
    assert not bad, f"the disc is plain blue, so no gloss, rim, mint or pale bounce light: {bad}"


def test_nothing_is_drawn_that_cannot_be_seen():
    far = [p.get("d")[:30] for p in _all("path") if any(abs(float(n)) > 220 for n in re.findall(r"-?\d+\.?\d*", p.get("d", "")))]
    assert not far, f"these paths reach far outside the picture, so the circle clips them away and they paint nothing visible: {far}"
