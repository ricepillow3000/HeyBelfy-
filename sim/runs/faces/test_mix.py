import zipfile
from pathlib import Path

import cv2
import numpy as np
import pytest

import mix


def chances(top, sure=0.9):
    scores = np.full(7, (1 - sure) / 6)
    scores[mix.FEELINGS.index(top)] = sure
    return scores.tolist()


def row(truth, today, enet, sure=0.9, today_sure=0.9):
    return {"photo": f"{truth}.jpg", "truth": truth, "box": [1, 1, 5, 5], "today": chances(today, today_sure), "enet": chances(enet, sure)}


def png(color):
    return cv2.imencode(".png", np.full((8, 8, 3), color, np.uint8))[1].tobytes()


def test_tune_photos_are_the_angry_happy_sad_and_normal_folders_in_name_order(tmp_path):
    path = tmp_path / "raw.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name in ("raw/sad😥/Sad1.jpeg", "raw/fear😟/Fear1.jpg", "raw/normal🙂/Neutral1.png", "raw/angry😡/Angry1.PNG", "raw/happy😃/Happy1.jpg", "raw/happy😃/notes.txt", "top.jpg"):
            archive.writestr(name, png(40))
    got = list(mix.tune_photos(path))
    assert [(name, truth) for name, truth, _ in got] == [
        ("raw/angry😡/Angry1.PNG", "angry"),
        ("raw/happy😃/Happy1.jpg", "happy"),
        ("raw/normal🙂/Neutral1.png", "neutral"),
        ("raw/sad😥/Sad1.jpeg", "sad"),
    ]
    assert all(image.shape == (8, 8, 3) for _, _, image in got)


def listing(version=2):
    folders = [{"id": "a", "name": "Anger"}, {"id": "f", "name": "Fear"}, {"id": "h", "name": "Happy"}, {"id": "n", "name": "Neutral"}, {"id": "s", "name": "Sad"}]
    files = [
        ("s", "IMG_2.jpg", "x2"),
        ("s", "IMG_1.jpg", "x1"),
        ("s", "IMG_1 - Copy.jpg", "x1"),
        ("s", "aug_1_2.jpg", "x3"),
        ("h", "20251012_1.heic", "x4"),
        ("h", "IMG_5.JPEG", "x5"),
        ("f", "IMG_6.jpg", "x6"),
        ("a", "IMG_7.jpg", "x7"),
        ("n", "IMG_8.jpg", "x8"),
    ]
    dataset = {"version": version, "files": [{"filename": name, "folder_id": folder, "content_details": {"download_url": f"u/{name}", "sha256_hash": sha}} for folder, name, sha in files]}
    return dataset, folders


FAKE_COUNTS = {"angry": 1, "happy": 1, "neutral": 1, "sad": 2}


def test_test_photos_are_each_original_jpg_of_the_four_feelings_once_with_its_fingerprint(tmp_path):
    asked = []
    got = mix.test_photos(*listing(), tmp_path, lambda url, path, kind, sha: asked.append((url, path, kind, sha)) or path, FAKE_COUNTS)
    assert [(name, truth) for name, truth, _ in got] == [
        ("Anger/IMG_7.jpg", "angry"),
        ("Happy/IMG_5.JPEG", "happy"),
        ("Neutral/IMG_8.jpg", "neutral"),
        ("Sad/IMG_1 - Copy.jpg", "sad"),
        ("Sad/IMG_2.jpg", "sad"),
    ]
    assert asked[0] == ("u/IMG_7.jpg", tmp_path / "Anger" / "IMG_7.jpg", "sha256", "x7")
    assert [path for _, _, path in got] == [tmp_path / name for name, _, _ in got]


def test_a_different_version_of_the_test_set_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        mix.test_photos(*listing(3), tmp_path, lambda *_: pytest.fail("downloaded a photo"), FAKE_COUNTS)


def test_a_test_set_listing_with_other_counts_than_prereg_is_refused_before_any_download(tmp_path):
    with pytest.raises(SystemExit):
        mix.test_photos(*listing(), tmp_path, lambda *_: pytest.fail("downloaded a photo"), dict(FAKE_COUNTS, sad=1))
    assert mix.TEST_COUNTS == {"angry": 153, "happy": 107, "neutral": 142, "sad": 151}


class Stub:
    def __init__(self, logits, face=True):
        self.logits, self.face = np.array(logits, float), face

    def find(self, image):
        return image[::2, ::2], np.array([1.0, 2.0, 3.0, 4.0]) if self.face else None

    def read(self, small, face):
        return self.logits


def test_both_readers_read_the_same_face_and_give_chances_that_add_up_to_one():
    image = np.zeros((20, 20, 3), np.uint8)
    rows = mix.read_both([("a.jpg", "sad", image)], Stub([0, 0, 0, 0, 0, 3, 0]), Stub([5, 0, 0, 0, 0, 1, 0]))
    assert rows[0]["box"] == [2, 4, 6, 8]
    assert sum(rows[0]["today"]) == pytest.approx(1) and np.argmax(rows[0]["today"]) == 5
    assert sum(rows[0]["enet"]) == pytest.approx(1) and np.argmax(rows[0]["enet"]) == 0


def test_a_missed_face_or_a_photo_that_will_not_open_has_no_answer():
    lost = Stub([0] * 7, face=False)
    rows = mix.read_both([("a.jpg", "sad", np.zeros((9, 9, 3), np.uint8)), ("b.jpg", "happy", None)], lost, lost)
    assert [(r["box"], r["today"], r["enet"]) for r in rows] == [(None, None, None)] * 2
    assert all(mix.decide(rule, None, None) is None for rule in mix.RULES)


def test_the_hand_off_gives_sad_and_angry_to_enet_only_when_enet_is_sure_enough():
    rule = mix.Rule("handoff", 0.6)
    assert mix.decide(rule, chances("neutral"), chances("sad", 0.7)) == "sad"
    assert mix.decide(rule, chances("surprised"), chances("angry", 0.6)) == "angry"
    assert mix.decide(rule, chances("neutral"), chances("sad", 0.5)) == "neutral"
    assert mix.decide(rule, chances("neutral"), chances("happy", 0.99)) == "neutral"


def test_the_mix_blends_the_two_readers_chances():
    today, enet = chances("neutral", 0.6), chances("sad", 0.9)
    assert mix.decide(mix.Rule("mix", 0.0), today, enet) == "neutral"
    assert mix.decide(mix.Rule("mix", 0.4), today, enet) == "sad"
    assert mix.decide(mix.Rule("mix", 0.2), today, enet) == "neutral"


def test_every_setting_tried_on_the_tune_set_is_written_down_before_the_run():
    assert [str(rule) for rule in mix.RULES[:2]] == ["hand off at 0.95", "hand off at 0.90"]
    assert len(mix.RULES) == 40 and str(mix.RULES[-1]) == "mix 1.00"
    plan = (Path(mix.__file__).parent / "PREREG.md").read_text(encoding="utf-8")
    assert "hand off at 0.95, 0.90, and so on down to 0.00" in plan and "mix 0.05, 0.10, and so on up to 1.00" in plan


def tune_rows():
    rows = [row("happy", "happy", "happy") for _ in range(50)] + [row("neutral", "neutral", "neutral") for _ in range(50)]
    rows += [row("happy", "happy", "sad", 0.5)] + [row("neutral", "neutral", "sad", 0.5)] * 2
    rows += [row("sad", "neutral", "sad", 0.5) for _ in range(10)] + [row("sad", "neutral", "sad", 0.8) for _ in range(10)]
    rows += [row("angry", "surprised", "angry", 0.5) for _ in range(10)] + [row("angry", "surprised", "angry", 0.8) for _ in range(5)]
    return rows


def test_the_tune_pick_skips_settings_that_drop_happy_or_neutral_more_than_2_points_and_breaks_ties_toward_today():
    rows = tune_rows()
    assert mix.gains(rows, mix.Rule("handoff", 0.5)) == {"happy": pytest.approx(-1 / 51), "sad": 1.0, "angry": 1.0, "neutral": pytest.approx(-2 / 52)}
    assert mix.pick(rows) == mix.Rule("handoff", 0.8)


def test_the_tune_pick_lifts_the_weaker_of_sad_and_angry_most_not_their_sum():
    rows = [row("happy", "happy", "happy") for _ in range(50)] + [row("neutral", "neutral", "neutral") for _ in range(50)]
    rows += [row("sad", "neutral", "sad", 0.8) for _ in range(3)] + [row("sad", "neutral", "sad", 0.5) for _ in range(7)]
    rows += [row("angry", "surprised", "angry", 0.8) for _ in range(3)] + [row("angry", "angry", "sad", 0.5) for _ in range(3)]
    rows += [row("angry", "surprised", "surprised") for _ in range(4)]
    assert mix.gains(rows, mix.Rule("handoff", 0.5)) == {"happy": 0.0, "sad": 1.0, "angry": 0.0, "neutral": 0.0}
    assert mix.gains(rows, mix.Rule("handoff", 0.8)) == {"happy": 0.0, "sad": pytest.approx(0.3), "angry": pytest.approx(0.3), "neutral": 0.0}
    assert mix.pick(rows) == mix.Rule("handoff", 0.8)


def test_with_no_setting_inside_2_points_the_pick_loses_the_fewest_happy_and_neutral_faces():
    rows = [row("happy", "happy", "sad", 0.99, 0.15), row("neutral", "neutral", "angry", 0.9, 0.15), row("sad", "neutral", "sad", 0.99), row("angry", "surprised", "angry", 0.99)]
    assert mix.pick(rows) == mix.Rule("handoff", 0.95)


def verdict_of(happy_lost, sad_won, angry_won, neutral_lost):
    rows = []
    for truth, n, lost, won in (("happy", 100, happy_lost, 0), ("sad", 100, 0, sad_won), ("angry", 100, 0, angry_won), ("neutral", 100, neutral_lost, 0)):
        rows += [row(truth, truth, truth) for _ in range(n - lost - won)] if truth in ("happy", "neutral") else [row(truth, "neutral", "neutral") for _ in range(n - won)]
        rows += [row(truth, truth, "sad", 0.9) for _ in range(lost)]
        rows += [row(truth, "neutral", truth, 0.9) for _ in range(won)]
    return mix.verdict(rows, mix.Rule("handoff", 0.5))


def test_the_bar_passes_only_when_sad_and_angry_ranges_part_and_happy_and_neutral_drop_5_points_or_less():
    assert verdict_of(5, 20, 20, 5).endswith("PASS")
    assert verdict_of(6, 20, 20, 0).endswith("FAIL")
    assert verdict_of(0, 20, 20, 6).endswith("FAIL")
    assert verdict_of(0, 20, 7, 0).endswith("FAIL")
    assert verdict_of(0, 7, 20, 0).endswith("FAIL")


def test_each_reader_gets_its_own_table_with_95_percent_ranges():
    text = mix.table(tune_rows(), mix.TODAY)
    assert "| sad | 20 | 20 | 0 | 0.0% | 0.0% to 16.1% |" in text
    assert "| happy | 51 | 51 | 51 | 100.0% |" in text


def test_the_grid_credits_the_photo_set_it_shows(tmp_path):
    cv2.imwrite(str(tmp_path / "a.png"), np.full((12, 12, 3), 128, np.uint8))
    rows = [{"photo": "a.png", "truth": "happy", "raw": "happy", "box": [2, 2, 8, 8]}]
    mix.faces.grid(rows, tmp_path, tmp_path / "grid.png", "python mix.py test data", "sim/runs/faces/test/results.json", "Some set, CC BY 4.0")
    assert (tmp_path / "grid.png.proof.txt").read_text(encoding="utf-8").splitlines()[3].startswith("photos: Some set, CC BY 4.0.")


def test_an_unknown_step_stops_before_it_loads_or_fetches_anything(tmp_path, monkeypatch):
    monkeypatch.setattr(mix.faces, "Eyes", lambda: pytest.fail("loaded a reader"))
    with pytest.raises(SystemExit):
        mix.main(["nope", str(tmp_path)])
    assert list(tmp_path.iterdir()) == []


def test_the_test_run_stops_before_it_loads_anything_while_no_rule_is_frozen(tmp_path, monkeypatch):
    monkeypatch.setattr(mix, "FROZEN", None)
    monkeypatch.setattr(mix.faces, "Eyes", lambda: pytest.fail("loaded a reader"))
    for step in ("test", "vexpr"):
        with pytest.raises(SystemExit):
            mix.main([step, str(tmp_path)])
    assert list(tmp_path.iterdir()) == []


def test_the_grid_still_gets_made_when_a_photo_will_not_open(tmp_path):
    rows = [{"photo": "gone.jpg", "truth": "sad", "raw": None, "box": None}]
    mix.faces.grid(rows, tmp_path, tmp_path / "grid.png", "python mix.py test data", "sim/runs/faces/test/results.json", "Some set")
    assert cv2.imread(str(tmp_path / "grid.png")) is not None


def test_the_frozen_rule_is_written_in_prereg_and_is_what_the_tune_run_picked():
    here = Path(mix.__file__).parent
    assert f"FROZEN 2026-12-22: {mix.FROZEN}." in (here / "PREREG.md").read_text(encoding="utf-8")
    rows = mix.json.loads((here / "tune" / "results.json").read_text(encoding="utf-8"))["rows"]
    assert len(rows) == 926 and mix.pick(rows) == mix.FROZEN
