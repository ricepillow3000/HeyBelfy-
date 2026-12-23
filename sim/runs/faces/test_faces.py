from pathlib import Path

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


def picked(name, index):
    model = faces.READERS[name]
    scores = np.zeros(len(model.names))
    scores[index] = 1.0
    return faces.FEELINGS[int(np.argmax(faces.in_belfy_order(scores, model.names)))]


def test_each_new_reader_reads_its_feelings_in_the_order_its_model_card_lists_them():
    seven = ["angry", "disgust", "fearful", "happy", "neutral", "sad", "surprised"]
    assert [picked("ferplus", i) for i in range(7)] == ["neutral", "happy", "surprised", "sad", "angry", "disgust", "fearful"]
    assert [picked("vit", i) for i in range(7)] == seven
    assert [picked("enet", i) for i in range(7)] == seven


def test_contempt_never_wins_because_belfy_has_no_contempt():
    scores = np.array([0.0, 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 9.0])
    order = faces.in_belfy_order(scores, faces.READERS["ferplus"].names)
    assert len(order) == 7 and faces.FEELINGS[int(np.argmax(order))] == "angry"


def test_the_face_cut_stays_inside_the_photo():
    assert faces.cut(np.zeros((100, 80, 3), np.uint8), [-10.4, 50.2, 40.0, 70.0]).shape == (50, 30, 3)


def test_each_new_reader_gets_pixels_the_way_its_model_card_says():
    blue = np.zeros((30, 20, 3), np.uint8)
    blue[..., 0] = 255
    gray = faces.blob(blue, faces.READERS["ferplus"])
    assert gray.shape == (1, 1, 64, 64) and np.all(gray == 29)
    vit = faces.blob(blue, faces.READERS["vit"])
    assert vit.shape == (1, 3, 224, 224) and np.allclose(vit[0, 0], -1.0) and np.allclose(vit[0, 2], 1.0)
    enet = faces.blob(blue, faces.READERS["enet"])
    assert enet.shape == (1, 3, 260, 260)
    assert np.allclose(enet[0, 0], -0.485 / 0.229) and np.allclose(enet[0, 2], (1 - 0.406) / 0.225)


def test_a_model_file_with_the_wrong_fingerprint_is_thrown_away_and_never_loaded(tmp_path, monkeypatch):
    monkeypatch.setattr(faces.fetch.urllib.request, "urlretrieve", lambda url, path: Path(path).write_bytes(b"not a model"))
    with pytest.raises(SystemExit):
        faces.Reader("vit", tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_the_code_runs_the_exact_files_written_down_before_testing():
    prereg = (Path(faces.__file__).parent / "PREREG.md").read_text(encoding="utf-8")
    assert all(m.file in prereg and m.sha256 in prereg for m in faces.READERS.values())
