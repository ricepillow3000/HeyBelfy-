"""Draws the simple video from trip.npz. Run: python draw.py trip.npz out.mp4   or   python draw.py trip.npz look.png 0 200 450"""
import json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
f = np.load(sys.argv[1]); log, a = f["log"], json.loads(f["about"].item())
home, TICK, MAX, HALF, R = a["home"], a["tick_s"], a["max_m"], math.radians(a["half_deg"]), a["home"]["radius"]
W, H, FPS, FAST, K = 1080, 1920, 30, 20, 2
BG, WALL, FLOOR, STUFF, NEW, INK, SOFT, LASER, PATH, BODY = "#F3F0FA", "#4B4556", "#FFFFFF", "#CFC9DD", "#FFE59A", "#1B1724", "#6B6478", (0, 158, 134), "#8E7BEF", "#D9D0FF"
w, h = home["size"]; Z = 980 / w; X0, Y0 = 50, 150
MW, MH = round(w * Z), round(h * Z)
H = 2 * ((Y0 + MH + 510) // 2)
font = lambda n, b=True: ImageFont.truetype(f"C:/Windows/Fonts/segoeui{'b' if b else ''}.ttf", n)
big, mid, small = font(76), font(56), font(34, False)
px = lambda x, y: (x * Z * K, (h - y) * Z * K)
def box(d, r, c): d.rectangle([*px(r[0], r[3]), *px(r[2], r[1])], fill=c)
furniture = [tuple(q["rect"]) for q in home["furniture"]]
def floor(found):
    im = Image.new("RGB", (MW * K, MH * K), WALL); d = ImageDraw.Draw(im)
    for k, rects in enumerate(home["rooms"]):
        for r in rects: box(d, r, NEW if k in found and k != began else FLOOR)
    for r in home["doors"]: box(d, r, FLOOR)
    for r in home["boxes"]:
        if tuple(r) in furniture: box(d, r, STUFF)
    return im
turn = np.linspace(0, 2 * math.pi, 48, endpoint=False)
rim = np.stack([log[:, 0, None] + (R - .002) * np.cos(turn), log[:, 1, None] + (R - .002) * np.sin(turn)], -1)
def whole(rects):
    ok = np.zeros(rim.shape[:2], bool)
    for r in rects: ok |= (rim[..., 0] >= r[0] - 1e-3) & (rim[..., 0] <= r[2] + 1e-3) & (rim[..., 1] >= r[1] - 1e-3) & (rim[..., 1] <= r[3] + 1e-3)
    return ok.all(1)
into = [whole(r) for r in home["rooms"]]
began = next(k for k, r in enumerate(home["rooms"]) if any(q[0] <= log[0, 0] <= q[2] and q[1] <= log[0, 1] <= q[3] for q in r))
when = {k: int(np.argmax(i)) for k, i in enumerate(into) if i.any()}; when[began] = 0
speed = np.r_[0, np.hypot(*np.diff(log[:, :2], axis=0).T)] / TICK * 100
speed = np.convolve(np.pad(speed, 5, "edge"), np.ones(11) / 11, "valid")
SAY = {0: "Gliding", 1: "Flying ahead", 2: "Backing up", 3: "Turning left", 4: "Turning right"}
block = round(1.2 * FAST / TICK)
def says(t):
    for k, at in when.items():
        if k != began and at <= t < at + 1.6 * block: return "Found a new room!"
    b = slice(t // block * block + 1, t // block * block + 1 + block)
    if (log[b, 3] > 0).mean() > .25: return "Too close, backing up"
    return SAY[int(np.bincount(log[b, 6].astype(int), minlength=5).argmax())] if len(log[b]) else "Gliding"
floors = {}
def frame(t):
    found = tuple(k for k, at in when.items() if at <= t)
    if found not in floors: floors[found] = floor(found)
    m = floors[found].copy(); d = ImageDraw.Draw(m, "RGBA")
    if t > 3: d.line([px(*p) for p in log[:t + 1:3, :2]] + [px(*log[t, :2])], fill=PATH, width=5 * K, joint="curve")
    x, y, way = log[t, :3]; see = log[max(t, 1), 5]
    c, s = math.cos(way), math.sin(way); nose = (x + R * c, y + R * s)
    if see < MAX - 1e-6:
        arc = [px(nose[0] + see * math.cos(way + q), nose[1] + see * math.sin(way + q)) for q in np.linspace(-HALF, HALF, 15)]
        d.polygon([px(*nose), *arc], fill=(*LASER, 90)); d.line(arc, fill=(*LASER, 255), width=5 * K)
    r = R * Z * K; q = px(x, y)
    d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=BODY, outline="#6A4BE0", width=4 * K)
    for side in (.45, -.45):
        e = px(x + .62 * R * math.cos(way + side), y + .62 * R * math.sin(way + side)); d.ellipse([e[0] - 8 * K, e[1] - 8 * K, e[0] + 8 * K, e[1] + 8 * K], fill=INK)
    im = Image.new("RGB", (W, H), BG); g = ImageDraw.Draw(im)
    g.rectangle([X0 - 12, Y0 - 12, X0 + MW + 12, Y0 + MH + 12], fill=WALL); im.paste(m.reduce(K), (X0, Y0))
    g.rounded_rectangle([50, 48, 320, 112], 32, fill=INK); g.text((185, 79), "SIMULATOR", font=font(36), fill="white", anchor="mm")
    g.text((W - 50, 79), f"{FAST}x speed", font=small, fill=SOFT, anchor="rm")
    y0 = Y0 + MH + 78
    g.text((W / 2, y0), says(t), font=mid, fill=INK, anchor="mm")
    sec = t * TICK
    cells = [("LASER", f"{see:.2f} m" if see < MAX - 1e-6 else "nothing"), ("SPEED", f"{speed[t]:.1f} cm/s"), ("TIME", f"{int(sec // 60)}:{int(sec % 60):02d}"), ("ROOMS", f"{len(found)} of {len(home['rooms'])}")]
    for k, (name, val) in enumerate(cells):
        cx, cy = 290 + 500 * (k % 2), y0 + 90 + 150 * (k // 2)
        g.text((cx, cy), name, font=small, fill=LASER if k == 0 else SOFT, anchor="mm"); g.text((cx, cy + 58), val, font=big, fill=LASER if k == 0 else INK, anchor="mm")
    g.text((W / 2, H - 36), "The real Belfy hasn't flown yet", font=small, fill=SOFT, anchor="mm")
    return im
out = sys.argv[2]
if out.endswith(".png"):
    shots = [frame(int(v)).resize((540, H // 2)) for v in sys.argv[3:]]
    sheet = Image.new("RGB", (540 * len(shots), H // 2)); [sheet.paste(p, (540 * k, 0)) for k, p in enumerate(shots)]; sheet.save(out)
else:
    n = round((len(log) - 1) * TICK / FAST * FPS)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for k in range(n + 1): p.stdin.write(frame(min(round(k / FPS * FAST / TICK), len(log) - 1)).tobytes())
    for _ in range(FPS): p.stdin.write(frame(len(log) - 1).tobytes())
    p.stdin.close(); sys.exit(p.wait())
