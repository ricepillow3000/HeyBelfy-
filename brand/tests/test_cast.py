import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

BRAND = Path(__file__).resolve().parents[1]
IMG = BRAND.parent / "site" / "img"
PAGE = cv2.imread(str(BRAND / "john-drawing-9.webp")).astype(np.float32)
NAMES = ["at-drums", "at-laptop", "belfy-crayon", "fish", "moon-window", "nikolai-face", "note", "penelope", "penelope-face", "phone", "phone-blank", "string"]


def art(path):
    pic = cv2.imread(str(path), cv2.IMREAD_UNCHANGED).astype(np.float32)
    solid = pic[..., 3:] / 255
    return pic[..., :3] * solid + np.float32([245, 251, 255]) * (1 - solid)


def beside(name, crop, scale, shift):
    x0, y0, x1, y1 = crop
    spot = np.float32([[1 / scale, 0, -shift[0] - x0], [0, 1 / scale, -shift[1] - y0]])
    mine = cv2.warpAffine(art(IMG / f"{name}.webp"), spot, (x1 - x0, y1 - y0))
    return [cv2.GaussianBlur(p.min(2), (0, 0), 1.2) for p in (mine, PAGE[y0:y1, x0:x1])]


FACE, SEAT, GIRL = (1, (-128, -195)), (0.984, (-487.8, -178.0)), (1, (-106, -738))


@pytest.mark.parametrize(
    "name, crop, place",
    [("nikolai-face", (150, 300, 220, 370), FACE), ("nikolai-face", (285, 295, 390, 355), FACE), ("at-laptop", (640, 210, 800, 280), SEAT), ("at-laptop", (620, 470, 740, 570), SEAT), ("penelope", (125, 750, 260, 850), GIRL), ("penelope", (190, 985, 300, 1065), GIRL)],
    ids=["nikolai's hair", "nikolai's eyes", "duncan's hair", "duncan's shirt", "penelope's hair", "penelope's dress"],
)
def test_the_crayon_strokes_are_johns_own(name, crop, place):
    mine, his = beside(name, crop, *place)
    same = np.corrcoef(mine.ravel(), his.ravel())[0, 1]
    assert same > 0.7, f"only {same:.2f} like John's page: use his real strokes from brand/cast.py, not a smooth trace"


@pytest.mark.parametrize(
    "name, page, scale, shift, part",
    [
        ("at-laptop", "11.webp", 0.205, (-98, 128), (690, 285, 990, 345)),
        ("at-laptop", "11.webp", 0.185, (-72, 141), (1450, 150, 1900, 500)),
        ("moon-window", "11.webp", 0.25, (-13, -61), (60, 250, 480, 636)),
        ("at-drums", "12.png", 0.3, (35, 78), (290, 190, 760, 528)),
    ],
    ids=["his stool", "his desk", "the night window", "his drums"],
)
def test_the_furniture_is_what_john_drew(name, page, scale, shift, part):
    his = cv2.imread(str(BRAND / f"john-drawing-{page}")).astype(np.float32)
    x0, y0, x1, y1 = part
    k = scale * 2.4
    mine = cv2.warpAffine(art(IMG / f"{name}.webp"), np.float32([[1 / k, 0, -shift[0] / scale - x0], [0, 1 / k, -shift[1] / scale - y0]]), (x1 - x0, y1 - y0), borderValue=(245, 251, 255))
    blue = [cv2.GaussianBlur(p.max(2) - p.min(2), (0, 0), 7) > 45 for p in (mine, his[y0:y1, x0:x1])]
    same = (blue[0] & blue[1]).sum() / (blue[0] | blue[1]).sum()
    assert same > 0.8, f"John: use these. Only {same:.2f} of the shape matches his page"


@pytest.mark.parametrize("name, scale, shift, part", [("fish", 0.4, (28.5, -138), (10, 435, 610, 725)), ("phone", 1, (-36, -38), (40, 44, 324, 412)), ("phone", 0.29, (50, -38), (10, 435, 610, 725))], ids=["the fish she sends", "her phone", "the fish on her phone"])
def test_the_phone_and_fish_are_the_ones_john_drew(name, scale, shift, part):
    his = cv2.imread(str(BRAND / "john-drawing-10.webp")).astype(np.float32)
    x0, y0, x1, y1 = part
    mine = cv2.warpAffine(art(IMG / f"{name}.webp"), np.float32([[1 / scale, 0, -shift[0] / scale - x0], [0, 1 / scale, -shift[1] / scale - y0]]), (x1 - x0, y1 - y0), borderValue=(245, 251, 255))
    blue = [cv2.GaussianBlur(p.max(2) - p.min(2), (0, 0), 7) > 45 for p in (mine, his[y0:y1, x0:x1])]
    if scale == 1:
        for p in blue:
            p[60:340, 36:235] = False
    same = (blue[0] & blue[1]).sum() / (blue[0] | blue[1]).sum()
    assert same > 0.8, f"John: this is the design for the phone and fish that I drew, use this. Only {same:.2f} of the shape matches his page"


@pytest.mark.parametrize(
    "name, box",
    [("nikolai-face", (30, 110, 80, 170)), ("at-laptop", (150, 40, 270, 90)), ("at-laptop", (140, 300, 230, 390)), ("penelope", (50, 45, 90, 75)), ("penelope", (85, 250, 185, 330))],
    ids=["nikolai's hair", "duncan's hair", "duncan's shirt", "penelope's hair", "penelope's dress"],
)
def test_no_white_paper_shows_through_the_shading(name, box):
    x0, y0, x1, y1 = box
    part = art(IMG / f"{name}.webp")[y0:y1, x0:x1]
    assert part.min(2).max() < 185, "John: I can still see the white"
    assert part.std((0, 1)).max() > 3, "flat paint: his crayon strokes must still show"


@pytest.mark.parametrize("name, middle, reach", [("nikolai-face", (180, 160), range(95, 130)), ("at-laptop", (215, 154), range(88, 116))], ids=["nikolai", "duncan"])
def test_the_face_outline_is_closed_all_the_way_round(name, middle, reach):
    pic = art(IMG / f"{name}.webp").max(2)
    open_at = [a for a in range(0, 181, 3) if min(pic[min(len(pic) - 1, int(middle[1] + r * np.sin(np.radians(a)))), int(middle[0] + r * np.cos(np.radians(a)))] for r in reach) > 120]
    assert not open_at, f"the outline has a hole at {open_at} degrees"


def test_the_people_wear_the_seals_own_colours():
    seal = (IMG / "belfy-small.svg").read_text(encoding="utf-8").upper()
    for name, spot, colour in [("nikolai-face", (0, 60, 60, 160), "141C33"), ("nikolai-face", (250, 170, 286, 180), "FF9DB8"), ("nikolai-face", (122, 170, 150, 180), "FF9DB8"), ("penelope", (60, 150, 140, 190), "FFFFFF"), ("nikolai-face", (150, 190, 180, 205), "FFFFFF"), ("at-laptop", (190, 190, 215, 215), "FFFFFF")]:
        assert f"#{colour}" in seal
        x0, y0, x1, y1 = spot
        want = np.float32([int(colour[i : i + 2], 16) for i in (4, 2, 0)])
        near = np.abs(art(IMG / f"{name}.webp")[y0:y1, x0:x1] - want).max(2) < 14
        assert near.mean() > 0.25, f"{name} is not in the seal's #{colour}"


@pytest.mark.parametrize(
    "name, colour, spots",
    [("at-drums", "blue shirt", [(70, 260, 100, 430), (278, 260, 300, 430)]), ("penelope", "purple dress", [(70, 240, 100, 350), (190, 240, 222, 350)])],
    ids=["duncan's shirt", "penelope's dress"],
)
def test_the_colour_spills_a_little_past_the_lines(name, colour, spots):
    pic = cv2.imread(str(IMG / f"{name}.webp"), cv2.IMREAD_UNCHANGED).astype(int)
    spill = 0
    for x0, y0, x1, y1 in spots:
        part = pic[y0:y1, x0:x1]
        spill += int(((part[..., 3] > 150) & (part[..., :3].max(2) - part[..., :3].min(2) > 60) & (part[..., :3].max(2) > 170)).sum())
    assert spill > 40, f"John: like I overcolored a little. The {colour} stops too neatly at its line"


def test_duncans_legs_stay_clear_of_the_desk():
    solid = cv2.imread(str(IMG / "at-laptop.webp"), cv2.IMREAD_UNCHANGED)[415:520, 290:420, 3] > 60
    empty = "".join("." if not column.any() else "#" for column in solid.T)
    assert re.match(r"#[#.]*#\.{6,}#", empty), "John: make sure duncan's legs do not look like they noclip through the table"


def test_duncan_has_two_legs_under_his_desk():
    pic = cv2.imread(str(IMG / "at-laptop.webp"), cv2.IMREAD_UNCHANGED)
    ink = (pic[..., 3] > 150) & (pic[..., :3].max(2) < 110)
    dark = ink[468:492, 270:390]
    rows = [int((np.diff(np.concatenate([[0], row.astype(int)])) == 1).sum()) for row in dark]
    assert np.median(rows) == 2, f"John: Duncan doesn't have legs. Lines found under the desk: {np.median(rows)}"
    assert not ink[530:, 270:390].any(), "John: make it look like his legs are hanging, like a little kid. They touch the floor"


@pytest.mark.parametrize("name, spot, across", [("at-laptop", (285, 400, 325, 455), 0), ("at-drums", (105, 415, 145, 540), 1), ("at-drums", (215, 415, 255, 540), 1)], ids=["at his desk", "left leg at the drums", "right leg at the drums"])
def test_duncans_legs_join_his_body(name, spot, across):
    x0, y0, x1, y1 = spot
    pic = cv2.imread(str(IMG / f"{name}.webp"), cv2.IMREAD_UNCHANGED)[y0:y1, x0:x1].astype(int)
    drawn = ((pic[..., 3] > 120) & (pic[..., :3].max(2) < 120)).any(across)
    drawn = drawn[drawn.argmax() :]
    assert drawn.all(), f"John: make it look like the legs are actually connected. {int((~drawn).sum())} empty steps between his shirt and his foot"


def test_the_notepad_seal_is_johns_seal_coloured_in_crayon():
    pic = cv2.imread(str(IMG / "belfy-crayon.webp"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    tummy = pic[300:370, 130:270]
    assert 1 < tummy[..., :3].std((0, 1)).max() < 14, "her tummy needs soft crayon strokes, not flat white and not grey scribble"
    assert tummy[..., :3].mean() > 238, "she is a white seal"
    for x, y in ((136, 168), (247, 168)):
        assert pic[y - 20 : y + 20, x - 14 : x + 14, :3].max(2).min() < 70, "her eyes moved"


def test_the_pictures_are_what_cast_draws(tmp_path):
    subprocess.run([sys.executable, str(BRAND / "cast.py"), str(tmp_path)], check=True, capture_output=True)
    assert sorted(p.stem for p in tmp_path.iterdir()) == NAMES
    for name in NAMES:
        assert np.abs(art(tmp_path / f"{name}.webp") - art(IMG / f"{name}.webp")).mean() < 1, f"{name} is not what brand/cast.py draws"


def test_every_character_picture_is_on_the_page():
    html = (IMG.parent / "index.html").read_text(encoding="utf-8")
    assert [n for n in NAMES if not re.search(rf'src="img/{n}\.webp"', html)] == []
