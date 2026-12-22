import csv
import hashlib
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

URLS = {
    "boxes.csv": "https://storage.googleapis.com/openimages/v5/validation-annotations-bbox.csv",
    "images.csv": "https://storage.googleapis.com/openimages/2018_04/validation/validation-images-with-rotation.csv",
}
PHOTO_URL = "https://open-images-dataset.s3.amazonaws.com/validation/{}.jpg"
PERSON = "/m/01g317"
PEOPLE = {PERSON: "Person", "/m/04yx4": "Man", "/m/03bt1vf": "Woman", "/m/01bl7v": "Boy", "/m/05r655": "Girl"}
IGNORE = {"/m/02p0tk3": "Human body"}
LICENSE = "creativecommons.org/licenses/by/2.0"
NO_ROTATION = ("", "0", "0.0")
MIN_HEIGHT = 0.35
WANT = 800
SAME = 0.5
FIELDS = ["ImageID", "half", "Author", "License", "OriginalLandingURL", "Kind", "Label", "XMin", "XMax", "YMin", "YMax", "IsOccluded", "IsTruncated"]


def read_rows(path):
    """Every row of a csv file as a dict."""
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def usable_images(rows):
    """The unrotated CC BY 2.0 photos by ImageID."""
    return {r["ImageID"]: r for r in rows if LICENSE in r["License"] and r["Rotation"] in NO_ROTATION}


def half_of(author):
    """Photographers split in two by the parity of their name's md5, so one person never sits in both halves."""
    return "lower" if int(hashlib.md5(author.encode("utf-8")).hexdigest(), 16) % 2 == 0 else "upper"


def choose(images, boxes, want):
    """The first want ImageIDs in md5 order with a Person box at least 0.35 tall and no crowd or drawing Person box."""
    people = defaultdict(list)
    skip = set()
    for r in boxes:
        if r["LabelName"] != PERSON or r["ImageID"] not in images:
            continue
        if r["IsDepiction"] == "1" or r["IsGroupOf"] == "1":
            skip.add(r["ImageID"])
        else:
            people[r["ImageID"]].append(r)
    chosen = []
    for image_id in sorted(people, key=lambda i: hashlib.md5(i.encode()).hexdigest()):
        if image_id not in skip and any(float(b["YMax"]) - float(b["YMin"]) >= MIN_HEIGHT for b in people[image_id]):
            chosen.append(image_id)
        if len(chosen) == want:
            break
    return chosen


def iou(a, b):
    """Intersection over union of two (xmin, ymin, xmax, ymax) boxes."""
    inter = max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0


def relabel(meta, boxes):
    """The people2.csv rows: Person, Man, Woman, Boy and Girl boxes are people (overlaps over 0.5 merged), Human body boxes are ignore regions, photos with crowd or drawing boxes are dropped."""
    by_image = defaultdict(list)
    crowd = set()
    for r in boxes:
        if r["ImageID"] not in meta or (r["LabelName"] not in PEOPLE and r["LabelName"] not in IGNORE):
            continue
        if r["LabelName"] in PEOPLE and (r["IsGroupOf"] == "1" or r["IsDepiction"] == "1"):
            crowd.add(r["ImageID"])
        by_image[r["ImageID"]].append(r)
    rows = []
    for image_id in sorted(meta):
        if image_id in crowd:
            continue
        kept = []
        for r in sorted(by_image[image_id], key=lambda r: r["LabelName"] != PERSON):
            corners = tuple(float(r[k]) for k in ("XMin", "YMin", "XMax", "YMax"))
            kind = "person" if r["LabelName"] in PEOPLE else "ignore"
            if kind == "person" and any(k == "person" and iou(corners, other) > SAME for k, other in kept):
                continue
            kept.append((kind, corners))
            rows.append({"ImageID": image_id, **meta[image_id], "Kind": kind, "Label": (PEOPLE | IGNORE)[r["LabelName"]], **{k: r[k] for k in FIELDS[7:]}})
    return rows


def build(root, want=WANT):
    """Fetch what is missing under root, then write root/people2.csv for the chosen photos."""
    root = Path(root)
    (root / "csv").mkdir(parents=True, exist_ok=True)
    (root / "images").mkdir(exist_ok=True)
    for name, url in URLS.items():
        if not (root / "csv" / name).exists():
            urllib.request.urlretrieve(url, root / "csv" / name)
    images = usable_images(read_rows(root / "csv" / "images.csv"))
    boxes = read_rows(root / "csv" / "boxes.csv")
    meta = {}
    for image_id in choose(images, boxes, want):
        m = images[image_id]
        meta[image_id] = {"half": half_of(m["Author"]), **{k: m[k] for k in ("Author", "License", "OriginalLandingURL")}}
        if not (root / "images" / f"{image_id}.jpg").exists():
            urllib.request.urlretrieve(PHOTO_URL.format(image_id), root / "images" / f"{image_id}.jpg")
    with (root / "people2.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(relabel(meta, boxes))


if __name__ == "__main__":
    build(sys.argv[1])
