"""Draws the picture and the film of the 5 pilots from the saved trips and nothing else. The rule is in RULE.md.

Run: python draw.py trips.npz five_pilots.png
     python draw.py trips.npz five_pilots.mp4
     python draw.py trips.npz frame.png --second 312      (one frame of the film, at this second of the trip)
"""
import ctypes
import os

if os.name == "nt":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import json
import math
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

NAMES = {"still": "Never moves", "random": "Random moves", "wall as it was": "Old wall pilot", "wall": "Fixed wall pilot", "forward": "Always forward"}
PAGE, FLOOR, WALL, TALL, NEW = "#f3f1fa", "#ffffff", "#4a4658", "#cfcbdc", "#ffe69a"
INK, SOFT, HIT, BALLOON = "#191919", "#55525f", "#f47230", "#6a4ce2"
RAMP = ["#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
FPS, FASTER, END_S = 30, 30, 4.5


def font(size, bold=False):
    return ImageFont.truetype(f"C:/Windows/Fonts/{'segoeuib' if bold else 'segoeui'}.ttf", size)


def load(path):
    with np.load(path) as saved:
        about = json.loads(str(saved["about"]))
        logs = {k: saved[k] for k in saved.files if k != "about"}
    return about, logs


def new_rooms(row, last_look):
    seen, new = set(), []
    for t, room, how in row["path"]:
        if t <= last_look and room not in seen:
            seen.add(room)
            if how == ">":
                new.append(room)
    return new


def averages(about):
    made, last = {}, round(about["minutes"] * 60 / about["tick_s"])
    for name in about["pilots"]:
        got = np.array([len(new_rooms(r, last)) for r in about["rows"] if r["pilot"] == name], float)
        give = 1.96 * got.std(ddof=1) / math.sqrt(len(got))
        made[name] = {"homes": len(got), "mean": got.mean(), "low": max(0.0, got.mean() - give), "high": got.mean() + give, "some": int((got > 0).sum()),
                      "hard": sum(r["hard"] for r in about["rows"] if r["pilot"] == name)}
    return made


def tied(about, a, b):
    """Is the gap between these 2 pilots, home by home, too small to tell?"""
    last = round(about["minutes"] * 60 / about["tick_s"])
    got = {(r["home"], r["pilot"]): len(new_rooms(r, last)) for r in about["rows"]}
    gap = np.array([got[home, a] - got[home, b] for home, pilot in got if pilot == a], float)
    return bool(abs(gap.mean()) <= 1.96 * gap.std(ddof=1) / math.sqrt(len(gap)))


def shown_home(about):
    last = round(about["minutes"] * 60 / about["tick_s"])
    return next(str(r["home"]) for r in about["rows"] if new_rooms(r, last))


class View:
    """One top view of the home, with its corner at (x, y), drawn at so many pixels a metre."""

    def __init__(self, img, home, x, y, scale):
        self.d, self.home, self.x, self.y, self.scale = ImageDraw.Draw(img), home, x, y, scale

    def at(self, p):
        return self.x + p[0] * self.scale, self.y + (self.home["size"][1] - p[1]) * self.scale

    def rect(self, r, fill):
        (x0, y1), (x1, y0) = self.at(r[:2]), self.at(r[2:])
        self.d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=fill)

    def house(self, reached):
        w, h = self.home["size"]
        edge = 0.1
        self.rect((-edge, -edge, w + edge, h + edge), WALL)
        for k, rects in enumerate(self.home["rooms"]):
            for r in rects:
                self.rect(r, NEW if k in reached else FLOOR)
        for r in self.home["doors"]:
            self.rect(r, FLOOR)
        pieces = {tuple(p["rect"]) for p in self.home["furniture"]}
        for r in self.home["boxes"]:
            self.rect(r, TALL if tuple(r) in pieces else WALL)

    def trail(self, log, first, last, end, wide):
        for t in range(first, last):
            a, b, color = self.at(log[t]), self.at(log[t + 1]), RAMP[min(len(RAMP) - 1, t * len(RAMP) // end)]
            self.d.line((*a, *b), fill=color, width=wide)
            self.dot(b, wide / 2, color)

    def dot(self, c, r, fill, ring=None, width=0):
        self.d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=fill, outline=ring, width=width)

    def belfy(self, img, now, wide):
        r, c = self.home["radius"] * self.scale, self.at(now)
        over = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(over)
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=(106, 76, 226, 70), outline=BALLOON, width=wide)
        d.line((*c, c[0] + r * math.cos(now[2]), c[1] - r * math.sin(now[2])), fill=BALLOON, width=wide)
        img.paste(over, (0, 0), over)
        self.d = ImageDraw.Draw(img)

    def hits(self, log, last, r):
        for t in np.flatnonzero(log[:last + 1, 4]):
            self.dot(self.at(log[t]), r, HIT, "#ffffff", max(1, round(r / 4)))


def pill(d, x, y, s, size):
    f = font(size, True)
    wide = d.textlength(s, font=f)
    d.rounded_rectangle((x, y, x + wide + size * 1.2, y + size * 1.7), size * 0.85, fill=INK)
    d.text((x + size * 0.6, y + size * 0.85), s, font=f, fill="#ffffff", anchor="lm")


def rooms_text(n):
    return "1 new room" if n == 1 else f"{n} new rooms"


def legend(img, view, k, bumps, size, step, bar):
    """k is how many pixels were drawn for each one that's shown."""
    d, x, y = ImageDraw.Draw(img), view.x, view.y
    words = lambda s, dx, dy: d.text((x + dx, y + dy), s, font=font(size), fill=INK, anchor="lm")
    words("Her path", 0, size * 0.6)
    for i, color in enumerate(RAMP):
        d.rectangle((x + i * bar / len(RAMP), y + size * 1.4, x + (i + 1) * bar / len(RAMP) - 1, y + size * 2.1), fill=color)
    words("start", 0, size * 2.8)
    d.text((x + bar, y + size * 2.8), "10 min", font=font(size), fill=INK, anchor="rm")
    r, left = view.home["radius"] * view.scale, 2 * view.home["radius"] * view.scale + 14 * k
    row = size * 4.7 + r / 2
    view.d = d
    view.belfy(img, (*[(r) / view.scale, view.home["size"][1] - row / view.scale], 0.0), 2 * k)
    d = view.d
    words("Her balloon,", left, row - size * 0.62)
    words("true size", left, row + size * 0.62)
    row += r + step * 0.75
    d.rectangle((x + r - 15 * k, y + row - 15 * k, x + r + 15 * k, y + row + 15 * k), fill=NEW, outline=WALL, width=k)
    words("New room", left, row)
    row += step
    view.dot((x + r, y + row), 9 * k, HIT, "#ffffff", 2 * k)
    words(f"Hard bumps: {bumps}", left, row)
    row += step
    d.rectangle((x + r - 15 * k, y + row - 15 * k, x + r + 15 * k, y + row + 15 * k), fill=TALL)
    words("Tall furniture", left, row)


def picture(about, logs, out):
    k, key = 3, shown_home(about)
    home, mean, end = about["homes"][key], averages(about), round(about["minutes"] * 60 / about["tick_s"])
    rows = {r["pilot"]: r for r in about["rows"] if str(r["home"]) == key}
    img = Image.new("RGB", (1080 * k, 1350 * k), PAGE)
    d = ImageDraw.Draw(img)
    say = lambda x, y, s, size, bold=False, fill=INK: d.text((x * k, y * k), s, font=font(size * k, bold), fill=fill)
    pill(d, 40 * k, 28 * k, "SIMULATOR", 28 * k)
    say(262, 26, "The real Belfy hasn't flown yet", 32, fill=SOFT)
    say(38, 82, "5 pilots, the same home, 10 minutes", 56, True)
    wide, tall = home["size"]
    scale = min(300 / wide, 330 / tall)
    for i, name in enumerate(about["pilots"]):
        x, y = 40 + 350 * (i % 3), 186 + 552 * (i // 3)
        log, row, got = logs[f"{key}|{name}"], rows[name], new_rooms(rows[name], end)
        view = View(img, home, x * k, y * k, scale * k)
        view.house(got)
        view.trail(log, 0, len(log) - 1, end, 4 * k)
        view.belfy(img, log[-1], 3 * k)
        view.hits(log, end, 9 * k)
        d, m, under = view.d, mean[name], y + tall * scale + 14
        say(x, under, NAMES[name], 33, True)
        say(x, under + 40, f"{rooms_text(len(got))} here", 30)
        say(x, under + 82, f"100 homes: {m['mean']:.2f} average", 27, True)
        say(x, under + 115, f"({m['low']:.2f} to {m['high']:.2f})", 27, fill=SOFT)
        say(x, under + 148, f"left her room in {m['some']} of 100", 27, fill=SOFT)
    legend(img, View(img, home, 744 * k, 742 * k, scale * k), k, sum(r["hard"] for r in rows.values()), 28 * k, 52 * k, 270 * k)
    if tied(about, "wall", "forward"):
        for i, line in enumerate(("Over 100 homes,", "fixed wall and always", "forward are too", "close to call.")):
            say(744, 1100 + 38 * i, line, 28, True)
    say(40, 1290, "Only her nose sensor. Made-up homes, still air. In brackets: 95% range of the average.", 25, fill=SOFT)
    img.resize((1080, 1350), Image.LANCZOS).save(out)


class Film:
    """The film's frames. They must be asked for in order, because each trail only grows."""

    def __init__(self, about, logs):
        self.k, self.about, self.logs, self.key = 2, about, logs, shown_home(about)
        self.home, self.end = about["homes"][self.key], round(about["minutes"] * 60 / about["tick_s"])
        self.rows = {r["pilot"]: r for r in about["rows"] if str(r["home"]) == self.key}
        self.scale = min(440 / self.home["size"][0], 425 / self.home["size"][1])
        self.layers, self.drawn = {}, -1

    def spot(self, i):
        return 60 + 510 * (i % 2), 232 + 556 * (i // 2)

    def at(self, second):
        k, look = self.k, min(self.end, int(second / self.about["tick_s"] + 1e-6))
        img = Image.new("RGB", (1080 * k, 1920 * k), PAGE)
        d = ImageDraw.Draw(img)
        say = lambda x, y, s, size, bold=False, fill=INK, anchor="la": d.text((x * k, y * k), s, font=font(size * k, bold), fill=fill, anchor=anchor)
        pill(d, 60 * k, 60 * k, "SIMULATOR", 34 * k)
        say(60, 134, "5 pilots, the same home", 54, True)
        clock = min(int(second), self.about["minutes"] * 60)
        say(1020, 46, f"{clock // 60}:{clock % 60:02d}", 72, True, anchor="ra")
        say(1020, 148, f"{FASTER} times faster", 34, fill=SOFT, anchor="ra")
        for i, name in enumerate(self.about["pilots"]):
            x, y = self.spot(i)
            log, got = self.logs[f"{self.key}|{name}"], tuple(new_rooms(self.rows[name], look))
            had, layer = self.layers.get(name, (None, None))
            first = self.drawn
            if had != got:
                layer, first = Image.new("RGB", (round((self.home["size"][0] + 0.2) * self.scale * k), round((self.home["size"][1] + 0.2) * self.scale * k)), PAGE), 0
                View(layer, self.home, 0.1 * self.scale * k, 0.1 * self.scale * k, self.scale * k).house(got)
                self.layers[name] = got, layer
            inner = View(layer, self.home, 0.1 * self.scale * k, 0.1 * self.scale * k, self.scale * k)
            inner.trail(log, max(0, first), look, self.end, 4 * k)
            shown = layer.copy()
            inner.belfy(shown, log[look], 3 * k)
            inner.d = ImageDraw.Draw(shown)
            inner.hits(log, look, 10 * k)
            img.paste(shown, (x * k, y * k))
            under = y + (self.home["size"][1] + 0.2) * self.scale + 8
            say(x, under, NAMES[name], 38, True)
            say(x, under + 46, f"New rooms: {len(got)}", 38)
        self.drawn = look
        x, y = self.spot(5)
        bumps = sum(int(self.logs[f"{self.key}|{name}"][:look + 1, 4].sum()) for name in self.about["pilots"])
        legend(img, View(img, self.home, x * k, (y + 6) * k, self.scale * k), k, bumps, 34 * k, 62 * k, 380 * k)
        return img.resize((1080, 1920), Image.LANCZOS)

    def card(self):
        img = Image.new("RGB", (1080, 1920), PAGE)
        d, mean = ImageDraw.Draw(img), averages(self.about)
        say = lambda x, y, s, size, bold=False, fill=INK, anchor="la": d.text((x, y), s, font=font(size, bold), fill=fill, anchor=anchor)
        pill(d, 60, 100, "SIMULATOR", 40)
        say(60, 210, "That was 1 home.", 64, True)
        say(60, 292, "Here are all 100 homes.", 64, True)
        say(60, 396, "New rooms a trip, on average", 42, fill=SOFT)
        top = max(m["high"] for m in mean.values())
        for i, name in enumerate(self.about["pilots"]):
            m, y = mean[name], 500 + 200 * i
            say(60, y, NAMES[name], 46, True)
            say(1020, y, f"{m['mean']:.2f}", 52, True, anchor="ra")
            if m["mean"]:
                d.rounded_rectangle((60, y + 68, 60 + 640 * m["mean"] / top, y + 92), 4, fill="#257de0")
            if m["high"] > m["low"]:
                d.line((60 + 640 * m["low"] / top, y + 80, 60 + 640 * m["high"] / top, y + 80), fill=INK, width=5)
            say(1020, y + 66, f"{m['low']:.2f} to {m['high']:.2f}", 36, fill=SOFT, anchor="ra")
            say(60, y + 100, f"left her room in {m['some']} of 100 homes", 36, fill=SOFT)
        if tied(self.about, "wall", "forward"):
            say(60, 1500, "The last 2 are too close to call.", 44, True)
        say(60, 1560, "Black line: 95% range of the average", 36, fill=SOFT)
        say(60, 1660, "The real Belfy hasn't flown yet.", 60, True)
        say(60, 1752, "Made-up homes, still air, only her nose sensor.", 38, fill=SOFT)
        return img


def film(about, logs, out):
    made = Film(about, logs)
    run = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-threads", "1",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE, creationflags=0x40)
    for f in range(round(about["minutes"] * 60 / FASTER * FPS) + 1):
        run.stdin.write(made.at(f * FASTER / FPS).tobytes())
    last = made.card().tobytes()
    for _ in range(round(END_S * FPS)):
        run.stdin.write(last)
    run.stdin.close()
    if run.wait():
        raise SystemExit("ffmpeg stopped")


def main(argv):
    (about, logs), out = load(argv[0]), pathlib.Path(argv[1])
    if "--second" in argv:
        Film(about, logs).at(float(argv[argv.index("--second") + 1])).save(out)
    elif "--card" in argv:
        Film(about, logs).card().save(out)
    else:
        (film if out.suffix == ".mp4" else picture)(about, logs, out)


if __name__ == "__main__":
    main(sys.argv[1:])
