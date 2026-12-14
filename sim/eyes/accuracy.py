import argparse
import hashlib
import json
import re
import time
import urllib.request
import zipfile
from pathlib import Path

import cv2

import eyes
from eyes import LABELS, TO_LABEL, Eyes

TESTSET = Path(__file__).resolve().parent / "testset"
FIGSHARE = "https://api.figshare.com/v2/articles/5047666"
LONDON_ZIPS = {"neutral_front.zip": "neutral", "smiling_front.zip": "happy"}
DOING_ZIPS = {"neutral_front.zip": "facing", "smiling_front.zip": "facing"} | {
    f"{mood}_{side}_{view}.zip": kind
    for mood in ("neutral", "smiling")
    for side in ("left", "right")
    for view, kind in (("3quarter", "three_quarter"), ("profile", "side"))
}
DOING_OF = {"facing": "facing", "three_quarter": "looking_away", "side": "looking_away", "looking_away": "looking_away", "gone": "gone"}
DOING_ROWS = ("facing", "looking_away", "three_quarter", "side", "gone")
SHOWN_DOINGS = ("facing", "looking_away", "gone")
POLYHAVEN = "https://api.polyhaven.com"
POLYHAVEN_IDS = (
    "abandoned_bakery", "acoustical_shell", "bank_vault", "boma", "carpentry_shop_02",
    "christmas_photo_studio_07", "concrete_tunnel", "distribution_board", "ferndale_studio_04", "gear_store",
    "hayloft", "kart_club", "marry_hall", "mosaic_tunnel", "old_hall",
    "photo_studio_01", "relax_inn_seaview_suite", "small_cathedral_02", "squash_court", "studio_kominka_04",
    "studio_small_08", "theater_02", "warm_bar", "white_studio_06", "wooden_studio_10",
)
MENDELEY = "https://data.mendeley.com/public-api/datasets/9gr9cn3bbn/files?folder_id=root&version=1&limit=2000"
VEXPR_CODES = {"E01": "neutral", "E02": "happy", "E03": "sad", "E04": "fearful", "E05": "angry", "E06": "surprised", "E07": "disgust"}
VEXPR_PEOPLE = 25


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "heybelfy-eyes-accuracy"})
    with urllib.request.urlopen(request) as reply:
        return reply.read()


def get_json(url):
    return json.loads(fetch(url))


def download(url, path, hash_name, expected):
    if not (path.exists() and hashlib.new(hash_name, path.read_bytes()).hexdigest() == expected):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(fetch(url))
        if hashlib.new(hash_name, path.read_bytes()).hexdigest() != expected:
            path.unlink()
            raise SystemExit(f"{path.name} did not match its fingerprint, I deleted it")
    return path


def unpack(files, name):
    zip_path = download(files[name]["download_url"], TESTSET / name, "md5", files[name]["computed_md5"])
    folder = TESTSET / "london"
    with zipfile.ZipFile(zip_path) as archive:
        jpgs = sorted(n for n in archive.namelist() if n.endswith(".jpg") and "__MACOSX" not in n)
        archive.extractall(folder, jpgs)
    return [folder / n for n in jpgs]


def figshare_files():
    return {f["name"]: f for f in get_json(FIGSHARE)["files"]}


def london_photos():
    files = figshare_files()
    return [(path, true, None) for name, true in LONDON_ZIPS.items() for path in unpack(files, name)]


def doing_photos():
    files = figshare_files()
    return [(path, kind) for name, kind in DOING_ZIPS.items() for path in unpack(files, name)]


def no_face_photos():
    photos = []
    for asset in POLYHAVEN_IDS:
        tone = get_json(f"{POLYHAVEN}/files/{asset}")["tonemapped"]
        path = download(tone["url"], TESTSET / "polyhaven" / f"{asset}.jpg", "md5", tone["md5"])
        photos.append((path, "no_face", None))
    return photos


def vexpr_photos(folder):
    listing = get_json(MENDELEY)
    people = sorted({int(re.match(r"V0*(\d+)_", f["filename"]).group(1)) for f in listing})[:VEXPR_PEOPLE]
    found = {p.name: p for p in Path(folder).rglob("*.JPG")}
    photos = []
    for item in listing:
        name = item["filename"]
        person = int(re.match(r"V0*(\d+)_", name).group(1))
        if person not in people:
            continue
        if name not in found:
            raise SystemExit(f"missing {name} in {folder}")
        if hashlib.sha256(found[name].read_bytes()).hexdigest() != item["content_details"]["sha256_hash"]:
            raise SystemExit(f"{name} does not match the Mendeley fingerprint")
        feeling = VEXPR_CODES[re.search(r"_(E0\d)_", name).group(1)]
        photos.append((found[name], feeling, feeling))
    return photos


def read_all(seeing, photos):
    results = []
    for path, true, feeling_truth in photos:
        image = cv2.imread(str(path))
        start = time.perf_counter()
        feeling = seeing.feeling(image)
        ms = (time.perf_counter() - start) * 1000
        given = "no_face" if feeling is None else TO_LABEL[feeling]
        results.append((true, given, feeling_truth, feeling, ms))
    return results


def four_label_table(title, rows):
    print(f"\n### {title}\n")
    print("| true label | photos | correct | accuracy |\n|---|---|---|---|")
    total = right = 0
    for label in LABELS:
        mine = [given for true, given in rows if true == label]
        if mine:
            correct = mine.count(label)
            print(f"| {label} | {len(mine)} | {correct} | {100 * correct / len(mine):.1f}% |")
            total += len(mine)
            right += correct
    print(f"| overall | {total} | {right} | {100 * right / total:.1f}% |")
    print("\nConfusion (rows true, columns given):\n")
    print("| true \\ given | " + " | ".join(LABELS) + " |\n|---|" + "---|" * len(LABELS))
    for label in LABELS:
        counts = [sum(1 for true, given in rows if true == label and given == g) for g in LABELS]
        if sum(counts):
            print(f"| {label} | " + " | ".join(map(str, counts)) + " |")


def vexpr_tables(results):
    four_label_table("V_Expression, 4 labels, neutral/happy/sad only", [(t, g) for t, g, f, _, _ in results if f in ("neutral", "happy", "sad")])
    print("\n### V_Expression, what the other posed feelings turn into\n")
    print("| true feeling | " + " | ".join(LABELS) + " |\n|---|" + "---|" * len(LABELS))
    for feeling in ("fearful", "angry", "surprised", "disgust"):
        given = [g for _, g, f, _, _ in results if f == feeling]
        print(f"| {feeling} | " + " | ".join(str(given.count(g)) for g in LABELS) + " |")
    right = sum(1 for _, _, truth, seen, _ in results if seen == truth)
    print(f"\nRaw 7-way accuracy on all {len(results)} V_Expression photos: {right}/{len(results)} = {100 * right / len(results):.1f}%")


def pick_turn_limit(facing, away):
    """The turn limit with the most right answers, None in a list means no face was found."""
    seen = sorted({t for t in facing + away if t is not None})
    candidates = [(low + high) / 2 for low, high in zip(seen, seen[1:])]
    return max(candidates, key=lambda c: sum(t is not None and t <= c for t in facing) + sum(t is not None and t > c for t in away))


def doing_report(seeing):
    photos = doing_photos()
    people = sorted({path.stem[:3] for path, _ in photos})
    calibration = set(people[: len(people) // 2])
    turns = {kind: [seeing.turn(cv2.imread(str(path))) for path, k in photos if k == kind and path.stem[:3] in calibration] for kind in set(DOING_ZIPS.values())}
    picked = pick_turn_limit(turns["facing"], turns["three_quarter"] + turns["side"])
    rooms = [(path, "gone") for path, _, _ in no_face_photos()]
    held_out = [(path, kind) for path, kind in photos if path.stem[:3] not in calibration] + rooms
    given = [(kind, seeing.see(cv2.imread(str(path)))[1]) for path, kind in held_out]
    print(f"\n### What you are doing, held-out people only ({len(people) - len(calibration)} of {len(people)}), {len(rooms)} rooms\n")
    print(f"TURN_LIMIT picked on the other {len(calibration)} people: {picked:.4f}. eyes.py uses: {eyes.TURN_LIMIT}\n")
    print("| true doing | photos | right | accuracy |\n|---|---|---|---|")
    for row in DOING_ROWS:
        mine = [doing for kind, doing in given if row in (kind, DOING_OF[kind])]
        right = mine.count(DOING_OF[row])
        print(f"| {row} | {len(mine)} | {right} | {100 * right / len(mine):.1f}% |")
    print("\nConfusion (rows true, columns given):\n")
    print("| true \\ given | " + " | ".join(SHOWN_DOINGS) + " |\n|---|" + "---|" * len(SHOWN_DOINGS))
    for row in SHOWN_DOINGS:
        mine = [doing for kind, doing in given if DOING_OF[kind] == row]
        print(f"| {row} | " + " | ".join(str(mine.count(g)) for g in SHOWN_DOINGS) + " |")
    side = [doing for kind, doing in given if kind == "side"]
    print(f"\nSide photos with no face found: {side.count('gone')} of {len(side)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vexpr", help="folder of V_Expression JPGs downloaded by hand")
    args = parser.parse_args()
    photos = london_photos() + no_face_photos()
    vexpr = vexpr_photos(args.vexpr) if args.vexpr else []
    results = read_all(Eyes(), photos + vexpr)
    main_results = results[: len(photos)]
    print("# Eyes accuracy report")
    four_label_table("Main table: London Set (neutral, happy) and Poly Haven (no face)", [(t, g) for t, g, _, _, _ in main_results])
    if args.vexpr:
        vexpr_tables(results[len(photos):])
    else:
        print("\nsad: not measured (no freely licensed photo set we can download by script; pass --vexpr DIR)")
    doing_report(Eyes())
    print(f"\nMean time per photo: {sum(r[4] for r in results) / len(results):.1f} ms over {len(results)} photos")


if __name__ == "__main__":
    main()
