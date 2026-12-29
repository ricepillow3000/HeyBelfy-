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

head = box(105, 735, 402, 972)
ball = area(*curve([(150, 872), (146, 904), (152, 924), (186, 954), (236, 966), (300, 958), (346, 928), (361, 890), (358, 850), (330, 800), (250, 790), (180, 830)], True))
bob = solid((black > 0.35) * area((105, 735), (402, 735), (402, 945), (362, 936), (366, 905), (352, 850), (336, 822), (300, 812), (256, 806), (236, 838), (196, 866), (152, 878), (146, 922), (105, 950)) * (1 - box(240, 814, 338, 874)), 8) | area((356, 838), (375, 850), (382, 930), (370, 934), (350, 926), (362, 895))
gown = area(*edges([(195, 960), (236, 966), (303, 957), (318, 1000), (321, 1040), (319, 1086), (262, 1078), (217, 1073), (194, 1080), (172, 1082), (178, 1040), (182, 1000)]).astype(int))
girl = cut(head, box(240, 814, 338, 874), ball, bob, gown, LILAC)
face = cut(head, box(240, 814, 338, 874), ball, bob)
for whole in (girl, face):
    whole.lay(INK, whole.inside(curve(oval(325, 851, 4, 5), True)))
limbs = Sheet(page.shape[1], page.shape[0])
limbs.lay(INK, cv2.dilate(black * (box(140, 990, 184, 1036) | box(320, 992, 362, 1046) | box(208, 1072, 226, 1126) | box(268, 1080, 284, 1130)), np.ones((3, 3))))
limbs.paste(girl, (0, 0), 1)
limbs.save("penelope.webp", (106, 738, 292, 396))
face.save("penelope-face.webp", (106, 738, 292, 236))

def traced(name, *parts):
    his = cv2.imread(str(SRC.with_name(name))).astype(np.float32)
    cream = np.median(his.reshape(-1, 3), 0)
    dark = np.clip((165 - his.max(2)) / 80, 0, 1) * (his.max(2) - his.min(2) < 75)
    s = Sheet(his.shape[1], his.shape[0])
    whole = np.zeros(his.shape[:2], np.float32)
    for line, colour in parts:
        mask = cv2.GaussianBlur(s.inside(edges(line)), (0, 0), 0.8)
        way = colour - cream
        rubs = np.clip(((his - cream) @ way) / (way @ way), 0, 1) if way @ way > 9000 else np.ones(whole.shape)
        s.lay(shade(colour) + (colour - shade(colour)) * rubs[..., None], mask)
        whole = np.maximum(whole, mask)
    s.lay(INK, cv2.dilate(dark * cv2.dilate(whole, np.ones((25, 25))), np.ones((5, 5))))
    return s, his


TEAL, RED, SUN = map(rgb, ("4BBAD3", "E2483F", "F0923C"))
stool, _ = traced("john-drawing-11.webp", ([(712, 336), (762, 336), (692, 484), (654, 512), (642, 500)], INK), ([(876, 338), (912, 338), (990, 504), (976, 522), (960, 516)], INK), ([(678, 264), (840, 257), (930, 268), (1007, 265), (1001, 349), (900, 336), (800, 332), (670, 328)], TEAL))
table, _ = traced("john-drawing-11.webp", ([(1366, 236), (1457, 244), (1434, 512), (1353, 514)], NAVY), ([(1752, 268), (1829, 268), (1829, 514), (1736, 514)], NAVY), ([(1172, 162), (1270, 157), (1340, 168), (1905, 180), (1903, 270), (1700, 270), (1500, 257), (1360, 236), (1172, 264)], NAVY))
table.alpha[:150] = 0
laptop, _ = traced("john-drawing-11.webp", ([(1757, 14), (1802, 24), (1732, 138), (1684, 138)], TEAL), ([(1558, 140), (1728, 142), (1728, 174), (1553, 172)], SKIN))
laptop.alpha[178:] = 0
pane, room = traced("john-drawing-11.webp", ([(66, 268), (270, 256), (468, 270), (477, 630), (270, 628), (76, 634)], NAVY))
pane.lay(SKIN, cv2.GaussianBlur(((room.min(2) > 215) * (cv2.inRange(room, (249, 249, 249), (255, 255, 255)) > 0)).astype(np.float32), (0, 0), 0.8) * pane.inside(edges([(284, 264), (436, 264), (436, 420), (284, 420)])))

ring = [(300, 425), (328, 386), (400, 360), (520, 354), (602, 374), (618, 402), (610, 452), (560, 498), (480, 518), (400, 522), (322, 506), (298, 466)]
plate_top = [(606, 256), (640, 214), (705, 194), (750, 206), (747, 246), (708, 276), (640, 288), (614, 281)]
drums, kit = traced(
    "john-drawing-12.png",
    ([(673, 284), (686, 284), (716, 520), (700, 522)], INK),
    (ring, SKY),
    ([(353, 430), (388, 401), (450, 391), (520, 400), (545, 430), (518, 465), (450, 474), (385, 464)], SKIN),
    ([(346, 338), (480, 328), (638, 332), (642, 358), (622, 373), (520, 353), (420, 359), (355, 370)], RED),
    ([(345, 278), (385, 270), (540, 274), (600, 292), (643, 325), (638, 336), (480, 330), (346, 336), (334, 312)], SKIN),
    (plate_top, GOLD),
)
swirl = np.clip(((kit - np.median(kit[200:270, 620:740].reshape(-1, 3), 0)) @ (SUN - GOLD)) / ((SUN - GOLD) @ (SUN - GOLD)), 0, 1) * (kit.max(2) > 190)
drums.lay(SUN, swirl.astype(np.float32) * drums.inside([(622, 262), (650, 224), (704, 205), (738, 214), (736, 242), (704, 266), (645, 278)]))

HOME = ((-200, -73), 0.41)
s = Sheet(284, 240, 2.4)
s.paste(stool, (-98, 128), 0.205)
for hip, knee, tip in np.array([[(92, 174), (122, 184), (125, 215)], [(98, 167), (133, 178), (136, 211)]], float):
    into, out = (knee + (end - knee) * 10 / np.hypot(*(end - knee)) for end in (hip, tip))
    t = np.linspace(0, 1, 40)[:, None]
    s.stroke(np.vstack([np.linspace(hip, into, 60), (1 - t) ** 2 * into + 2 * t * (1 - t) * knee + t * t * out, np.linspace(out, tip, 60)]), 3.4)
s.paste(sad, *HOME)
s.paste(table, (-72, 141), 0.185)
s.stroke(curve([(114, 128), (143, 150), (184, 167)]), 2.8)
s.paste(laptop, (-124, 137), 0.196)
s.save("at-laptop.webp")

s = Sheet(266, 240, 2.4)
for leg in ([(54, 166), (52, 200), (50, 235)], [(96, 166), (97, 200), (98, 235)]):
    s.stroke(curve(leg), 6.4, PERI)
    s.stroke(curve(leg), 3.4)
s.paste(drums, (35, 78), 0.3)
s.paste(glad, *HOME)
for arm, stick in (([(113, 124), (138, 122), (156, 108)], [(152, 112), (204, 74)]), ([(60, 140), (84, 160), (116, 150)], [(112, 149), (176, 164)])):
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

s = Sheet(110, 102, 2.4)
s.paste(pane, (-13, -61), 0.25)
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
