import sys

import cv2
import numpy as np
from PIL import Image

WORDS, SWITCH, OUT = sys.argv[1:4]
INK = np.array([32, 27, 27], np.float32)
CREAM = np.array([255, 251, 245], np.float32)


def page(name):
    pic = np.array(Image.open(name).convert("RGB")).astype(np.float32)
    paper = np.median(pic, 1, keepdims=True)
    return pic, np.broadcast_to(paper, pic.shape)


def ink(pic, paper):
    a = ((paper - pic) / (paper - INK)).min(2)
    a = np.clip((a - 0.1) / 0.84, 0, 1)
    _n, tags, stats, _ = cv2.connectedComponentsWithStats((a > 0.05).astype(np.uint8))
    a[stats[tags, cv2.CC_STAT_AREA] < 4] = 0
    return a


def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def inside(a, gap, back):
    shut = cv2.morphologyEx(np.pad((a > 0.3).astype(np.uint8), 60), cv2.MORPH_CLOSE, disc(gap))
    rings, _ = cv2.findContours(shut, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    whole = np.zeros_like(shut)
    cv2.drawContours(whole, [max(rings, key=cv2.contourArea)], -1, 1, -1)
    whole = cv2.erode(whole, disc(back))[60:-60, 60:-60].astype(np.float32)
    return cv2.GaussianBlur(whole, (0, 0), 1.2) * (whole > 0)


def over(a, fill, color):
    out = a + fill * (1 - a)
    rgb = (INK * a[..., None] + color * (fill * (1 - a))[..., None]) / np.maximum(out, 1e-4)[..., None]
    return np.dstack([rgb, out * 255])


def group(a, seed, reach=3):
    _n, tags = cv2.connectedComponents(cv2.dilate((a > 0.15).astype(np.uint8), disc(reach)))
    ids = np.unique(tags[seed[1] : seed[3], seed[0] : seed[2]])
    return a * np.isin(tags, ids[ids > 0])


def snug(m):
    ys, xs = np.nonzero(m > 0.1)
    return m[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]


def save(name, rgba, size, q=78):
    a = rgba[..., 3:] / 255
    flat = cv2.resize(rgba[..., :3] * a, size, interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, size, interpolation=cv2.INTER_AREA)
    rgb = flat / np.maximum(a, 1e-3)[..., None]
    rgb[a < 0.004] = INK
    pic = np.dstack([rgb, a * 255]).round().clip(0, 255).astype(np.uint8)
    Image.fromarray(pic, "RGBA").save(f"{OUT}/{name}.webp", quality=q, alpha_quality=80, method=6)


def cut(m, box):
    return m[box[1] : box[3], box[0] : box[2]]


pic, paper = page(SWITCH)
a = ink(pic, paper)
sun_zone = np.zeros(a.shape, bool)
sun_zone[143:548, 190:553] = True
grey = pic.max(2) - pic.min(2) < 45
black = a * ~(sun_zone & ~grey)

n, tags = cv2.connectedComponents(cv2.dilate((black > 0.15).astype(np.uint8), disc(3)))
outer = black * (tags == np.bincount(tags[40:52, 300:1200][tags[40:52, 300:1200] > 0]).argmax())
knob = black * (tags == np.bincount(tags[545:565, 200:500][tags[545:565, 200:500] > 0]).argmax())

box = (56, 36, 1600, 640)
part = cut(outer, box)
save("switch-box", over(part, inside(part, 14, 7), CREAM), (338, 132))

box = (100, 102, 628, 578)
part = cut(knob, box)
save("switch-knob", over(part, inside(part, 14, 7), CREAM), (111, 100))

box = (188, 142, 556, 550)
p, b = cut(pic, box), cut(paper, box)
need = np.maximum((b - p) / b, (p - b) / (256 - b)).max(2)
s = np.clip((need - 0.1) / 0.72, 0, 1)
s[cv2.dilate((cut(knob, box) > 0.02).astype(np.uint8), disc(9)) > 0] = 0
n, t, stats, _ = cv2.connectedComponentsWithStats((s > 0.05).astype(np.uint8))
s[stats[t, cv2.CC_STAT_AREA] < 5] = 0
rgb = np.clip((p - (1 - s[..., None]) * b) / np.maximum(s, 0.02)[..., None], 0, 255)
save("switch-sun", np.dstack([rgb, s * 255]), (78, 86), 84)

box = (1180, 204, 1524, 524)
p, b, m = cut(pic, box).copy(), cut(paper, box), cut(black, box).copy()
hull = cv2.morphologyEx(np.pad((m > 0.3).astype(np.uint8), 60), cv2.MORPH_CLOSE, disc(5))
rings, _ = cv2.findContours(hull, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
whole = np.zeros_like(hull)
cv2.drawContours(whole, [max(rings, key=cv2.contourArea)], -1, 1, -1)
whole = cv2.erode(whole, disc(6))[60:-60, 60:-60]
fill = cv2.GaussianBlur(whole.astype(np.float32), (0, 0), 1.2) * (whole > 0)
for y in range(p.shape[0]):
    if b[y].max() < 242:
        seen = np.abs(p[y] - b[y]).max(1) < 14
        p[y][seen] = (249, 246, 234)
light = np.where((p.min(2) > 175)[..., None], p, 0)
seen = (light.sum(2) > 0).astype(np.float32)
soft = cv2.GaussianBlur(light, (0, 0), 3) / np.maximum(cv2.GaussianBlur(seen, (0, 0), 3), 0.02)[..., None]
wax = np.where(seen[..., None] > 0, p, soft)
dark = np.clip((225 - p.max(2)) / (225 - 34), 0, 1)
m = np.where(fill > 0.5, dark, m)
save("switch-moon", over(m, fill, wax), (75, 70), 84)

U = 0.1127 * 3
words = np.zeros_like(black)
words[250:410, 612:1178] = black[250:410, 612:1178]
dark_words = snug(words[:, :1178])
save("switch-dark", over(dark_words, dark_words * 0, CREAM), tuple(round(v * U) for v in dark_words.shape[::-1]))

pic2, paper2 = page(WORDS)
a2 = ink(pic2, paper2)
grab = lambda box, seed: snug(cut(group(a2 * 1, seed, 1), box))
letters = {
    "l": grab((936, 48, 962, 114), (948, 75, 954, 85)),
    "i": snug(cut(a2, (491, 264, 517, 323))),
    "o": grab((450, 84, 494, 130), (453, 88, 492, 128)),
    "j": grab((410, 76, 445, 140), (425, 90, 440, 110)),
    "h": snug(cut(a2, (639, 240, 675, 328))),
    "t": grab((1014, 50, 1062, 114), (1030, 80, 1045, 90)),
}
K = 1.62
big = {k: cv2.resize(v, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC).clip(0, 1) for k, v in letters.items()}

sheet = np.zeros((300, 900), np.float32)


def put(m, x, bottom):
    bottom += 40
    y = bottom - m.shape[0]
    spot = sheet[y:bottom, x : x + m.shape[1]]
    np.maximum(spot, m, out=spot)
    return x + m.shape[1]


x = put(big["l"], 4, 140) + 12
x = put(big["i"], x, 142) + 14
at = x
x = put(big["o"], at, 146)
x = put(big["j"], x - big["j"].shape[1] + 5, 192) + 12
x = put(big["h"], x, 141) + 6
x = put(big["t"], x, 137)
mode = snug(words[:, 915:1178])
x = put(mode, x + 34, 142)
light_words = snug(sheet)
save("switch-light", over(light_words, light_words * 0, CREAM), tuple(round(v * U) for v in light_words.shape[::-1]))
