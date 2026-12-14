import ast
import builtins
import socket
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import eyes
import fetch

HERE = Path(__file__).resolve().parent
EYES_DIR = HERE.parent

OFFICIAL_SCORES = {
    "happy.jpg": [-2.5585, -0.6752, -2.0877, 10.2562, -0.7569, 1.2988, -4.4912],
    "neutral.jpg": [-4.2049, -3.0765, -3.7312, 4.3356, 6.9917, -3.0371, 2.5103],
}


@pytest.fixture(scope="module")
def seeing():
    fetch.main()
    return eyes.Eyes()


def photo(name):
    return cv2.imread(str(HERE / name))


def test_every_feeling_maps_to_a_real_label():
    assert set(eyes.TO_LABEL) == set(eyes.FEELINGS)
    assert len(eyes.FEELINGS) == 7
    assert set(eyes.TO_LABEL.values()) <= set(eyes.LABELS) - {"no_face"}


def test_plain_gray_image_has_no_face(seeing):
    gray = np.full((480, 640, 3), 128, np.uint8)
    assert seeing.label(gray) == "no_face"
    assert seeing.feeling(gray) is None
    assert seeing.scores(gray) is None


def test_smiling_photo_is_happy(seeing):
    assert seeing.label(photo("happy.jpg")) == "happy"


def test_neutral_photo_is_neutral(seeing):
    assert seeing.label(photo("neutral.jpg")) == "neutral"


@pytest.mark.parametrize("name", OFFICIAL_SCORES)
def test_raw_scores_match_the_official_opencv_zoo_code(seeing, name):
    assert np.allclose(seeing.scores(photo(name)), OFFICIAL_SCORES[name], atol=1e-2)


def test_reading_never_saves_or_touches_the_network(seeing, monkeypatch):
    image = photo("happy.jpg")

    def refuse(*args, **kwargs):
        raise AssertionError("eyes must never save a photo or touch the network")

    with monkeypatch.context() as patch:
        for owner, name in (
            (socket.socket, "connect"),
            (builtins, "open"),
            (cv2, "imwrite"),
            (cv2, "FileStorage"),
            (cv2, "VideoWriter"),
            (np, "save"),
            (Path, "write_bytes"),
            (Path, "write_text"),
        ):
            patch.setattr(owner, name, refuse)
        label = seeing.label(image)
    assert label == "happy"


def test_eyes_only_imports_pathlib_cv2_and_numpy():
    tree = ast.parse((EYES_DIR / "eyes.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module.split(".")[0])
    assert imported == {"pathlib", "cv2", "numpy"}
