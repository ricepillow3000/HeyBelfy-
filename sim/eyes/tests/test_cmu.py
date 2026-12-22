import builtins
import os
import socket
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import cmu
import eyes

LIMIT = eyes.FEEL_LIMIT


def test_parse_reads_the_four_parts_of_the_file_name():
    assert cmu.parse("faces/an2i/an2i_left_sad_sunglasses.pgm") == ("an2i", "left", "sad", "sunglasses")
    assert cmu.parse(Path("x/at33_straight_neutral_open.pgm")) == ("at33", "straight", "neutral", "open")


def test_tally_fills_one_table_per_true_expression():
    rows = [
        ("straight", "sad", "sad", "sad", 0.0),
        ("straight", "sad", "neutral", "neutral", 0.1),
        ("left", "happy", "happy", "happy", 0.2),
        ("up", "neutral", "no_face", "no_face", 0.0),
    ]
    got = cmu.tally(rows)
    assert got["tables"]["sad"]["straight"] == {"happy": 0, "sad": 1, "neutral": 1, "no_face": 0}
    assert got["tables"]["happy"]["left"]["happy"] == 1
    assert got["tables"]["neutral"]["up"]["no_face"] == 1
    assert got["tables"]["sad"]["right"] == {"happy": 0, "sad": 0, "neutral": 0, "no_face": 0}


def test_sad_that_came_out_neutral_only_because_of_the_turn_limit_is_counted_per_pose():
    rows = [
        ("left", "sad", "neutral", "sad", LIMIT),
        ("left", "sad", "neutral", "sad", LIMIT + 0.2),
        ("left", "sad", "neutral", "sad", LIMIT - 0.01),
        ("left", "sad", "neutral", "neutral", LIMIT + 0.2),
        ("right", "sad", "sad", "sad", LIMIT + 0.2),
        ("right", "happy", "neutral", "happy", LIMIT + 0.2),
        ("up", "sad", "neutral", "sad", LIMIT),
    ]
    got = cmu.tally(rows)["sad_neutral_by_turn"]
    assert got == {"straight": 0, "left": 2, "right": 0, "up": 1}


def test_a_turned_sad_face_read_as_happy_is_a_bad_error_but_straight_is_not():
    rows = [
        ("left", "sad", "happy", "happy", 0.3),
        ("up", "sad", "happy", "happy", 0.3),
        ("right", "sad", "neutral", "neutral", 0.3),
        ("straight", "sad", "happy", "happy", 0.0),
        ("left", "neutral", "happy", "happy", 0.3),
    ]
    assert cmu.tally(rows)["turned_sad_happy"] == 2


class FakeEyes:
    def __init__(self):
        self.seen = []

    def sense(self, image):
        self.seen.append(image)
        return ("neutral", "facing", 0.0, 1.0, 2.0)

    def label(self, image):
        return "sad"

    def turn(self, image):
        return LIMIT


def make_folder(root):
    person = root / "an2i"
    person.mkdir(parents=True)
    grey = np.full((4, 5), 100, np.uint8)
    for name in (
        "an2i_left_sad_open.pgm",
        "an2i_straight_happy_sunglasses.pgm",
        "an2i_left_sad_open_2.pgm",
        "an2i_left_sad_open_4.pgm",
    ):
        cv2.imwrite(str(person / name), grey)
    (person / "an2i_right_sad_open.bad").write_bytes(b"junk")
    return root


def test_main_walks_the_folder_skips_bad_and_small_copies_and_prints_markdown(tmp_path, capsys):
    root = make_folder(tmp_path / "faces")
    fake = FakeEyes()
    cmu.main([str(root)], fake)
    out = capsys.readouterr().out
    assert len(fake.seen) == 2
    assert all(image.shape == (4, 5, 3) for image in fake.seen)
    assert "| pose | happy | sad | neutral | no_face |" in out
    assert "| left | 0 | 0 | 1 | 0 |" in out
    assert "128x120" in out and "not resized" in out
    assert "Sad came out neutral because of the turn limit" in out
    assert "left: 1" in out


def test_main_saves_nothing_and_never_touches_the_network(tmp_path, capsys, monkeypatch):
    root = make_folder(tmp_path / "faces")

    def refuse(*args, **kwargs):
        raise AssertionError("cmu must never save a file or touch the network")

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
        cmu.main([str(root)], FakeEyes())
    assert "| pose |" in capsys.readouterr().out
