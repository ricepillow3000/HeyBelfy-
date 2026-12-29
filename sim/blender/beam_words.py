"""Writes the few words on a beam film. film() gives every finished picture, for make_beam_film.py to save and for check_beams.py to look for in the saved video.

A card shows her speed, the distance ahead and one short line. A small steady line says it is a simulator, and how much faster than real the film runs.
The first OPENING pictures also tell a stranger what the beam is, and the next LEGEND pictures which sensor she has and which is coming. The end card stays for ENDING pictures.
The distance has the color of her beam. Sizes are in thousandths of the picture's short side, so a wide and a tall picture read the same on a phone.
"""
import itertools
import pathlib
import textwrap

import beam_story as story
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from plan_house import floor_plan_credit

FONT = pathlib.Path(__file__).resolve().parents[2] / "site" / "fonts" / "Figtree.ttf"
OPENING, LEGEND, FADE, ENDING, MELT = 60, 96, 8, 90, 12
STRANGER = "Her nose sensor sees what's ahead."
WHITE, SOFT, GLASS = (255, 255, 255), (214, 219, 230), (16, 20, 32)
LAYOUTS = {
    True: {"steady": (0.04, 0.06, 28, "l"), "card": (0.5, 0.885, 1230, 150), "speed": (-458, 0), "ahead": (-170, 0), "doing": (297, 0, 46), "rules": [(-315, -45, -315, 45), (-20, -45, -20, 45)],
           "number": (76, 26, 50), "opening": (0.5, 0.06, 44, 1), "legend": (0.96, 0.06, 28, [(0, 0), (560, 0)], 1110, 62), "ending": ([(-460, -120), (0, -120), (460, -120)], 180, 38, 150, 50), "credit": (0.93, 28, 99)},
    False: {"steady": (0.5, 0.155, 36, "m"), "card": (0.5, 0.688, 800, 290), "speed": (-200, -58), "ahead": (200, -58), "doing": (0, 88, 50), "rules": [(0, -105, 0, -10), (-340, 32, 340, 32)],
            "number": (100, 32, 64), "opening": (0.5, 0.222, 52, 2), "legend": (0.88, 0.222, 36, [(0, -32), (0, 32)], 740, 144), "ending": ([(0, -415), (0, -175), (0, 65)], 165, 42, 250, 50), "credit": (0.735, 30, 44)},
}


def font(size, weight=700):
    face = ImageFont.truetype(FONT, max(1, round(size)))
    face.set_variation_by_axes([weight])
    return face


class Page:
    """One layer of words over a picture. Everything on it can fade together."""

    def __init__(self, picture):
        self.picture, self.unit = picture, min(picture.size) / 1000 / (1.08 if picture.width > picture.height else 1)
        self.layer = Image.new("RGBA", picture.size)
        self.draw = ImageDraw.Draw(self.layer)

    def write(self, x, y, words, size, color=WHITE, weight=700, anchor="mm"):
        self.draw.text((x, y), words, (*color, 255), font(size * self.unit, weight), anchor=anchor)

    def glass(self, x, y, wide, tall, shade=150):
        """A dark see-through card with the picture blurred behind it."""
        half = wide * self.unit / 2, tall * self.unit / 2
        box = tuple(round(v) for v in (x - half[0], y - half[1], x + half[0], y + half[1]))
        smooth = 3
        mask = Image.new("L", ((box[2] - box[0]) * smooth, (box[3] - box[1]) * smooth))
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), min(mask.height / 2, 44 * self.unit * smooth), 255)
        mask = mask.resize((box[2] - box[0], box[3] - box[1]), Image.Resampling.LANCZOS)
        behind = self.picture.crop(box).filter(ImageFilter.GaussianBlur(14 * self.unit)).convert("RGBA")
        behind.alpha_composite(Image.new("RGBA", behind.size, (*GLASS, shade)))
        self.layer.paste(behind, box[:2], mask)

    def onto(self, share=1.0):
        layer = self.layer
        if share < 1:
            layer = layer.copy()
            layer.putalpha(ImageChops.multiply(layer.getchannel("A"), Image.new("L", layer.size, round(255 * share))))
        return Image.alpha_composite(self.picture.convert("RGBA"), layer).convert("RGB")


def steady_line(page, look, words):
    across, down, size, side = look["steady"]
    wide = font(size * page.unit, 600).getlength(words) + 2 * size * page.unit
    x, y = across * page.picture.width + (wide / 2 if side == "l" else 0), down * page.picture.height
    page.glass(x, y, wide / page.unit, 62 if side == "l" else 1.9 * size, 120)
    page.write(x, y, words, size, WHITE, 600)


def opening(page, look, words):
    across, down, size, rows = look["opening"]
    x, y, middle = across * page.picture.width, down * page.picture.height, len(words) // 2
    cut = words.index(" ", middle - 2) if rows == 2 else len(words)
    lines = [line for line in (words[:cut], words[cut + 1:]) if line]
    page.glass(x, y, max(font(size * page.unit).getlength(line) for line in lines) / page.unit + 1.6 * size, (0.5 + 1.2 * rows) * size, 120)
    for k, line in enumerate(lines):
        page.write(x, y + (k - (len(lines) - 1) / 2) * 1.2 * size * page.unit, line, size)


def small_beam(page, x, y, solid):
    """A small picture of a beam: whole with a light at its end for the sensor she has, dashed for the one that is coming."""
    long, half = 66 * page.unit, 3.2 * page.unit
    color = (*(round(255 * c ** 0.45) for c in story.glow(1.4)), 255)
    for a, b in [(0, 1)] if solid else [(k / 4, (k + 0.55) / 4) for k in range(4)]:
        page.draw.rounded_rectangle((x + a * long, y - half, x + b * long, y + half), half, color)
    if solid:
        page.draw.ellipse((x + long - 3 * half, y - 3 * half, x + long + 3 * half, y + 3 * half), color)


def legend(page, look, rows):
    right, down, size, spots, wide, tall = look["legend"]
    left, middle = right * page.picture.width - wide * page.unit, down * page.picture.height
    page.glass(left + wide * page.unit / 2, middle, wide, tall, 120)
    for (dx, dy), (works, name, when) in zip(spots, rows):
        x, y = left + (dx + 34) * page.unit, middle + dy * page.unit
        small_beam(page, x, y, works)
        x += 96 * page.unit
        page.write(x, y, name, size, WHITE, 700, "lm")
        page.write(x + font(size * page.unit, 700).getlength(name) + 0.4 * size * page.unit, y, when, size, SOFT, 500, "lm")


def numbers(page, look, said, color):
    middle = look["card"][0] * page.picture.width, look["card"][1] * page.picture.height
    page.glass(*middle, *look["card"][2:])
    big, small, word = look["number"]
    for name, caption, tint in (("speed", "cm a second", WHITE), ("ahead", "reading" if said["ahead"] == "lost" else "ahead", color)):
        x, y = (middle[k] + look[name][k] * page.unit for k in (0, 1))
        page.write(x, y - 0.2 * big * page.unit, said[name], word if said[name] == "lost" else big, tint)
        page.write(x, y + 0.62 * big * page.unit, caption, small, SOFT, 500)
    dx, dy, size = look["doing"]
    page.write(middle[0] + dx * page.unit, middle[1] + dy * page.unit, said["doing"], size)
    for x0, y0, x1, y1 in look["rules"]:
        page.draw.line([(middle[0] + x * page.unit, middle[1] + y * page.unit) for x, y in ((x0, y0), (x1, y1))], (*WHITE, 60), max(1, round(2 * page.unit)))


def write(raw, flight, at, k, speed):
    """The k-th picture of the film with the words and numbers of one saved moment on it."""
    picture = Image.fromarray(raw)
    look, page, read = LAYOUTS[picture.width > picture.height], Page(picture), story.hit(flight.sensors[0], story.step_of(at))
    steady_line(page, look, story.steady(speed))
    numbers(page, look, story.words(flight, at), SOFT if read is None else tuple(round(255 * (0.35 + 0.65 * c ** 0.45)) for c in story.glow(read)))
    done, last = page.onto(), OPENING + LEGEND
    if k < last:
        page = Page(done)
        if k < OPENING:
            opening(page, look, STRANGER)
        else:
            legend(page, look, story.legend(flight))
        done = page.onto(min(1, ((OPENING - k) if k < OPENING else min(k - OPENING + 1, last - k)) / FADE))
    return np.asarray(done)


def close(raw, lines, credit):
    """The end card: the counts from the table over the last picture, blurred and dark, with thanks for the floor plan when the home has one."""
    picture = Image.fromarray(raw)
    look, shade = LAYOUTS[picture.width > picture.height], ImageEnhance.Brightness(picture.filter(ImageFilter.GaussianBlur(min(picture.size) / 60))).enhance(0.32)
    page, (spots, big, small, gap, line) = Page(shade), look["ending"]
    steady_line(page, look, "Simulator")
    x, y = picture.width / 2, picture.height * (0.5 if picture.width > picture.height else 0.47)
    for (dx, dy), (number, words) in zip(spots, lines):
        page.write(x + dx * page.unit, y + dy * page.unit, number, big)
        page.write(x + dx * page.unit, y + dy * page.unit + 0.68 * big * page.unit, words, small, SOFT, 500)
    page.write(x, y + gap * page.unit + 40 * page.unit, lines[-1][1], line)
    down, size, wide = look["credit"]
    for k, row in enumerate(textwrap.wrap(credit, wide)):
        page.write(x, down * picture.height + 1.3 * k * size * page.unit, row, size, SOFT, 500)
    return np.asarray(page.onto())


def film(raws, flight, table, stretches, speed):
    """Every picture Blender drew next to the finished one, with its words on it. Then the end card, which has no drawing of its own."""
    for k, (raw, at) in enumerate(itertools.zip_longest(raws, story.held(stretches, speed))):
        if raw is None or at is None:
            raise SystemExit("Blender didn't draw one picture for every moment")
        done = write(raw, flight, at, k, speed)
        yield raw, done
    card = close(raw, story.ending(table), floor_plan_credit(flight.home))
    for k in range(ENDING):
        share = min(1, (k + 1) / MELT)
        yield None, (done * (1 - share) + card * share).round().astype(np.uint8)
