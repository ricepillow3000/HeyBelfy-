import draw
import numpy as np
from PIL import Image

HOME = {"size": [4.0, 6.0], "rooms": [[[0, 0, 4, 3]], [[0, 3.1, 4, 6]]], "doors": [[1.5, 3, 2.5, 3.1]], "boxes": [[0, 3, 1.5, 3.1], [2.5, 3, 4, 3.1], [0, 0, 1, 1]],
        "furniture": [{"rect": [0, 0, 1, 1]}], "radius": 0.35}
ROW = {"path": [[0, 0, "~"], [50, 1, ">"], [70, 0, ">"], [90, 1, ">"]]}


def view():
    img = Image.new("RGB", (400, 600), draw.PAGE)
    return img, draw.View(img, HOME, 0, 0, 100)


def color(img, x, y):
    return "#%02x%02x%02x" % img.getpixel((round(x * 100), round((6 - y) * 100)))


def test_a_room_counts_once_and_only_after_she_is_in():
    assert [len(draw.new_rooms(ROW, t)) for t in (0, 49, 50, 100)] == [0, 0, 1, 1]


def test_a_wide_opening_is_not_a_new_room():
    assert draw.new_rooms({"path": [[0, 0, "~"], [5, 1, "="], [9, 0, "="], [12, 1, ">"]]}, 99) == []


def test_everything_is_drawn_where_it_was_saved():
    img, v = view()
    v.house([1])
    log = np.array([[3.0, 1.0, 0, 0, 0], [3.0, 2.0, 0, 0, 0], [2.0, 2.0, 0, 0, 1]])
    v.trail(log, 0, 2, 2, 6)
    v.hits(log, 2, 9)
    assert [color(img, *p) for p in ((3, 5), (3.5, 0.5), (0.5, 0.5), (0.5, 3.05), (2, 3.05))] == [draw.NEW, draw.FLOOR, draw.TALL, draw.WALL, draw.FLOOR]
    assert color(img, 3, 1.5) == draw.RAMP[0] and color(img, 2.5, 2) == draw.RAMP[5] and color(img, 2, 2) == draw.HIT


def test_her_balloon_is_drawn_true_to_size():
    img, v = view()
    v.house([])
    v.belfy(img, (2.0, 1.8, 0.0), 2)
    row = [x for x in range(400) if color(img, x / 100, 1.7) != draw.FLOOR]
    assert abs((row[-1] - row[0]) / 100 - 2 * (0.35 ** 2 - 0.1 ** 2) ** 0.5) < 0.03


def test_the_average_and_its_range():
    about = {"minutes": 10, "tick_s": 0.3, "pilots": ["wall"], "rows": [{"home": h, "pilot": "wall", "hard": 1, "path": ROW["path"] if h < 3 else [[0, 0, "~"]]} for h in range(12)]}
    got = draw.averages(about)["wall"]
    assert (got["mean"], got["some"], got["hard"], round(got["low"], 3), round(got["high"], 3)) == (0.25, 3, 12, 0.0, 0.506)


def test_a_tie_is_called_only_when_the_range_holds_zero():
    def flown(wins, losses):
        path = {True: ROW["path"], False: [[0, 0, "~"]]}
        return {"minutes": 10, "tick_s": 0.3, "rows": [{"home": h, "pilot": p, "path": path[h < wins if p == "wall" else h >= 100 - losses]} for h in range(100) for p in ("wall", "forward")]}

    assert draw.tied(flown(12, 10), "wall", "forward") and not draw.tied(flown(40, 5), "wall", "forward")
