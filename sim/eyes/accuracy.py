import argparse
import hashlib
import json
import math
import re
import statistics
import time
import urllib.request
import zipfile
from pathlib import Path

import cv2
import numpy as np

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


def pick_feel_limit(turns, rights, truths):
    """The turn on a 0.1 grid, 0.1 to 2.0, where the word turns to neutral and the most photos are right, a tie goes to the smaller."""
    def right_count(limit):
        return sum(right if turn < limit else truth == "neutral" for turn, right, truth in zip(turns, rights, truths))
    return max((k / 10 for k in range(1, 21)), key=right_count)


def pick_face_cutoff(scores):
    """The biggest multiple of 0.05 that is not above the lowest score, so every face in the list is kept."""
    return round(math.floor(min(scores) / 0.05 + 1e-9) * 0.05, 2)


def split_people(photos):
    """All person ids and the lower half of them, which is used for picking numbers."""
    people = sorted({path.stem[:3] for path, _ in photos})
    return people, set(people[: len(people) // 2])


def best_score(rows):
    """The highest face score among the rows YuNet gave, which is the one a cutoff has to keep."""
    return max(rows[:, 14])


def best_scores(paths):
    """The best face score in each photo, 0.0 when YuNet gives no row at all."""
    finder = Eyes()
    finder.finder.setScoreThreshold(0.05)
    scores = []
    for path in paths:
        image = finder.find(cv2.imread(str(path)))[0]
        rows = finder.finder.detect(image)[1]
        scores.append(0.0 if rows is None else float(best_score(rows)))
    return scores


def feel_photos():
    return [(path, kind, "happy" if path.parent.name.startswith("smiling") else "neutral") for path, kind in doing_photos()]


def feel_report(seeing):
    photos = feel_photos()
    people, calibration = split_people([(path, kind) for path, kind, _ in photos])
    rows = [(seeing.turn(image), seeing.label(image) == truth, truth) for path, _, truth in photos if path.stem[:3] in calibration and (image := cv2.imread(str(path))) is not None]
    rows = [row for row in rows if row[0] is not None]
    picked = pick_feel_limit(*zip(*rows))
    print(f"\n### Feeling by head turn, held-out people only ({len(people) - len(calibration)} of {len(people)})\n")
    print(f"FEEL_LIMIT picked on {len(rows)} photos of the other {len(calibration)} people: {picked:.1f}. eyes.py uses: {eyes.FEEL_LIMIT}\n")
    print("| true angle | true feeling | photos | said happy | said sad | said neutral | said no_face | accuracy |\n|---|---|---|---|---|---|---|---|")
    for angle in ("facing", "three_quarter", "side"):
        total = right = 0
        for truth in ("happy", "neutral"):
            said = [seeing.see(cv2.imread(str(path)))[0] for path, kind, true in photos if kind == angle and true == truth and path.stem[:3] not in calibration]
            counts = [said.count(word) for word in ("happy", "sad", "neutral", "no_face")]
            total += len(said)
            right += said.count(truth)
            print(f"| {angle} | {truth} | {len(said)} | " + " | ".join(map(str, counts)) + f" | {100 * said.count(truth) / len(said):.1f}% |")
        print(f"| {angle} | both | {total} | | | | | {100 * right / total:.1f}% |")


def face_report():
    photos = doing_photos()
    _, calibration = split_people(photos)
    scores = best_scores([path for path, kind in photos if kind in ("side", "three_quarter") and path.stem[:3] in calibration])
    rooms = best_scores([path for path, _, _ in no_face_photos()])
    print(f"\n### How sure the face finder is, on the {len(calibration)} calibration people\n")
    print(f"Best face score on {len(scores)} side and three quarter photos: lowest {min(scores):.3f}")
    print(f"FACE_CUTOFF picked on the other {len(calibration)} people: {pick_face_cutoff(scores):.2f}. eyes.py uses: {eyes.FACE_CUTOFF}")
    print(f"Highest score on any of the {len(rooms)} empty rooms (a test only, never used to pick): {max(rooms):.3f}")


def doing_report(seeing):
    photos = doing_photos()
    people, calibration = split_people(photos)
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


def where_report(seeing):
    photos = doing_photos()
    people, calibration = split_people(photos)
    ratios = [gap_ratio_of(seeing, path) for path, kind in photos if kind == "facing" and path.stem[:3] in calibration]
    picked = statistics.median(r for r in ratios if r is not None)
    held_out = [person for person in people if person not in calibration]
    front, quarter = {}, {}
    for path, kind in photos:
        person = path.stem[:3]
        if person in held_out and kind in ("facing", "three_quarter") and (meters := seeing.sense(cv2.imread(str(path)))[4]):
            (front if kind == "facing" else quarter).setdefault(person, []).append(meters)
    middles = {person: statistics.median(m) for person, m in front.items()}
    low, high = np.percentile(list(middles.values()), (10, 90))
    turned = [statistics.median(quarter[p]) / middles[p] for p in middles if p in quarter]
    print(f"\n### Where the person is, held-out people only ({len(held_out)} of {len(people)})\n")
    print(f"FACE_PER_EYE_GAP picked on the other {len(calibration)} people: {picked:.4f}. eyes.py uses: {eyes.FACE_PER_EYE_GAP}\n")
    print(f"Front distance over {len(middles)} people, in meters: median {statistics.median(middles.values()):.3f}, spread (p90 - p10) / median {100 * (high - low) / statistics.median(middles.values()):.1f}%")
    print(f"Three-quarter distance / front distance, median over {len(turned)} people: {statistics.median(turned):.3f}")
    print("absolute distance and bearing error: UNCONFIRMED (no photo set with known distances or angles)")


def gap_ratio_of(seeing, path):
    face = seeing.find(cv2.imread(str(path)))[1]
    return None if face is None else eyes.gap_ratio(face)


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
    face_report()
    doing_report(Eyes())
    feel_report(Eyes())
    where_report(Eyes())
    print(f"\nMean time per photo: {sum(r[4] for r in results) / len(results):.1f} ms over {len(results)} photos")


if __name__ == "__main__":
    main()
