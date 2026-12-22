import builtins
import os
import socket
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import control


def test_scale_is_cmu_median_over_london_median():
    assert control.scale_of([20, 30, 40], [60, 80, 100]) == pytest.approx(30 / 80)
    assert control.scale_of([10, 10], [20, 40]) == pytest.approx(10 / 30)


def test_cmu_like_is_grey_three_channels_and_shrunk():
    rng = np.random.default_rng(0)
    image = rng.integers(0, 255, (100, 80, 3), dtype=np.uint8)
    got = control.cmu_like(image, 0.5)
    assert got.shape == (50, 40, 3)
    assert got.dtype == np.uint8
    assert (got[:, :, 0] == got[:, :, 1]).all() and (got[:, :, 1] == got[:, :, 2]).all()
    grey = cv2.cvtColor(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    assert (got == cv2.resize(grey, (40, 50), interpolation=cv2.INTER_AREA)).all()


def test_cmu_like_never_makes_an_empty_picture():
    assert control.cmu_like(np.zeros((10, 10, 3), np.uint8), 0.001).shape == (1, 1, 3)


def test_tally_counts_happy_neutral_and_found():
    rows = [
        ("happy", "happy"),
        ("happy", "neutral"),
        ("happy", "no_face"),
        ("neutral", "neutral"),
        ("neutral", "neutral"),
        ("neutral", "sad"),
    ]
    got = control.tally(rows)
    assert got == {"happy": (1, 3), "neutral": (2, 3), "found": (5, 6)}


def test_row_text_has_counts_and_percent():
    assert control.row_text("full-size", {"happy": (1, 4), "neutral": (2, 3), "found": (5, 6)}) == (
        "| full-size | 1/4 (25.0%) | 2/3 (66.7%) | 5/6 (83.3%) |"
    )


class FakeEyes:
    def __init__(self):
        self.seen = []

    def find(self, image):
        return image, np.array([0.0, 0.0, 0.0, image.shape[0] / 2])

    def sense(self, image):
        self.seen.append(image)
        return ("happy", "facing", 0.0, 1.0, 2.0)


def make_cmu(root):
    person = root / "an2i"
    person.mkdir(parents=True)
    grey = np.full((40, 50), 100, np.uint8)
    for name in (
        "an2i_straight_happy_open.pgm",
        "an2i_straight_neutral_open.pgm",
        "an2i_left_sad_open.pgm",
        "an2i_straight_happy_open_2.pgm",
    ):
        cv2.imwrite(str(person / name), grey)
    (person / "an2i_straight_sad_open.bad").write_bytes(b"junk")
    return root


def make_london(root):
    root.mkdir(parents=True)
    photos = []
    for person in ("p01", "p02", "p03", "p04"):
        for kind, truth in (("neutral", "neutral"), ("smiling", "happy")):
            path = root / f"{person}_{kind}.jpg"
            size = (60, 50, 3) if person in ("p01", "p02") else (100, 80, 3)
            cv2.imwrite(str(path), np.full(size, 120, np.uint8))
            photos.append((path, truth, None))
    return photos


def test_main_prints_medians_scale_and_both_rows(tmp_path, capsys):
    cmu_root = make_cmu(tmp_path / "faces")
    london = make_london(tmp_path / "london")
    fake = FakeEyes()
    control.main([str(cmu_root)], fake, london)
    out = capsys.readouterr().out
    assert "CMU straight median face height: 20.0" in out
    assert "London held-out median face height: 50.0" in out
    assert "scale: 0.400" in out
    assert "| photos | happy read as happy | neutral read as neutral | face found |" in out
    assert "| full-size | 2/2 (100.0%) | 0/2 (0.0%) | 4/4 (100.0%) |" in out
    assert "| CMU-like | 2/2 (100.0%) | 0/2 (0.0%) | 4/4 (100.0%) |" in out
    small = [image for image in fake.seen if image.shape == (40, 32, 3)]
    assert len(small) == 4


def test_main_uses_only_the_held_out_upper_half_of_people(tmp_path, capsys):
    cmu_root = make_cmu(tmp_path / "faces")
    london = make_london(tmp_path / "london")
    fake = FakeEyes()
    control.main([str(cmu_root)], fake, london)
    assert len(fake.seen) == 8
    assert all(image.shape in ((100, 80, 3), (40, 32, 3)) for image in fake.seen)


def test_main_saves_nothing_and_never_touches_the_network(tmp_path, capsys, monkeypatch):
    cmu_root = make_cmu(tmp_path / "faces")
    london = make_london(tmp_path / "london")

    def refuse(*args, **kwargs):
        raise AssertionError("control must never save a file or touch the network")

    with monkeypatch.context() as patch:
        for owner, name in (
            (socket.socket, "connect"),
            (builtins, "open"),
            (os, "open"),
            (cv2, "imwrite"),
            (np, "save"),
            (Path, "write_bytes"),
            (Path, "write_text"),
        ):
            patch.setattr(owner, name, refuse)
        control.main([str(cmu_root)], FakeEyes(), london)
    assert "| full-size |" in capsys.readouterr().out
