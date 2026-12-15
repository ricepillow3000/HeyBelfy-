import os
import re
import socket
import sys
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import body
import fetch

HERE = Path(__file__).resolve().parent
GUARD = {"on": False}
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC | os.O_EXCL


def watch_writes(event, args):
    if GUARD["on"] and event == "open":
        mode, flags = args[1], args[2]
        if (isinstance(mode, str) and set(mode) & set("wax+")) or (isinstance(flags, int) and flags & WRITE_FLAGS):
            raise AssertionError(f"body must never write a file without --gallery: {args[0]}")


sys.addaudithook(watch_writes)

HEADER = "ImageID,half,Author,License,OriginalLandingURL,Kind,Label,XMin,XMax,YMin,YMax,IsOccluded,IsTruncated"
P1 = (0.1, 0.5, 0.1, 0.9)
P2 = (0.6, 0.9, 0.2, 0.8)
P5 = (0.1, 0.4, 0.1, 0.5)
ROWS = [
    ("a", "lower", "person", P1),
    ("b", "lower", "person", P2),
    ("c", "upper", "person", P1),
    ("c", "upper", "ignore", (0.75, 0.95, 0.05, 0.35)),
    ("d", "upper", "person", P2),
    ("d", "upper", "person", P5),
]
KEYS = {"a": 1, "b": 2, "c": 3, "d": 4}
NANO = {
    1: [(0.1, 0.1, 0.5, 0.9, 0.7), (0.7, 0.75, 0.8, 0.9, 0.3)],
    2: [(0.6, 0.2, 0.9, 0.8, 0.6)],
    3: [(0.1, 0.1, 0.5, 0.9, 0.5), (0.6, 0.1, 0.7, 0.3, 0.8)],
    4: [(0.6, 0.2, 0.9, 0.8, 0.9), (0.1, 0.1, 0.4, 0.5, 0.75)],
}
MP = {3: [(0.8, 0.1, 0.9, 0.3, 0.99)]}
FACES = {2: [(0.7, 0.4, 0.8, 0.6)], 4: [(0.7, 0.4, 0.8, 0.6)]}


class FakeFinder:
    def __init__(self, script):
        self.script = script

    def find(self, image):
        height, width = image.shape[:2]
        return [(a * width, b * height, (c - a) * width, (d - b) * height, s) for a, b, c, d, s in self.script.get(height - 80, [])]


def fake_faces(image):
    height, width = image.shape[:2]
    return [(a * width, b * height, (c - a) * width, (d - b) * height) for a, b, c, d in FACES.get(height - 80, [])]


def make_data(root, block=0, width=100):
    (root / "images").mkdir(parents=True)
    lines = [HEADER]
    for image_id, half, kind, (x0, x1, y0, y1) in ROWS:
        lines.append(f"{image_id},{half},Łukasz,https://creativecommons.org/licenses/by/2.0/,https://example.com/{image_id},{kind},Person,{x0},{x1},{y0},{y1},0,0")
    (root / "people2.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for image_id, key in KEYS.items():
        image = np.full((80 + key, width, 3), 120, np.uint8)
        if block:
            rows, cols = np.indices(image.shape[:2]) // block
            image[(rows + cols) % 2 == 0] = 255
            image[(rows + cols) % 2 == 1] = 0
        cv2.imwrite(str(root / "images" / f"{image_id}.jpg"), image)
    return root


def run(root, extra=()):
    finders = {"nano": FakeFinder(NANO), "mp": FakeFinder(MP)}
    body.main([str(root), *extra], finders, fake_faces)


def test_found_needs_each_center_inside_the_other_box():
    person = (10, 10, 40, 40)
    assert body.found(person, [(12, 12, 36, 36, 0.9)], 0.5)
    assert not body.found(person, [(40, 40, 40, 40, 0.9)], 0.5)
    assert not body.found(person, [(0, 0, 100, 5, 0.9)], 0.5)
    assert not body.found(person, [(12, 12, 36, 36, 0.4)], 0.5)
    assert not body.found((10, 10, 100, 100), [(12, 12, 10, 10, 0.9)], 0.5)


def test_found_is_not_one_sided():
    assert not body.found((10, 10, 40, 40), [(20, 20, 100, 100, 0.9)], 0.5)
    assert not body.found((0, 0, 100, 100), [(10, 10, 20, 20, 0.9)], 0.5)


def test_a_finder_box_that_finds_nobody_is_a_false_find():
    people = [(10, 10, 40, 40)]
    boxes = [(10, 10, 40, 40, 0.9), (70, 70, 10, 10, 0.9), (80, 80, 10, 10, 0.2)]
    assert body.false_finds(people, boxes, 0.5) == 1
    assert body.false_finds(people, boxes, 0.1) == 2


def test_a_finder_box_centered_on_an_ignore_region_is_not_a_false_find():
    people = [(10, 10, 40, 40)]
    ignores = [(60, 60, 30, 30)]
    assert body.false_finds(people, [(70, 70, 10, 10, 0.9)], 0.5, ignores) == 0
    assert body.false_finds(people, [(10, 70, 10, 10, 0.9)], 0.5, ignores) == 1


def test_ignore_regions_only_look_at_the_finder_box_center():
    people = [(10, 10, 40, 40)]
    assert body.false_finds(people, [(70, 70, 10, 10, 0.9)], 0.5, [(60, 60, 100, 100)]) == 0
    assert body.false_finds(people, [(30, 30, 100, 100, 0.9)], 0.5, [(60, 60, 10, 10)]) == 1


def test_a_face_center_inside_the_box_makes_the_person_not_face_hidden():
    person = (10, 10, 40, 40)
    assert not body.face_hidden(person, [(20, 20, 10, 10)])
    assert body.face_hidden(person, [(45, 45, 20, 20)])
    assert body.face_hidden(person, [])
    assert body.face_hidden(person, [(30, 30, 100, 100)])
    assert not body.face_hidden(person, [(12, 12, 6, 6)])
    assert not body.face_hidden(person, [(-10, -10, 80, 80)])


def photo(hidden_found, false_scores=()):
    people = [((10, 10, 40, 40), True)]
    boxes = [(10, 10, 40, 40, hidden_found)] + [(70, 70, 10, 10, s) for s in false_scores]
    return people, boxes, []


def test_cutoff_is_the_highest_one_with_the_best_hidden_recall_and_few_false_finds():
    photos = [photo(0.7, [0.3]), photo(0.6)]
    assert body.pick_cutoff(photos) == 0.6


def test_cutoff_picking_uses_only_the_photos_it_is_given():
    lower = [photo(0.7, [0.3]), photo(0.6)]
    upper = [photo(0.5, [0.8]), photo(0.5, [0.8])]
    assert body.pick_cutoff(lower) == 0.6
    assert body.pick_cutoff(upper) == 0.95


def test_cutoff_allows_one_false_find_per_ten_photos_and_no_more():
    twenty = [photo(0.5) for _ in range(20)]
    two = [photo(0.5, [0.6]) if i < 2 else twenty[i] for i in range(20)]
    three = [photo(0.5, [0.6]) if i < 3 else twenty[i] for i in range(20)]
    assert body.pick_cutoff(two) == 0.5
    assert body.pick_cutoff(three) == 0.95


def test_report_row_on_a_tiny_set(tmp_path, capsys):
    run(make_data(tmp_path / "data"))
    out = capsys.readouterr().out
    rows = {cells[0]: cells for cells in ([c.strip() for c in line.strip("|").split("|")] for line in out.splitlines() if line.startswith("|"))}
    nano = rows["nano"]
    assert nano[:5] == ["nano", "0.70", "1/2 (50.0%)", "2/3 (66.7%)", "0.50"]
    assert re.fullmatch(r"\d+\.\d", nano[5])
    assert nano[6:] == ["2", "3", "2"]
    mp = rows["mp"]
    assert mp[1:5] == ["0.95", "0/2 (0.0%)", "0/3 (0.0%)", "0.00"]
    assert "Open Images V5 validation, CC BY 2.0 photos, split by photographer: cutoff picked on the lower half, scored on the upper half." in out


def refuse(*_args, **_kwargs):
    raise AssertionError("body must never save a file or touch the network without --gallery")


def listing(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def test_main_without_gallery_saves_nothing_and_never_touches_the_network(tmp_path, capsys, monkeypatch):
    root = make_data(tmp_path / "data")
    before = listing(tmp_path)
    GUARD["on"] = True
    try:
        with monkeypatch.context() as patch:
            for owner, name in (
                (socket.socket, "connect"),
                (cv2, "imwrite"),
                (np, "save"),
            ):
                patch.setattr(owner, name, refuse)
            run(root)
    finally:
        GUARD["on"] = False
    assert listing(tmp_path) == before
    assert "| finder |" in capsys.readouterr().out


def open_and_write(path):
    with open(path, "w") as handle:
        handle.write("x")


def test_the_write_guard_catches_every_kind_of_write(tmp_path):
    GUARD["on"] = True
    try:
        for attempt in (
            lambda: open_and_write(tmp_path / "a"),
            lambda: (tmp_path / "b").open("w"),
            lambda: (tmp_path / "c").write_text("x"),
            lambda: os.open(tmp_path / "d", os.O_WRONLY | os.O_CREAT),
        ):
            with pytest.raises(AssertionError):
                attempt()
    finally:
        GUARD["on"] = False
    assert listing(tmp_path) == []


def test_gallery_writes_only_blurred_pngs_into_its_folder(tmp_path, capsys, monkeypatch):
    root = make_data(tmp_path / "data", block=6, width=640)
    gallery = tmp_path / "gallery"
    saved = []
    real_imwrite = cv2.imwrite

    def spy(path, image, *args):
        saved.append(Path(path))
        return real_imwrite(path, image, *args)

    monkeypatch.setattr(cv2, "imwrite", spy)
    run(root, ["--gallery", str(gallery)])
    capsys.readouterr()
    assert {p.parent for p in saved} == {gallery}
    assert sorted(re.fullmatch(r"\d{4}-pod10-HB-176-(\w)\.png", p.name).group(1) for p in saved) == ["c", "d"]
    image = cv2.imread(str(gallery / saved[0].name))
    assert image.shape[:2] == (83, 640)
    sharp = cv2.imread(str(root / "images" / "c.jpg"))
    assert image[-8:, -80:].std() < sharp[-8:, -80:].std() / 4
    assert (image == (255, 255, 255)).all(axis=2).any()
    assert (image == (0, 255, 0)).all(axis=2).any()
    assert (image == (0, 165, 255)).all(axis=2).any()


def test_mediapipe_body_circle_becomes_a_box_around_the_hip_middle():
    assert body.body_box((100.0, 50.0), (100.0, 20.0)) == (70.0, 20.0, 60.0, 60.0)
    assert body.body_box((10.0, 10.0), (13.0, 14.0)) == (5.0, 5.0, 10.0, 10.0)


def test_mediapipe_anchors_are_the_ssd_grid():
    anchors = body.person_anchors()
    assert anchors.shape == (2254, 2)
    assert np.allclose(anchors[0], (0.5 / 28, 0.5 / 28))
    assert np.allclose(anchors[-1], (6.5 / 7, 6.5 / 7))
    assert np.allclose(anchors[1568], (0.5 / 14, 0.5 / 14))


def test_nanodet_decode_gives_the_exact_box_for_one_hot_anchor():
    outs = []
    for cells in (52 * 52, 26 * 26, 13 * 13):
        outs.append(np.zeros((1, cells, 80), np.float32))
    for cells in (52 * 52, 26 * 26, 13 * 13):
        outs.append(np.zeros((1, cells, 32), np.float32))
    anchor = 3 * 52 + 4
    outs[0][0, anchor, 0] = 0.5
    for side, bin_ in enumerate((1, 2, 3, 4)):
        outs[3][0, anchor, side * 8 : side * 8 + 8] = [50.0 if i == bin_ else 0.0 for i in range(8)]
    got = body.decode_nanodet(outs, 832, 416)
    assert len(got) == 1
    assert np.allclose(got[0], (55.0, 11.5, 64.0, 48.0, 0.5))


def test_mediapipe_decode_turns_hip_and_circle_keypoints_into_the_person_box():
    anchors = body.person_anchors()
    anchor = 1778
    boxes = np.zeros((1, 2254, 12), np.float32)
    scores = np.full((1, 2254, 1), -100.0, np.float32)
    scores[0, anchor, 0] = 10.0
    for slot, target in ((4, (0.5, 0.5)), (6, (0.5, 0.25))):
        boxes[0, anchor, slot : slot + 2] = (np.array(target) - anchors[anchor]) * 224
    got = body.decode_person([scores, boxes], 448, 448, np.array([0, 0]))
    assert len(got) == 1
    assert np.allclose(got[0][:4], (112.0, 112.0, 224.0, 224.0), atol=1e-3)
    assert got[0][4] == pytest.approx(0.99995, abs=1e-5)


def test_mediapipe_box_is_clipped_to_the_picture():
    anchors = body.person_anchors()
    anchor = 1778
    boxes = np.zeros((1, 2254, 12), np.float32)
    scores = np.full((1, 2254, 1), -100.0, np.float32)
    scores[0, anchor, 0] = 10.0
    for slot, target in ((4, (0.5, 0.9)), (6, (0.5, 0.4))):
        boxes[0, anchor, slot : slot + 2] = (np.array(target) - anchors[anchor]) * 224
    got = body.decode_person([scores, boxes], 224, 224, np.array([0, 0]))
    assert np.allclose(got[0][:4], (0.0, 89.6, 224.0, 134.4), atol=1e-2)


@pytest.fixture(scope="module")
def real_finders():
    fetch.main()
    return body.NanoDet(), body.MediaPipePerson()


@pytest.mark.parametrize("which", [0, 1])
def test_real_finders_find_a_person_whose_center_is_in_the_picture(real_finders, which):
    image = cv2.imread(str(HERE / "away.jpg"))
    height, width = image.shape[:2]
    boxes = real_finders[which].find(image)
    assert any(0 <= x + w / 2 <= width and 0 <= y + h / 2 <= height for x, y, w, h, _ in boxes)


def test_mediapipe_decode_on_a_wide_picture_uses_the_padding_and_clips_to_both_sides():
    anchors = body.person_anchors()
    anchor = 1778
    boxes = np.zeros((1, 2254, 12), np.float32)
    scores = np.full((1, 2254, 1), -100.0, np.float32)
    scores[0, anchor, 0] = 10.0
    for slot, target in ((4, (0.5, 0.7)), (6, (0.5, 0.45))):
        boxes[0, anchor, slot : slot + 2] = (np.array(target) - anchors[anchor]) * 224
    got = body.decode_person([scores, boxes], 640, 400, np.array([0, 120]))
    assert np.allclose(got[0][:4], (160.0, 168.0, 320.0, 232.0), atol=1e-2)
