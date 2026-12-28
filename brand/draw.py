import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np

SRC, SMALL, SONG, PLAY, DAYS, FOOT, CLOCK, OUT = sys.argv[1:9]
INK, WHITE, BLUE, PINK, PERI = "#141C33", "#FFFFFF", "#6086F2", "#FF9DB8", "#A9B4EE"
UP = 4
photo, small, song, play, days, foot, clock = (cv2.imread(p) for p in (SRC, SMALL, SONG, PLAY, DAYS, FOOT, CLOCK))


def cut(x0, y0, x1, y1, page=photo):
    part = page[y0:y1, x0:x1]
    return cv2.resize(part, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)


def inked(part, light=165):
    return (part.max(2) < light).astype(np.uint8)


def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def path(mask, soft=3, slack=3, least=90):
    m = cv2.GaussianBlur(mask.astype(np.float32) * 255, (0, 0), soft)
    m = (m > 127).astype(np.uint8)
    rings, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for ring in rings:
        if cv2.contourArea(ring) < least:
            continue
        pts = cv2.approxPolyDP(ring, slack, True)[:, 0, :].astype(float) / UP
        if len(pts) < 3:
            continue
        mid = (pts + np.roll(pts, -1, 0)) / 2
        d.append(f"M{xy(mid[-1])}" + "".join(f"Q{xy(p)} {xy(q)}" for p, q in zip(pts, mid)) + "Z")
    return "".join(d)


def xy(p):
    return " ".join((f"{v:.1f}").rstrip("0").rstrip(".") for v in p)


def filled(mask, gap):
    shut = cv2.morphologyEx(np.pad(mask, 80), cv2.MORPH_CLOSE, disc(gap))
    rings, _ = cv2.findContours(shut, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(shut)
    cv2.drawContours(out, [max(rings, key=cv2.contourArea)], -1, 1, -1)
    return out[80:-80, 80:-80]


def svg(name, box, body, more=""):
    text = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="{}"{}>{}</svg>\n'.format(" ".join(map(str, box)), more, body)
    Path(OUT, name).write_text(text, encoding="utf-8", newline="\n")
    print(name, len(text))


def shape(d, fill, more=""):
    return f'<path fill="{fill}" fill-rule="evenodd"{more} d="{d}"/>'


def button(name, box, tint, page=photo, pen=2, gap=14, soft=2.6, back=0):
    part = cut(*box, page)
    ink = inked(part)
    _n, tags, _stats, _ = cv2.connectedComponentsWithStats(cv2.dilate(ink, disc(3)))
    whole = filled(ink * (tags != tags[-1].max()) if tags[-1].max() else ink, gap)
    ink = cv2.dilate(ink & cv2.dilate(whole, disc(12)), disc(pen))
    w, h = box[2] - box[0], box[3] - box[1]
    svg(name, (0, 0, w, h), shape(path(cv2.erode(whole, disc(back)), 6, 5), tint) + shape(path(ink, soft, 2.6), INK))


def curve(pts, n=26):
    pts = [np.array(p, float) for p in pts]
    pts = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        a, b, c, d = pts[i - 1 : i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(out + [pts[-2]])


def fat(strokes, size, rng):
    w, h = size
    m = np.zeros((h * UP, w * UP), np.uint8)
    for pts, r0, r1 in strokes:
        line = curve(pts)
        for i, p in enumerate(line):
            r = r0 + (r1 - r0) * i / len(line) + 1.6 * math.sin(i / 7 + rng.random() * 0.4)
            cv2.circle(m, tuple(int(v * UP) for v in p), int(r * UP), 1, -1)
    return m


def penned(m, rng, thick):
    rings, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(m)
    for ring in rings:
        if cv2.contourArea(ring) < 200:
            continue
        pts = ring[:, 0, :].astype(float)
        k = [rng.uniform(0, 6.28) for _ in range(4)]
        for i in range(0, len(pts), 3):
            s = i / UP
            x = pts[i][0] + UP * (1.1 * math.sin(s / 19 + k[0]) + 0.7 * math.sin(s / 7 + k[1]))
            y = pts[i][1] + UP * (1.1 * math.sin(s / 23 + k[2]) + 0.7 * math.sin(s / 9 + k[3]))
            r = thick * UP * (1 + 0.16 * math.sin(s / 31 + k[1]) + rng.uniform(-0.07, 0.07))
            cv2.circle(out, (int(x), int(y)), int(r), 1, -1)
    return out


def word():
    rng = random.Random(27)
    pen, W, H, base, gap = 6.2, 1140, 360, 268, 6
    hpart = cut(12, 352, 178, 610)
    hink = inked(hpart)
    hfill = filled(hink, 10)
    hink = cv2.dilate(hink, disc(int(pen * UP / 2)))
    e1 = [([(44, 178), (92, 172), (128, 160), (122, 122), (84, 108), (46, 128), (34, 178), (52, 222), (92, 236), (128, 220)], 24, 23)]
    e2 = [([(42, 184), (88, 182), (126, 172), (126, 134), (92, 110), (52, 124), (32, 170), (44, 216), (84, 238), (124, 226)], 23, 24)]
    y1 = [([(34, 112), (48, 158), (76, 196)], 24, 23), ([(128, 108), (106, 170), (76, 238), (42, 302)], 24, 23)]
    y2 = [([(32, 116), (54, 164), (80, 200)], 23, 24), ([(124, 112), (108, 172), (86, 236), (62, 298)], 23, 25)]
    b = [([(36, 34), (34, 120), (38, 236)], 26, 25), ([(44, 150), (78, 116), (122, 130), (134, 178), (112, 226), (72, 238), (42, 226)], 23, 23)]
    l = [([(36, 32), (32, 120), (36, 238)], 25, 26)]
    f = [([(112, 44), (72, 36), (50, 72), (50, 150), (44, 240)], 22, 25), ([(28, 134), (64, 130), (104, 132)], 18, 18)]
    letters = [(hfill, hink, 166, 258)] + [
        (None, s, wd, 340) for s, wd in [(e1, 160), (y1, 158), (b, 166), (e2, 160), (l, 72), (f, 136), (y2, 156)]
    ]
    inkm, fillm = np.zeros((H * UP, W * UP), np.uint8), np.zeros((H * UP, W * UP), np.uint8)
    glints = np.zeros_like(fillm)
    x = 10
    drops = [0, 4, -3, 2, 6, -2, 3, 0]
    for (fl, ik, wd, ht), drop in zip(letters, drops):
        if fl is None:
            fl = fat(ik, (wd, ht), rng)
            ik = penned(fl, rng, pen / 1.15)
            y = base - 262 + drop
        else:
            y = base - 246 + drop
        xs = np.nonzero(fl.any(0))[0]
        lead = int(xs[0] / UP)
        X, Y = int((x - lead) * UP), int(y * UP)
        hh, ww = fl.shape
        y0, x0 = max(0, -Y), max(0, -X)
        slot = (slice(max(0, Y), min(H * UP, Y + hh)), slice(max(0, X), min(W * UP, X + ww)))
        sub = (slice(y0, y0 + slot[0].stop - slot[0].start), slice(x0, x0 + slot[1].stop - slot[1].start))
        over = fl[sub].astype(bool)
        inkm[slot][over] = 0
        fillm[slot] |= fl[sub]
        inkm[slot] |= ik[sub]
        ring = cv2.subtract(cv2.erode(fl, disc(int(7 * UP))), cv2.erode(fl, disc(int(13 * UP))))
        yy, xx = np.mgrid[0:hh, 0:ww]
        left = xx < (xs[0] + (12 + 14) * UP)
        rows = np.nonzero(fl.any(1))[0]
        mid = (yy > rows[0] + (rows[-1] - rows[0]) * 0.12) & (yy < rows[0] + (rows[-1] - rows[0]) * 0.42)
        glints[slot] |= (ring * left * mid)[sub].astype(np.uint8)
        x += (xs[-1] - xs[0]) / UP + gap
    W2 = int(x + 14)
    inkm, fillm, glints = (m[:, : W2 * UP] for m in (inkm, fillm, glints))
    glints = cv2.dilate(glints, disc(9)) & fillm
    body = shape(path(cv2.erode(fillm, disc(4)), 6, 5), BLUE) + shape(path(glints, 6, 4), PINK) + shape(path(inkm, 5, 4), INK)
    rows = np.nonzero(inkm.any(1))[0]
    y0, y1 = rows[0] // UP - 2, rows[-1] // UP + 2
    svg("wordmark.svg", (-2, y0, W2 + 4, y1 - y0), body)


def moved(m, src, dst, across, along, lean, turn=0):
    t, u = math.radians(lean), math.radians(turn)
    spin = lambda q: np.array([[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]])
    a = spin(t + u) @ np.diag([across, along]) @ spin(-t)
    shift = np.array(dst, float) * UP - a @ (np.array(src, float) * UP)
    big = cv2.warpAffine(m.astype(np.float32), np.hstack([a, shift[:, None]]), m.shape[::-1], flags=cv2.INTER_LINEAR)
    return (big > 0.5).astype(np.uint8)


def middle(m):
    y, x = np.nonzero(m)
    return x.mean() / UP, y.mean() / UP


def puffed(m, at, push, reach):
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    pull = np.exp(-((xx / UP - at[0]) ** 2 + (yy / UP - at[1]) ** 2) / (2 * reach**2))
    return cv2.remap(m, xx - push[0] * UP * pull, yy - push[1] * UP * pull, cv2.INTER_NEAREST)


def blob(size, at, rx, ry, lean, seed):
    h, w = size
    k = random.Random(seed)
    a, b, c = (k.uniform(0, 6.28) for _ in range(3))
    t = np.linspace(0, 2 * math.pi, 90, endpoint=False)
    r = 1 + 0.05 * np.sin(2 * t + a) + 0.035 * np.sin(3 * t + b) + 0.015 * np.sin(7 * t + c)
    q = math.radians(lean)
    x, y = rx * r * np.cos(t), ry * r * np.sin(t)
    pts = np.stack([at[0] + x * math.cos(q) - y * math.sin(q), at[1] + x * math.sin(q) + y * math.cos(q)], 1)
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.int32(pts * UP)], 1)
    return m


def deep(m):
    return cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)


def eye(m, dst, grow, lean, seed, size=1):
    whole = filled(m, 40)
    whole = moved(whole, middle(whole), dst, *grow, lean)
    egg = blob(m.shape, dst, 32.5 * size, 46 * size, lean, seed)
    rough = cv2.GaussianBlur(np.random.default_rng(seed).normal(size=m.shape).astype(np.float32), (0, 0), 3.2 * UP * size)
    whole = (0.45 * deep(whole) + 0.55 * deep(egg) + rough / rough.std() * 0.8 * UP * size > 0).astype(np.uint8)
    x, y = dst
    big = blob(m.shape, (x + 9 * size, y - 22 * size), 13 * size, 15 * size, 25, seed)
    return whole & (1 - big) & (1 - blob(m.shape, (x - 3 * size, y + 20 * size), 5.5 * size, 7.5 * size, 30, seed + 1))


def seal():
    x0, y0, x1, y1 = 950, 206, 1542, 726
    part = cut(x0, y0, x1, y1)
    h, w = part.shape[:2]
    ink = inked(part)

    def zone(a, b, c, d):
        m = np.zeros((h, w), np.uint8)
        m[(b - y0) * UP : (d - y0) * UP, (a - x0) * UP : (c - x0) * UP] = 1
        return m

    n, tags, stats, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(ink, cv2.MORPH_CLOSE, disc(3)))

    def piece(cx, cy):
        near = tags[(cy - y0) * UP - 20 : (cy - y0) * UP + 20, (cx - x0) * UP - 20 : (cx - x0) * UP + 20]
        ids = near[near > 0]
        return ink * (tags == np.bincount(ids).argmax())

    eyeL, eyeR, nose, mouth = piece(1050, 470), piece(1238, 510), piece(1140, 503), piece(1088, 545)
    face = eyeL | eyeR | nose | mouth
    rest = ink & (1 - face)
    for i in range(1, n):
        a, b, ww, hh, _area = stats[i]
        if a / UP + x0 < 1032 and (b + hh) / UP + y0 < 372 and (a + ww) / UP + x0 < 1034:
            rest[tags == i] = 0
    round_ = filled(rest, 40)
    pinks = ((part[:, :, 2].astype(int) - part[:, :, 1]) > 70).astype(np.uint8)
    cheekL, cheekR = pinks * zone(960, 495, 1082, 570), pinks * zone(1165, 530, 1300, 602)
    far = cv2.distanceTransform(round_, cv2.DIST_L2, 5)
    rim = (far < 9.5 * UP).astype(np.uint8)
    rim |= zone(1090, 206, 1240, 262)
    bub = rest & rim
    body = rest & (1 - rim)
    walls = cv2.morphologyEx(body | bub, cv2.MORPH_CLOSE, disc(26))
    _, rooms = cv2.connectedComponents(round_ & (1 - walls))
    fur = (rooms == rooms[(540 - y0) * UP, (1165 - x0) * UP]).astype(np.uint8)
    fur = cv2.dilate(fur, disc(3 * UP)) & (1 - (rooms == rooms[(300 - y0) * UP, (1300 - x0) * UP]).astype(np.uint8))
    fur |= filled(face | cheekL | cheekR, 60) & round_
    fur |= cv2.dilate(fur, disc(16 * UP)) & (1 - round_)
    tip = np.zeros((h, w), np.uint8)
    corner = [(1347, 500), (1420, 480), (1420, 640), (1309, 640), (1301, 618)]
    cv2.fillPoly(tip, [np.int32([((a - x0) * UP, (b - y0) * UP) for a, b in corner])], 1)
    lap = cv2.dilate(tip, disc(5 * UP))
    thick = lambda m: cv2.dilate(m, disc(3))
    puff = lambda m: puffed(m, (58, 418), (-11, 17), 88)
    round_, bub, body, fur = map(puff, (round_, bub, body, fur))

    eyeL, eyeR = eye(eyeL, (105, 280), (1.34, 0.97), 20, 3), eye(eyeR, (263, 316), (1.34, 0.97), 20, 21)
    nose = moved(nose, middle(nose), (184, 314), 0.64, 0.7, 15)
    mouth = cv2.dilate(moved(mouth, middle(mouth), (179, 345), 0.64, 0.62, 0), disc(3))
    cheekL = moved(cheekL, middle(cheekL), (63, 355), 0.9, 0.98, 0)
    cheekR = moved(cheekR, middle(cheekR), (292, 385), 0.94, 0.98, 0)
    cheekL, cheekR = (cv2.morphologyEx(filled(c, 20), cv2.MORPH_OPEN, disc(19 * UP)) & (1 - (filled(c, 20) & (1 - c))) for c in (cheekL, cheekR))
    clip = path(cv2.erode(round_, disc(5)), 4, 3)
    art = (
        '<g class="seal-body" clip-path="url(#bubble)">'
        + shape(clip, PERI, ' fill-opacity=".85"')
        + '<g class="lean">'
        + '<g class="fin">'
        + shape(path(fur & lap, 3, 3), WHITE)
        + shape(path(thick(body & tip)), INK)
        + "</g>"
        + shape(path(fur & (1 - tip), 3, 3), WHITE)
        + shape(path(thick(body & (1 - tip))), INK)
        + shape(path(cheekL, 2.4, 2.6), PINK, ' class="cheek"')
        + shape(path(cheekR, 2.4, 2.6), PINK, ' class="cheek"')
        + '<g class="gaze">'
        + shape(path(eyeL, 2.2, 2.4), INK, ' class="eye"')
        + shape(path(eyeR, 2.2, 2.4), INK, ' class="eye"')
        + "</g>"
        + shape(path(nose, 2.4, 2.4), INK)
        + shape(path(thick(mouth)), INK, ' class="mouth"')
        + "</g></g>"
        + shape(path(thick(bub)), INK)
    )
    whole = f'<defs><clipPath id="bubble"><path d="{clip}"/></clipPath></defs>{art}'
    pad = 8
    svg("seal.svg", (-pad, -pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), whole)
    svg("belfy-logo-lavender-clear.svg", (-8, -44, 608, 608), whole)
    svg("belfy-logo-lavender.svg", (-58, -94, 708, 708), f'<rect x="-58" y="-94" width="708" height="708" fill="{PERI}"/>' + whole)

    head = cv2.morphologyEx(np.pad(fur & round_, 80), cv2.MORPH_CLOSE, disc(20))[80:-80, 80:-80]
    lines = thick((body | bub) & cv2.dilate(head, disc(7 * UP)))
    face = shape(path(head, 5, 5), WHITE) + shape(path(lines, 4, 6, 900), INK) + "".join(shape(path(c, 6, 6), PINK) for c in (cheekL, cheekR))
    face += "".join(shape(path(e, 5, 5, 900), INK) for e in (eyeL, eyeR, nose)) + shape(path(thick(mouth), 4, 4), INK)
    svg("favicon.svg", (-6, 95, 464, 464), f'<rect x="-6" y="95" width="464" height="464" rx="90" fill="{BLUE}"/>' + face)


def alarm():
    box = (44, 140, 412, 218)
    svg("see-alarm.svg", (0, 0, box[2] - box[0], box[3] - box[1]), shape(path(cv2.dilate(inked(cut(*box, small)), disc(1)), 2.6, 2.6), INK))


def little():
    x0, y0, x1, y1 = 632, 116, 836, 320
    part = cut(x0, y0, x1, y1, small)
    ink = cv2.dilate(inked(part, 178), disc(1))
    pinks = ((part[:, :, 2].astype(int) - part[:, :, 1]) > 45).astype(np.uint8)
    _, tags = cv2.connectedComponents(ink & (1 - pinks))

    def piece(cx, cy):
        near = tags[cy * UP - 24 : cy * UP + 24, cx * UP - 24 : cx * UP + 24]
        return (tags == np.bincount(near[near > 0]).argmax()).astype(np.uint8)

    eyeL, eyeR, nose, mouth = piece(70, 66), piece(119, 66), piece(97, 99), piece(97, 128)
    line = ink & (1 - (eyeL | eyeR | nose | mouth))
    line |= cv2.morphologyEx(line, cv2.MORPH_CLOSE, disc(34)) & cv2.dilate(pinks, disc(14))
    for p, q in (((28.5, 128), (28.5, 136)), ((170.6, 128), (171.6, 138)), ((158, 177), (150, 176.5))):
        cv2.line(line, *(tuple(int(v * UP) for v in s) for s in (p, q)), 1, int(2.6 * UP))
    line = (cv2.GaussianBlur(line.astype(np.float32), (0, 0), 3.4) > 0.5).astype(np.uint8)
    eyeL, eyeR = eye(eyeL, (68, 80), (1.12, 0.8), 6, 3, 0.47), eye(eyeR, (123, 80), (1.12, 0.8), 6, 21, 0.47)
    nose = moved(nose, middle(nose), (96, 95), 0.66, 0.7, 0)
    mouth = moved(mouth, middle(mouth), (95.5, 109), 0.62, 0.62, 0)
    cheeks = blob(ink.shape, (46, 107), 13, 8.5, 4, 5) | blob(ink.shape, (147, 107), 13, 8.5, -4, 8)
    whole = (cv2.connectedComponents(1 - line, connectivity=4)[1] != 1).astype(np.uint8)
    body = shape(path(cv2.erode(whole, disc(4)), 3, 3), WHITE) + shape(path(cheeks, 2.4, 2.6), PINK)
    svg("belfy-small.svg", (0, 0, x1 - x0, y1 - y0), body + "".join(shape(path(m, 2.2, 2.2, 160), INK) for m in (line, eyeL, eyeR, nose, mouth)))


def google():
    rng = random.Random(11)
    w, h, gap = 232, 46, 3
    whole = np.zeros((h * UP, w * UP), np.uint8)
    corners = [(gap, gap + 1.5), (w - gap - 1, gap), (w - gap, h - gap - 1), (gap + 1.5, h - gap)]
    cv2.fillPoly(whole, [np.int32([(x * UP, y * UP) for x, y in corners])], 1)
    line = penned(whole, rng, 0.85)
    svg("google-box.svg", (0, 0, w, h), shape(path(filled(line, 4), 1.6, 1.3), WHITE) + shape(path(line, 1.6, 1.3), INK), ' preserveAspectRatio="none"')


def plugged(mask):
    _n, tags, stats, _ = cv2.connectedComponentsWithStats(1 - mask, connectivity=4)
    return (mask | (stats[tags, cv2.CC_STAT_AREA] < 400 * UP * UP)).astype(np.uint8)


def ringer(name, box, *shaded, top=76, low=222):
    part = cut(*box, clock)
    ink = inked(part, 170)
    solid = np.zeros_like(ink)
    for x0, x1 in shaded:
        spot = np.s_[(top - box[1]) * UP : (low - box[1]) * UP, (x0 - box[0]) * UP : (x1 - box[0]) * UP]
        solid[spot] = plugged(cv2.morphologyEx(ink[spot], cv2.MORPH_CLOSE, disc(11)))
        ink[spot] = inked(part, 125)[spot]
    svg(name + ".svg", (0, 0, box[2] - box[0], box[3] - box[1]), shape(path(solid, 4, 4, 900), "#38415F") + shape(path(ink, 3.8, 4, 420), INK))
    return ink


def ask():
    box = (96, 62, 956, 246)
    part = cut(*box, cv2.imread(str(Path(__file__).with_name("john-drawing-13.png"))))
    ink = inked(part, 178)
    ink[(138 * UP) :, (828 * UP) :] = 0
    whole = filled(ink, 14)
    svg("join-square.svg", (0, 0, box[2] - box[0], box[3] - box[1]), shape(path(whole, 6, 5), "#FFCBD8") + shape(path(cv2.dilate(ink, disc(4)), 3.4, 3), INK))


def links():
    page = cv2.imread(str(Path(__file__).with_name("john-drawing-12.png")))
    for name, box in (("nav-does", (100, 14, 768, 132)), ("nav-notes", (54, 146, 556, 254))):
        svg(name + ".svg", (0, 0, box[2] - box[0], box[3] - box[1]), shape(path(cv2.dilate(inked(cut(*box, page), 178), disc(5)), 3, 2.6), INK))


if __name__ == "__main__":
    button("join-round.svg", (352, 4, 1092, 162), "#C7D0F7")
    ask()
    word()
    seal()
    google()
    button("read-notes.svg", (228, 18, 694, 120), "#DDE2FC", small, 1)
    alarm()
    links()
    little()
    button("song.svg", (112, 172, 914, 382), "#FFFBF5", song, 1)
    button("play.svg", (166, 12, 700, 232), "#FFFBF5", play, 1)
    button("bad-day.svg", (696, 46, 1208, 296), "#FFFBF5", days, 1, 96, 6, 9)
    button("privacy.svg", (108, 38, 744, 326), "#FFFBF5", foot, 1, 60, 9, 9)
    button("terms.svg", (126, 366, 716, 602), "#FFFBF5", foot, 1, 60, 9, 9)
    button("licences.svg", (804, 54, 1408, 304), "#FFFBF5", foot, 1, 60, 9, 9)
    box = ringer("clock", (188, 50, 952, 260), (256, 924))
    svg("clock-fill.svg", (0, 0, 764, 210), shape(path(cv2.erode(filled(box, 40), disc(5)), 5, 4), INK))
    ringer("wave-left", (44, 44, 172, 258), (44, 172), top=44, low=258)
    ringer("wave-right", (964, 54, 1050, 292), (964, 1050), top=54, low=292)
