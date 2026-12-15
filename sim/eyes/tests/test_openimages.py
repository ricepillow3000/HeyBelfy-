import csv
import urllib.request

import pytest

import openimages

BY = "https://creativecommons.org/licenses/by/2.0/"
NC = "https://creativecommons.org/licenses/by-nc/2.0/"
PERSON, MAN, GIRL, BODY, DOG = "/m/01g317", "/m/04yx4", "/m/05r655", "/m/02p0tk3", "/m/0bt9lr"


def image(image_id, author="Ann", license=BY, rotation="0.0"):
    return {"ImageID": image_id, "Author": author, "License": license, "OriginalLandingURL": f"https://example.com/{image_id}", "Rotation": rotation}


def box(image_id, label=PERSON, x=(0.1, 0.5), y=(0.1, 0.9), group="0", depiction="0"):
    return {
        "ImageID": image_id, "LabelName": label, "XMin": str(x[0]), "XMax": str(x[1]), "YMin": str(y[0]), "YMax": str(y[1]),
        "IsOccluded": "0", "IsTruncated": "0", "IsGroupOf": group, "IsDepiction": depiction,
    }


def test_half_follows_the_parity_of_the_author_name_hash():
    assert openimages.half_of("Ann") == "lower"
    assert openimages.half_of("Bob") == "upper"


def test_only_by_2_0_photos_without_rotation_are_usable():
    rows = [image("a"), image("b", license=NC), image("c", rotation="90.0"), image("d", rotation=""), image("e", rotation="0")]
    assert sorted(openimages.usable_images(rows)) == ["a", "d", "e"]


def test_choose_walks_in_md5_order_and_stops_at_want():
    images = openimages.usable_images([image(i) for i in "abcdef"])
    boxes = [box(i) for i in "abcdef"]
    assert openimages.choose(images, boxes, 3) == ["a", "c", "d"]


def test_choose_wants_a_tall_enough_person_and_skips_crowd_and_drawing_photos():
    images = openimages.usable_images([image(i) for i in "abcdef"])
    boxes = [
        box("a", y=(0.1, 0.4)),
        box("c", group="1"),
        box("d", depiction="1"),
        box("f", y=(0.1, 0.45)),
        box("b", label=MAN),
        box("e"),
        box("e", y=(0.0, 0.2)),
    ]
    assert openimages.choose(images, boxes, 10) == ["f", "e"]


def meta(*ids, author="Ann"):
    return {i: {"half": openimages.half_of(author), "Author": author, "License": BY, "OriginalLandingURL": f"https://example.com/{i}"} for i in ids}


def test_relabel_calls_man_and_girl_people_and_human_body_an_ignore_region():
    rows = openimages.relabel(meta("a"), [box("a", MAN), box("a", GIRL, x=(0.6, 0.9)), box("a", BODY, x=(0.0, 0.2)), box("a", DOG)])
    assert [(r["Kind"], r["Label"]) for r in rows] == [("person", "Man"), ("person", "Girl"), ("ignore", "Human body")]
    assert rows[0]["half"] == "lower" and rows[0]["Author"] == "Ann"


def test_relabel_merges_person_boxes_that_overlap_more_than_half_and_keeps_the_person_label():
    boxes = [box("a", MAN, x=(0.1, 0.5)), box("a", PERSON, x=(0.12, 0.5)), box("a", GIRL, x=(0.5, 0.9)), box("a", MAN, x=(0.3, 0.7))]
    rows = openimages.relabel(meta("a"), boxes)
    assert [(r["Label"], r["XMin"]) for r in rows] == [("Person", "0.12"), ("Girl", "0.5"), ("Man", "0.3")]


def test_a_human_body_box_is_never_merged_with_a_person():
    rows = openimages.relabel(meta("a"), [box("a", PERSON), box("a", BODY)])
    assert [r["Kind"] for r in rows] == ["person", "ignore"]


def test_relabel_drops_photos_with_a_crowd_or_drawing_box_and_sorts_by_image_id():
    boxes = [box("b"), box("a", MAN, group="1"), box("a"), box("c", depiction="1"), box("c")]
    rows = openimages.relabel(meta("a", "b", "c"), boxes)
    assert [r["ImageID"] for r in rows] == ["b"]


def test_build_writes_people2_from_the_csv_folder_without_the_network(tmp_path, monkeypatch):
    (tmp_path / "csv").mkdir()
    (tmp_path / "images").mkdir()
    for name, rows in (("images.csv", [image("a"), image("b", author="Bob")]), ("boxes.csv", [box("a"), box("a", MAN, x=(0.6, 0.9)), box("b")])):
        with (tmp_path / "csv" / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    for i in "ab":
        (tmp_path / "images" / f"{i}.jpg").write_bytes(b"x")

    def refuse(*_args, **_kwargs):
        raise AssertionError("no network in tests")

    monkeypatch.setattr(urllib.request, "urlretrieve", refuse)
    openimages.build(tmp_path, 2)
    with (tmp_path / "people2.csv").open(newline="", encoding="utf-8") as handle:
        got = list(csv.DictReader(handle))
    assert [(r["ImageID"], r["half"], r["Kind"], r["Label"]) for r in got] == [("a", "lower", "person", "Person"), ("a", "lower", "person", "Man"), ("b", "upper", "person", "Person")]
    assert list(got[0]) == openimages.FIELDS


def test_a_missing_csv_is_fetched(tmp_path, monkeypatch):
    asked = []

    def fake(url, path):
        asked.append(url)
        raise SystemExit

    monkeypatch.setattr(urllib.request, "urlretrieve", fake)
    with pytest.raises(SystemExit):
        openimages.build(tmp_path, 1)
    assert asked == [openimages.URLS["boxes.csv"]]
