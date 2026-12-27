import sys
import cv2
import numpy as np
from PIL import Image

SRC, OUT = sys.argv[1:3]
INK = np.array([32, 27, 27], np.float32)
BLUE = [np.array(c, np.float32) for c in ((139, 166, 250), (72, 108, 228))]
PINK = [np.array(c, np.float32) for c in ((255, 184, 204), (238, 112, 150))]


def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def soft(m, s):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)


def grain(shape, seed, slant=-32, long=26, fine=1.1):
    h, w = shape
    rng = np.random.default_rng(seed)
    big = 2 * max(h, w)
    lines = cv2.GaussianBlur(rng.normal(size=(big, big)).astype(np.float32), (0, 0), sigmaX=long, sigmaY=fine)
    turn = cv2.getRotationMatrix2D((big / 2, big / 2), slant, 1)
    lines = cv2.warpAffine(lines, turn, (big, big), borderMode=cv2.BORDER_REFLECT)
    y, x = (big - h) // 2, (big - w) // 2
    lines = lines[y:y + h, x:x + w]
    tooth = soft(rng.normal(size=(h, w)), .7)
    lines, tooth = lines / lines.std(), tooth / tooth.std()
    return np.clip(.72 + .2 * lines + .13 * tooth, 0, 1)


pic = np.array(Image.open(SRC).convert('RGB')).astype(np.float32)
paper = np.median(pic, 1, keepdims=True)
a = ((paper - pic) / (paper - INK)).min(2)
a = np.clip((a - .12) / .8, 0, 1)
n, tags, stats, _ = cv2.connectedComponentsWithStats((a > .06).astype(np.uint8))
a[stats[tags, cv2.CC_STAT_AREA] < 5] = 0


def solid(m, shut, hole):
    up = cv2.resize(m, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    s = cv2.morphologyEx(np.pad((up > .34).astype(np.uint8), 80), cv2.MORPH_CLOSE, disc(shut))[80:-80, 80:-80]
    rings, tree = cv2.findContours(s, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    for i, ring in enumerate(rings):
        if tree[0][i][3] >= 0 and cv2.contourArea(ring) < hole:
            cv2.drawContours(s, rings, i, 1, -1)
    return cv2.resize(s * 255, m.shape[::-1], interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def coloured(m, whole, wax, seed, rim=2):
    inner = soft(cv2.erode((whole > .5).astype(np.uint8), disc(rim)), .8) * (whole > .5)
    line = np.maximum(m, whole * .8 * (m > .05)) * (1 - inner)
    rough = grain(m.shape, seed)
    press = np.clip(soft(m, .8) * .75 + (rough - .72) * 1.5, 0, 1)[..., None]
    rgb = wax[0] * (1 - press) + wax[1] * press
    fill = inner * np.clip(.35 + rough, 0, 1)
    out = line + fill * (1 - line)
    return np.dstack([(INK * line[..., None] + rgb * (fill * (1 - line))[..., None]) / np.maximum(out, 1e-4)[..., None], out * 255])


def save(name, rgba):
    rgba[rgba[..., 3] < 2] = (0, 0, 0, 0)
    Image.fromarray(rgba.round().clip(0, 255).astype(np.uint8), 'RGBA').save(f'{OUT}/{name}.webp', quality=82, alpha_quality=85, method=6)


def cut(m, box):
    return m[box[1]:box[3], box[0]:box[2]].copy()


box = (186, 46, 640, 172)
part = cut(a, box)
n, tags, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate((part > .1).astype(np.uint8), disc(1)))
frame = np.isin(tags, [i for i in range(1, n) if stats[i, 2] > 200 or stats[i, 0] < 22 or stats[i, 0] + stats[i, 2] > 434 or stats[i, 1] + stats[i, 3] > 100 and stats[i, 3] < 12])
digits = part * ~frame
art = coloured(digits, solid(digits, 6, 1100), BLUE, 5)
edge = part * frame
alpha = art[..., 3] / 255
out = edge + alpha * (1 - edge)
art = np.dstack([(INK * edge[..., None] + art[..., :3] * (alpha * (1 - edge))[..., None]) / np.maximum(out, 1e-4)[..., None], out * 255])
save('clock', art)

shut = cv2.morphologyEx(np.pad((edge > .2).astype(np.uint8), 60), cv2.MORPH_CLOSE, disc(12))
rings, _ = cv2.findContours(shut, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
room = np.zeros_like(shut)
cv2.drawContours(room, [max(rings, key=cv2.contourArea)], -1, 1, -1)
room = soft(cv2.erode(room, disc(2))[60:-60, 60:-60], .8)
fill = cv2.resize(room * grain(room.shape, 9, -24, 34, 1.5) * 255, None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA)
save('clock-fill', np.dstack([np.zeros((*fill.shape, 3), np.float32), fill]))
for name, box, seed in (('wave-left', (100, 40, 178, 172), 3), ('wave-right', (645, 48, 696, 190), 4)):
    part = cut(a, box)
    save(name, coloured(part, solid(part, 16, 1e6), PINK, seed))
