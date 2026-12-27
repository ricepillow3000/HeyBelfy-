import re
import sys
from pathlib import Path

import cv2
import numpy as np

SRC, OUT = Path(__file__).with_name("john-drawing-9.webp"), Path(sys.argv[1])
rgb = lambda text: np.array([int(text[i : i + 2], 16) for i in (4, 2, 0)], np.float32)
SKIN, PAGE, INK, PINK, BLUE, PERI, DEEP, GOLD, LILAC, NAVY, SKY = map(rgb, ("FFFFFF", "FFFBF5", "141C33", "FF9DB8", "6086F2", "A9B4EE", "41498A", "F5C518", "B98AE8", "3A5DB4", "6BA9F5"))
page = cv2.imread(str(SRC)).astype(np.float32)
PAPER = np.median(page.reshape(-1, 3), 0)
light, tint = page.max(2), page.max(2) - page.min(2)
black = np.clip((190 - light) / 140, 0, 1) * (tint < 60)
eyes = np.clip((cv2.GaussianBlur(black, (0, 0), 2.2) - 0.36) * 6, 0, 1)
grain = np.random.default_rng(9)


def shade(colour):
    return colour * 0.64 + SKIN * 0.36


def curve(points, closed=False, n=60):
    p = [np.array(q, float) for q in points]
    p = [p[-1], *p, p[0], p[1]] if closed else [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(out + (out[:1] if closed else [p[-2]]))


def oval(x, y, across, down, tilt=0):
    return [(x + across * np.cos(a) * np.cos(tilt) - down * np.sin(a) * np.sin(tilt), y + across * np.cos(a) * np.sin(tilt) + down * np.sin(a) * np.cos(tilt)) for a in np.arange(8) * np.pi / 4]


def edges(corners):
    return np.vstack([np.linspace(a, b, max(3, int(np.hypot(b[0] - a[0], b[1] - a[1]))), endpoint=False) for a, b in zip(corners, [*corners[1:], corners[0]])] + [np.array(corners[:1], float)])


def rubbed(x0, y0, x1, y1, colour):
    part = page[y0:y1, x0:x1]
    way = colour - PAPER
    return np.clip(((part - PAPER) @ way) / (way @ way), 0, 1)


yellow = rubbed(236, 486, 362, 606, np.median(page[520:580, 240:350].reshape(-1, 3), 0))
violet = rubbed(194, 984, 308, 1068, np.median(page[1020:1060, 200:300].reshape(-1, 3), 0))
strands = black[204:286, 640:826]


class Sheet:
    def __init__(self, wide, tall, k=1.0):
        self.k, self.size = k, (round(tall * k), round(wide * k))
        self.colour, self.alpha = np.zeros((*self.size, 3), np.float32), np.zeros(self.size, np.float32)

    def lay(self, colour, alpha):
        whole = alpha + self.alpha * (1 - alpha)
        mixed = colour * alpha[..., None] + self.colour * (self.alpha * (1 - alpha))[..., None]
        self.colour, self.alpha = mixed / np.maximum(whole, 1e-6)[..., None], whole

    def rough(self, mask, amount=0.95):
        noise = cv2.GaussianBlur(grain.random(self.size).astype(np.float32), (0, 0), 1.15)
        noise = (noise - 0.5) / noise.std() / 4
        soft = cv2.GaussianBlur(mask, (0, 0), 0.9)
        return np.clip((soft - 0.5 + np.clip(noise, -0.75, 0.6) * amount) * 2.6 + 0.5, 0, 1) * np.clip(soft * 5 - 0.4, 0, 1)

    def inside(self, line):
        big = np.zeros((self.size[0] * 4, self.size[1] * 4), np.uint8)
        cv2.fillPoly(big, [np.int32(np.array(line) * self.k * 4)], 1)
        return cv2.resize(big.astype(np.float32), self.size[::-1], interpolation=cv2.INTER_AREA)

    def stroke(self, line, width, colour=INK):
        big = np.zeros((self.size[0] * 4, self.size[1] * 4), np.uint8)
        for i, q in enumerate(np.array(line)):
            wide = width * (1 + 0.13 * np.sin(i / 23) + 0.07 * np.sin(i / 9))
            cv2.circle(big, tuple(int(v * self.k * 4) for v in q), max(1, int(wide * self.k * 2)), 1, -1)
        self.lay(colour, self.rough(cv2.resize(big.astype(np.float32), self.size[::-1], interpolation=cv2.INTER_AREA)))

    def scribble(self, mask, colour, over, often=0.16):
        ys, xs = np.nonzero(mask > 0.5)
        way, across = np.array([0.79, -0.61]), np.array([0.61, 0.79])
        spots = np.stack([xs, ys], 1)
        along, lane = spots @ way, spots @ across
        sway = grain.uniform(0, 6.28, 2)
        big = np.zeros((self.size[0] * 4, self.size[1] * 4), np.uint8)
        for d in np.arange(lane.min(), lane.max(), 5.5):
            run = np.sort(along[np.abs(lane - d) < 0.8])
            if len(run) < 2:
                continue
            for part in np.split(run, np.nonzero(np.diff(run) > 6)[0] + 1):
                past = np.where(grain.random(2) < often * (1 + np.sin(d / 17 + sway)), grain.uniform(0.5, 1, 2) * over, -4)
                ends = [way * (part[0] - past[0]) + across * d, way * (part[-1] + past[1]) + across * (d + grain.uniform(-2, 2))]
                cv2.line(big, *(tuple(int(v * 4) for v in e) for e in ends), 1, int(grain.uniform(5, 8) * 4), cv2.LINE_8)
        self.lay(colour, self.rough(cv2.resize(big.astype(np.float32), self.size[::-1], interpolation=cv2.INTER_AREA), 0.9))

    def rub(self, line, colour, marks=yellow, over=9, often=0.16):
        mask = self.inside(line)
        if over:
            self.scribble(mask, colour, over, often)
        x, y, w, h = cv2.boundingRect(np.int32(np.array(line) * self.k))
        reps = (int(np.ceil(h / marks.shape[0])), int(np.ceil(w / marks.shape[1])))
        tiles = np.vstack([np.hstack([marks[:: 1 if r % 2 == 0 else -1, :: 1 if c % 2 == 0 else -1] for c in range(reps[1])]) for r in range(reps[0])])
        cover = np.zeros(self.size, np.float32)
        top, left = max(y, 0), max(x, 0)
        part = tiles[top - y : top - y + self.size[0] - top, left - x : left - x + self.size[1] - left]
        cover[top : top + part.shape[0], left : left + part.shape[1]] = part
        self.lay(shade(colour) + (colour - shade(colour)) * cover[..., None], mask)

    def shape(self, line, colour, width, marks=yellow, over=9):
        self.rub(line, colour, marks, over)
        self.stroke(line, width)

    def paste(self, piece, at, scale):
        m = np.float32([[scale * self.k, 0, at[0] * self.k], [0, scale * self.k, at[1] * self.k]])
        whole = np.dstack([piece.colour * piece.alpha[..., None], piece.alpha])
        moved = cv2.warpAffine(whole, m, self.size[::-1], flags=cv2.INTER_AREA if scale * self.k < 1 else cv2.INTER_CUBIC)
        alpha = np.clip(moved[..., 3], 0, 1)
        self.lay(moved[..., :3] / np.maximum(alpha, 1e-6)[..., None], alpha)

    def save(self, name, crop=None):
        x, y, w, h = crop or (0, 0, self.size[1], self.size[0])
        art = np.dstack([self.colour, self.alpha * 255])[y : y + h, x : x + w]
        cv2.imwrite(str(OUT / name), np.clip(art + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])
        print(name, w, h, (OUT / name).stat().st_size)


def area(*points):
    m = np.zeros(page.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(points, np.int32)], 1)
    return m


def box(x0, y0, x1, y1):
    return area((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def solid(m, gap):
    return cv2.morphologyEx(np.pad(m.astype(np.uint8), 40), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * gap + 1,) * 2))[40:-40, 40:-40]


def cut(where, look, face, hair, shirt=None, dye=INK):
    s = Sheet(page.shape[1], page.shape[0])
    soft = lambda m: cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    rim = lambda m, wide: s.rough((m - cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * wide + 1,) * 2))).astype(np.float32), 0.7)
    if shirt is not None:
        rubs = np.clip(((page - PAPER) @ (dye - PAPER)) / ((dye - PAPER) @ (dye - PAPER)), 0, 1)
        s.scribble(shirt, dye, 10)
        s.lay(shade(dye) + (dye - shade(dye)) * rubs[..., None], soft(shirt))
        s.lay(INK, rim(shirt, 5))
    s.scribble(hair, INK, 9, 0.03)
    s.lay(SKIN, soft(face))
    s.lay(INK, np.where(look, eyes, black) * where * face)
    s.lay(INK, rim(face, 5))
    s.lay(shade(INK) + (INK - shade(INK)) * black[..., None], soft(hair))
    return s


def lifted(where, dx, dy):
    s = Sheet(page.shape[1], page.shape[0])
    s.lay(INK, black * where)
    s.alpha, s.colour = (np.roll(a, (dy, dx), (0, 1)) for a in (s.alpha, s.colour))
    return s


head = area((130, 195), (450, 195), (450, 436), (396, 438), (362, 455), (330, 468), (270, 468), (236, 456), (180, 430), (130, 400))
ball = area(*curve([(188, 380), (204, 418), (240, 450), (300, 462), (362, 446), (402, 408), (420, 352), (410, 296), (370, 262), (300, 250), (220, 280)], True))
curls = solid((black > 0.4) * area((130, 195), (450, 195), (450, 300), (402, 294), (384, 290), (300, 288), (240, 330), (232, 395), (130, 395)) * (1 - box(284, 294, 392, 358)), 6)
nikolai = cut(head, box(284, 294, 392, 358), ball, curls)
for x in (262, 391):
    nikolai.rub(curve(oval(x, 370, 17, 10), True), PINK, over=0)
nikolai.save("nikolai-face.webp", (128, 195, 324, 280))

head = box(560, 180, 850, 450)
ball = area(*curve([(606, 398), (640, 430), (700, 446), (756, 436), (800, 402), (822, 350), (820, 290), (780, 240), (700, 220), (620, 260), (594, 330)], True))
mop = solid((black > 0.4) * area((560, 180), (850, 180), (850, 298), (690, 300), (612, 412), (560, 412)) * (1 - box(706, 303, 806, 356)), 6)
shirt = area(*curve([(646, 426), (700, 420), (752, 428), (768, 480), (775, 545), (779, 596), (770, 618), (735, 623), (675, 619), (612, 613), (582, 606), (578, 588), (592, 535), (616, 476)], True))
blue = np.median(page[480:590, 620:740][tint[480:590, 620:740] > 130], 0)
mouth = area((742, 374), (790, 374), (799, 404), (742, 412))
stare = box(706, 303, 806, 356)
sad = cut(head, stare, ball, mop, shirt, blue)
glad = cut(head & (1 - mouth), stare, ball, mop, shirt, blue)
for mood in (sad, glad):
    for x in (737, 791):
        mood.lay(SKIN, mood.inside(curve(oval(x, 317, 5, 7), True)))
glad.paste(lifted(box(262, 885, 336, 926), 452, -512), (0, 0), 1)

hair = curve([(126, 962), (108, 930), (112, 850), (134, 788), (186, 752), (256, 740), (326, 756), (374, 800), (394, 862), (398, 926), (384, 960), (330, 972), (256, 962), (180, 974)], True)
gown = curve([(222, 962), (254, 968), (288, 960), (294, 990), (288, 1018), (304, 1056), (320, 1092), (256, 1099), (190, 1092), (206, 1056), (222, 1018), (216, 990)], True)
cheek = curve([(156, 905), (156, 864), (200, 822), (266, 786), (314, 794), (352, 832), (362, 880), (358, 900), (336, 940), (292, 964), (238, 968), (188, 948)], True)


def penelope(name, crop, dressed):
    p = Sheet(page.shape[1], page.shape[0])
    p.rub(hair, INK, strands, 7, 0.03)
    own = solid((black > 0.4) * area((105, 745), (400, 745), (400, 945), (105, 945)), 6)
    p.lay(shade(INK) + (INK - shade(INK)) * black[..., None], own * p.inside(hair))
    p.stroke(hair, 5)
    if dressed:
        for limb in ([(220, 978), (200, 1000), (184, 1022)], [(292, 976), (314, 992), (334, 984)], [(238, 1096), (238, 1118), (234, 1138)], [(274, 1096), (275, 1118), (279, 1138)]):
            p.stroke(curve(limb), 5.5)
        p.shape(gown, LILAC, 6, violet, 8)
    p.lay(SKIN, p.inside(cheek))
    p.stroke(cheek, 5.5)
    for x in (254, 307):
        p.lay(INK, p.rough(p.inside(curve(oval(x, 845, 18, 27), True)), 0.4))
        p.lay(SKIN, p.inside(curve(oval(x + 6, 834, 6, 9), True)))
        p.lay(SKIN, p.inside(curve(oval(x - 5, 861, 4, 5), True)))
    p.paste(lifted(box(262, 885, 336, 926), -14, -2), (0, 0), 1)
    for flick in ([(242, 829), (234, 825), (228, 817)], [(238, 840), (229, 838), (221, 832)]):
        p.stroke(curve(flick), 4)
        p.stroke(curve([(561 - x, y) for x, y in flick]), 4)
    for x in (204, 337):
        p.rub(curve(oval(x, 890, 14, 8), True), PINK, over=0)
    for loop in ([(166, 780), (146, 752), (124, 756), (122, 786), (134, 810), (158, 800)], [(170, 780), (182, 750), (206, 744), (214, 770), (204, 796), (180, 798)], [(156, 782), (168, 772), (181, 782), (170, 796)]):
        p.shape(curve(loop, True), PINK, 5, over=5)
    p.save(name, crop)


penelope("penelope.webp", (100, 736, 304, 410), True)
penelope("penelope-face.webp", (100, 736, 304, 246), False)

HOME = ((-200, -73), 0.41)
s = Sheet(250, 240, 2.4)
for leg in ([(48, 190), (43, 235)], [(96, 190), (101, 235)]):
    s.stroke(curve(leg), 4.4)
s.shape(edges([(36, 183), (108, 183), (107, 192), (37, 192)]), PERI, 3)
for hip, knee, tip in np.array([[(92, 174), (127, 182), (133, 216)], [(98, 167), (147, 177), (155, 212)]], float):
    into, out = (knee + (end - knee) * 10 / np.hypot(*(end - knee)) for end in (hip, tip))
    t = np.linspace(0, 1, 40)[:, None]
    s.stroke(np.vstack([np.linspace(hip, into, 60), (1 - t) ** 2 * into + 2 * t * (1 - t) * knee + t * t * out, np.linspace(out, tip, 60)]), 3.4)
s.paste(sad, *HOME)
for leg in ([(172, 172), (182, 172), (181, 236), (172, 236)], [(222, 172), (232, 172), (233, 236), (224, 236)], [(126, 158), (244, 158), (244, 172), (126, 172)]):
    s.shape(edges(leg), PERI, 3)
s.stroke(curve([(114, 128), (136, 146), (162, 151)]), 2.8)
s.shape(edges([(152, 152), (210, 152), (210, 159), (152, 159)]), SKIN, 2.8, over=0)
s.shape(edges([(204, 153), (213, 153), (234, 102), (225, 99)]), BLUE, 2.8)
s.save("at-laptop.webp")

s = Sheet(250, 240, 2.4)
for leg in ([(54, 166), (52, 200), (50, 235)], [(96, 166), (97, 200), (98, 235)], [(226, 84), (228, 150), (226, 234)]):
    s.stroke(curve(leg), 6.4, PERI)
    s.stroke(curve(leg), 3.4)
s.shape(curve(oval(224, 82, 22, 6.5, -0.18), True), GOLD, 2.8)
s.paste(glad, *HOME)
s.shape(curve(oval(176, 192, 40, 40), True), BLUE, 3)
s.shape(curve(oval(176, 192, 27, 27), True), SKIN, 2.8, over=11)
s.shape(edges([(146, 134), (206, 134), (202, 158), (150, 158)]), PINK, 2.8)
s.shape(curve(oval(176, 134, 31, 9), True), SKIN, 2.8, over=11)
for arm, stick in (([(113, 124), (138, 122), (156, 106)], [(152, 110), (204, 70)]), ([(60, 140), (84, 160), (116, 154)], [(112, 156), (166, 130)])):
    s.stroke(curve(arm), 2.8)
    a, b = np.array(stick, float)
    for along, side in ((0.32, -1), (0.38, -1), (0.74, 1)):
        spot = a + (b - a) * along
        s.stroke([spot + np.array([0.5, 0.87]) * side * t for t in np.linspace(0, 5.4, 12)], 2.2, SKIN)
    s.stroke(curve(stick), 6.5)
    s.stroke(curve(stick), 3, SKIN)
s.save("at-drums.webp")

sea = cv2.imread(str(SRC.with_name("john-drawing-10.webp"))).astype(np.float32)
paper = np.median(sea[:, 400:].reshape(-1, 3), 0)
spread = sea.max(2) - sea.min(2)
lines = np.clip((175 - sea.max(2)) / 90, 0, 1) * (spread < 85)


def rubbings(colour):
    way = colour - paper
    return np.clip(((sea - paper) @ way) / (way @ way), 0, 1)[..., None]


def drawn(top, bottom, colour, wide, fin=None):
    s = Sheet(sea.shape[1], sea.shape[0])
    mark = np.where((spread > 40) | (lines > 0.3), 1, 0).astype(np.uint8)
    mark[:top], mark[bottom:] = 0, 0
    whole = np.zeros_like(mark)
    cv2.drawContours(whole, [max(cv2.findContours(solid(mark, 7), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)], -1, 1, -1)
    soft = lambda m: cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    pale = colour * 0.45 + SKIN * 0.55
    s.lay(pale + (colour - pale) * rubbings(colour), soft(whole))
    if fin:
        s.lay(shade(SKY) + (SKY - shade(SKY)) * rubbings(SKY), s.inside(fin))
    ink = cv2.dilate(lines * whole, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (wide, wide)))
    return s, ink, soft


def fish(s, at, scale, wide):
    f, ink, _ = drawn(424, 735, NAVY, wide, [(338, 588), (393, 628), (347, 671), (290, 630)])
    f.lay(INK, ink)
    f.lay(SKIN, f.inside(curve(oval(514, 582, 10, 9), True)))
    s.paste(f, at, scale)


def plate(x0, y0, x1, y1, r):
    turn = np.linspace(0, np.pi / 2, 12)
    return np.vstack([np.stack([x + r * np.cos(turn + a), y + r * np.sin(turn + a)], 1) for x, y, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, np.pi / 2), (x0 + r, y0 + r, np.pi), (x1 - r, y0 + r, 3 * np.pi / 2))] + [[(x1, y1 - r)]])


s = Sheet(204, 146, 1.5)
s.shape(edges([(40, 104), (74, 108), (30, 138)]), SKIN, 5, over=0)
s.shape(edges(plate(6, 6, 198, 116, 20)), SKIN, 5, over=0)
s.lay(SKIN, s.inside([(42, 98), (72, 98), (68, 114), (44, 114)]))
fish(s, (19, -92), 0.4 / 1.5, 9)
s.save("fish.webp")

s = Sheet(296, 380)
case, ink, soft = drawn(40, 416, SKY, 5)
screen = curve([(68, 116), (82, 104), (180, 104), (284, 102), (279, 160), (277, 220), (281, 300), (283, 360), (272, 384), (180, 388), (104, 390), (87, 376), (78, 310), (70, 220)], True)
case.lay(SKIN, case.inside(screen))
case.lay(INK, ink)
s.paste(case, (-36, -38), 1)
home = Sheet(296, 380)
home.paste(s, (0, 0), 1)
home.lay(PERI, home.inside(screen - (36, 38)) * np.clip(home.colour.min(2) / 255 * 6 - 5, 0, 1))
home.save("phone-blank.webp")
fish(s, (50, -38), 0.29, 11)
s.save("phone.webp")

s = Sheet(200, 84, 2)
s.shape(edges(plate(4, 4, 196, 80, 14)), SKIN, 3, over=0)
s.save("note.webp")

s = Sheet(320, 584, 1.7)
for line in (curve([(238, 184), (252, 193), (254, 208)]), curve([(252, 364), (259, 380), (254, 396)])):
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    for start in np.arange(0, far[-1] - 6, 17):
        dash = line[(far >= start) & (far <= start + 9)]
        s.stroke(dash, 8)
        s.stroke(dash, 4, SKIN)
s.save("string.webp")

s = Sheet(100, 110, 2.4)
s.shape(edges([(8, 8), (92, 6), (93, 100), (7, 102)]), DEEP, 4, over=0)
moon, bite = (s.inside(curve(oval(x, y, r, r), True)) for x, y, r in ((66, 34, 13), (60, 30, 11)))
s.lay(SKIN, s.rough(moon * (1 - bite), 0.4))
for bar in ([(50, 9), (50, 54), (50, 101)], [(9, 56), (50, 55), (92, 55)]):
    s.stroke(curve(bar), 3.4)
s.save("moon-window.webp")

def loops(d, k):
    out = []
    for part in d.split("Z")[:-1]:
        n = np.array(re.findall(r"-?[0-9.]+", part), float).reshape(-1, 2) * k
        t = np.linspace(0, 1, 8)[:, None]
        out.append(np.vstack([(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(n[::2], n[1::2], n[2::2])]))
    return out


drawing = Path(__file__).parents[1].joinpath("site/img/belfy-small.svg").read_text(encoding="utf-8")
seal = Sheet(408, 408)
layers = []
for d in re.findall(r' d="([^"]+)"', drawing):
    big = np.zeros((1632, 1632), np.uint8)
    cv2.fillPoly(big, [np.int32(q * 4) for q in loops(d, 2)], 1)
    layers.append(cv2.resize(big.astype(np.float32), (408, 408), interpolation=cv2.INTER_AREA))
marks = cv2.resize(rubbed(612, 462, 764, 608, blue), (408, 408), interpolation=cv2.INTER_CUBIC).clip(0, 1)
for mask, colour, base, over in ((layers[0], SKIN, SKIN * 0.78 + PERI * 0.22, 9), (layers[1], PINK, PINK * 0.86 + SKIN * 0.14, 0)):
    if over:
        seal.scribble(mask, colour, over, 0.09)
    seal.lay(base + (colour - base) * marks[..., None], mask)
for mask, amount in zip(layers[2:], (0.95, 0.3, 0.3, 0.3, 0.5)):
    seal.lay(INK, seal.rough(mask, amount))
seal.save("belfy-crayon.webp")
