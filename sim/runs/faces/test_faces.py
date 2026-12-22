import cv2
import numpy as np
import pytest

import faces

ROWS = [
    {"photo": "a.png", "truth": "happy", "raw": "happy", "word": "happy", "box": [2, 2, 8, 8]},
    {"photo": "b.png", "truth": "happy", "raw": "neutral", "word": "neutral", "box": [2, 2, 8, 8]},
    {"photo": "c.png", "truth": "angry", "raw": "sad", "word": "sad", "box": [2, 2, 8, 8]},
    {"photo": "d.png", "truth": "angry", "raw": None, "word": "no_face", "box": None},
]


def test_only_happy_sad_angry_and_neutral_photos_get_a_true_face():
    names = [f"V000131_S002_L2_E0{n}_C7.JPG" for n in range(1, 8)]
    assert [faces.truth_of(name) for name in names] == ["neutral", "happy", "sad", None, "angry", None, None]


def test_only_the_four_faces_are_fetched_with_their_fingerprints(tmp_path):
    listing = [
        {"filename": f"V000131_S002_L2_E0{n}_C7.JPG", "content_details": {"download_url": f"u{n}", "sha256_hash": f"h{n}"}}
        for n in (7, 5, 4, 3, 2, 1)
    ]
    asked = []
    paths = faces.get_photos(listing, tmp_path, lambda url, path, kind, sha: asked.append((url, path, kind, sha)) or path)
    assert [p.name for p in paths] == [f"V000131_S002_L2_E0{n}_C7.JPG" for n in (1, 2, 3, 5)]
    assert asked == [(f"u{n}", tmp_path / f"V000131_S002_L2_E0{n}_C7.JPG", "sha256", f"h{n}") for n in (1, 2, 3, 5)]


def test_the_range_around_a_score_is_the_wilson_95_percent_range():
    low, high = faces.wilson(50, 100)
    assert (low, high) == (pytest.approx(0.4038, abs=1e-4), pytest.approx(0.5962, abs=1e-4))
    assert faces.wilson(0, 10)[0] == 0.0


def test_a_missed_face_counts_as_wrong_and_angry_read_as_sad_is_the_right_word_for_belfy():
    text = faces.report(ROWS)
    assert "| happy | 2 | 2 | 1 | 50.0% |" in text
    assert "| angry | 2 | 1 | 0 | 0.0% |" in text
    assert "| angry | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |" in text
    assert "| angry | sad | 2 | 1 | 50.0% |" in text
    assert "| angry | 0 | 1 | 0 | 1 |" in text
    assert "1 in 7 (14.3%)" in text and "1 in 3 (33.3%)" in text


def test_the_all_row_is_compared_with_always_giving_the_most_common_right_answer():
    text = faces.report(ROWS)
    assert text.count("Always giving the most common right answer scores 50.0% on all.") == 2


def test_the_report_says_the_brain_does_not_get_the_word_yet():
    assert "Today the sim brain gets zeros" in faces.report(ROWS)


def colors(tmp_path, rows):
    for row in rows:
        cv2.imwrite(str(tmp_path / row["photo"]), np.full((12, 12, 3), 128, np.uint8))
    out = tmp_path / "grid.png"
    faces.grid(rows, tmp_path, out, "python faces.py data", "sim/runs/faces/results.json")
    picture = cv2.imread(str(out)).astype(int)
    green = (picture[..., 1] > 120) & (picture[..., 0] < 60) & (picture[..., 2] < 60)
    red = (picture[..., 2] > 150) & (picture[..., 0] < 60) & (picture[..., 1] < 60)
    return green.any(), red.any()


def test_the_grid_marks_right_faces_green_and_wrong_faces_red_and_says_how_it_was_made(tmp_path):
    assert colors(tmp_path, [r for r in ROWS if r["raw"] == r["truth"]]) == (True, False)
    assert colors(tmp_path, [r for r in ROWS if r["raw"] != r["truth"]]) == (False, True)
    proof = (tmp_path / "grid.png.proof.txt").read_text(encoding="utf-8").splitlines()
    assert proof[:2] == ["made by: python faces.py data", "from: sim/runs/faces/results.json"]
