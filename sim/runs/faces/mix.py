import json
import re
import sys
import zipfile
from collections import Counter, namedtuple
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import faces
from faces import FEELINGS, TRUTHS, accuracy, scored, wilson

HERE = faces.HERE
KEEP = 2
MOST_LOST = 5
TUNE_URL = "https://data.mendeley.com/public-files/datasets/fd62n6bdxr/files/445bc117-25f9-42c9-967d-cf56c56c5aca/file_downloaded"
TUNE_SHA256 = "0d9c424361c137378a5fac10d065c7d9ef891026384902031588db4fb5a84231"
TUNE_SOURCE = "BDFE-6 (Bangladeshi Facial Expression Dataset) by Amir Sohel, Md Mizanur Rahman and Sarbajit Paul Bappy, CC BY 4.0, https://doi.org/10.17632/fd62n6bdxr.1"
TUNE_NAMES = {"angry": "angry", "happy": "happy", "sad": "sad", "normal": "neutral"}
TEST_DATASET = "https://data.mendeley.com/public-api/datasets/3n57hnbh4z"
TEST_FOLDERS = TEST_DATASET + "/folders/2"
TEST_VERSION = 2
TEST_SOURCE = "Emotion Detection Dataset by Abu Raihan, CC BY 4.0, https://doi.org/10.17632/3n57hnbh4z.2"
TEST_NAMES = {"Anger": "angry", "Happy": "happy", "Sad": "sad", "Neutral": "neutral"}
TEST_COUNTS = {"angry": 153, "happy": 107, "neutral": 142, "sad": 151}


class Rule(namedtuple("Rule", "kind value")):
    def __str__(self):
        return f"hand off at {self.value:.2f}" if self.kind == "handoff" else f"mix {self.value:.2f}"


TODAY = Rule("mix", 0.0)
RULES = tuple(Rule("handoff", c / 20) for c in range(19, -1, -1)) + tuple(Rule("mix", w / 20) for w in range(1, 21))
FROZEN = Rule("handoff", 0.3)


def tune_photos(zip_path):
    with zipfile.ZipFile(zip_path) as archive:
        for name in sorted(archive.namelist()):
            parts = name.split("/")
            truth = TUNE_NAMES.get(re.sub("[^a-z]", "", parts[-2].lower())) if len(parts) > 1 else None
            if truth and Path(name).suffix.lower() in (".jpg", ".jpeg", ".png"):
                yield name, truth, cv2.imdecode(np.frombuffer(archive.read(name), np.uint8), cv2.IMREAD_COLOR)


def test_photos(dataset, folders, folder, download=accuracy.download, counts=TEST_COUNTS):
    if dataset["version"] != TEST_VERSION:
        raise SystemExit(f"the test set is at version {dataset['version']}, not {TEST_VERSION}, so I stopped")
    names = {f["id"]: f["name"] for f in folders}
    seen, chosen = set(), []
    for item in sorted(dataset["files"], key=lambda f: (names.get(f["folder_id"], ""), f["filename"])):
        where, sha = names.get(item["folder_id"]), item["content_details"]["sha256_hash"]
        if where in TEST_NAMES and not item["filename"].startswith("aug_") and Path(item["filename"]).suffix.lower() in (".jpg", ".jpeg") and sha not in seen:
            seen.add(sha)
            chosen.append((f"{where}/{item['filename']}", TEST_NAMES[where], item))
    if Counter(truth for _, truth, _ in chosen) != Counter(counts):
        raise SystemExit(f"the test set listing has {dict(Counter(truth for _, truth, _ in chosen))}, not {counts}, so I stopped")
    return [
        (name, truth, download(item["content_details"]["download_url"], Path(folder) / name, "sha256", item["content_details"]["sha256_hash"]))
        for name, truth, item in chosen
    ]


def softmax(logits):
    lifted = np.exp(logits - np.max(logits))
    return lifted / lifted.sum()


def read_both(items, today, enet):
    rows = []
    for name, truth, image in items:
        small, face = (None, None) if image is None else today.find(image)
        found = face is not None
        rows.append({
            "photo": name,
            "truth": truth,
            "box": [round(float(v) * image.shape[1] / small.shape[1]) for v in face[:4]] if found else None,
            "today": softmax(today.read(small, face)).tolist() if found else None,
            "enet": softmax(enet.read(small, face)).tolist() if found else None,
        })
    return rows


def decide(rule, today, enet):
    if today is None:
        return None
    today, enet = np.asarray(today), np.asarray(enet)
    if rule.kind == "mix":
        return FEELINGS[int(np.argmax((1 - rule.value) * today + rule.value * enet))]
    top = FEELINGS[int(np.argmax(enet))]
    return top if top in ("sad", "angry") and enet.max() >= rule.value else FEELINGS[int(np.argmax(today))]


def rights(rows, rule):
    return {truth: sum(decide(rule, r["today"], r["enet"]) == truth for r in rows if r["truth"] == truth) for truth in TRUTHS}


def gains(rows, rule):
    counts, base, got = Counter(r["truth"] for r in rows), rights(rows, TODAY), rights(rows, rule)
    return {truth: (got[truth] - base[truth]) / counts[truth] for truth in TRUTHS}


def within(rows, rule, points):
    counts, base, got = Counter(r["truth"] for r in rows), rights(rows, TODAY), rights(rows, rule)
    return all(100 * got[truth] + points * counts[truth] >= 100 * base[truth] for truth in ("happy", "neutral"))


def pick(rows):
    kept = [(rule, gains(rows, rule)) for rule in RULES if within(rows, rule, KEEP)]
    if kept:
        return max(kept, key=lambda p: (min(p[1]["sad"], p[1]["angry"]), p[1]["sad"] + p[1]["angry"]))[0]
    return max(RULES, key=lambda rule: rights(rows, rule)["happy"] + rights(rows, rule)["neutral"])


def table(rows, rule):
    lines = ["| true face | photos | face found | read right | accuracy | 95% range |", "|---|---|---|---|---|---|"]
    for truth, group in [(t, [r for r in rows if r["truth"] == t]) for t in TRUTHS] + [("all", rows)]:
        right = sum(decide(rule, r["today"], r["enet"]) == r["truth"] for r in group)
        lines.append(scored((truth, len(group), sum(r["today"] is not None for r in group)), right, len(group)))
    return "\n".join(lines)


def verdict(rows, rule):
    counts, base, got = Counter(r["truth"] for r in rows), rights(rows, TODAY), rights(rows, rule)
    lines, passed = [], True
    for truth in ("sad", "angry"):
        top, bottom = wilson(base[truth], counts[truth])[1], wilson(got[truth], counts[truth])[0]
        passed &= bottom > top
        lines.append(f"- {truth}: the combined range starts at {100 * bottom:.1f}%, today's ends at {100 * top:.1f}%. Apart: {'yes' if bottom > top else 'no'}.")
    for truth in ("happy", "neutral"):
        ok = 100 * got[truth] + MOST_LOST * counts[truth] >= 100 * base[truth]
        passed &= ok
        lost = 100 * (base[truth] - got[truth]) / counts[truth]
        lines.append(f"- {truth}: combined {100 * got[truth] / counts[truth]:.1f}%, today {100 * base[truth] / counts[truth]:.1f}%, {lost:.1f} points lower. {MOST_LOST} or less: {'yes' if ok else 'no'}.")
    return "\n".join(lines + ["", "PASS" if passed else "FAIL"])


def tune_report(rows):
    lines = [
        f"Photos: {TUNE_SOURCE}. The raw photos, not the flipped and turned copies.",
        f"{len(rows)} photos. Each setting below was written down in PREREG.md before this run.",
        "",
        "Today's reader:",
        "",
        table(rows, TODAY),
        "",
        "Points gained over today's reader, 1 of 7 feelings, a missed face counts as wrong:",
        "",
        "| setting | happy | sad | angry | neutral | happy and neutral within 2 points |",
        "|---|---|---|---|---|---|",
    ]
    for rule in RULES:
        g = gains(rows, rule)
        lines.append(f"| {rule} | " + " | ".join(f"{100 * g[t]:+.1f}" for t in ("happy", "sad", "angry", "neutral")) + f" | {'yes' if within(rows, rule, KEEP) else 'no'} |")
    chosen = pick(rows)
    return "\n".join(lines + ["", f"Picked: {chosen}.", "", f"The combined reader with {chosen}:", "", table(rows, chosen)])


def save(out, rows, source, text):
    out.mkdir(exist_ok=True)
    (out / "results.json").write_text(json.dumps({"photos": source, "rows": rows}, indent=1), encoding="utf-8")
    (out / "report.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


def main(argv):
    step, folder = argv[0], Path(argv[1])
    if step not in ("tune", "test", "vexpr"):
        raise SystemExit("usage: python -I mix.py tune|test|vexpr FOLDER")
    if step != "tune" and FROZEN is None:
        raise SystemExit("no combined rule is frozen in PREREG.md yet, so I stopped")
    today, enet = faces.Eyes(), faces.Reader("enet")
    if step == "tune":
        rows = read_both(tune_photos(accuracy.download(TUNE_URL, folder / "bdfe6_raw.zip", "sha256", TUNE_SHA256)), today, enet)
        save(HERE / "tune", rows, TUNE_SOURCE, tune_report(rows))
        return
    if step == "test":
        photos = test_photos(accuracy.get_json(TEST_DATASET), accuracy.get_json(TEST_FOLDERS), folder)
        rows = read_both(((name, truth, cv2.imread(str(path))) for name, truth, path in photos), today, enet)
        out, source = HERE / "test", TEST_SOURCE
        judged = ["", "The bar, written in PREREG.md before this run:", "", verdict(rows, FROZEN)]
    else:
        paths = faces.get_photos(accuracy.get_json(accuracy.MENDELEY), folder)
        rows = read_both(((path.name, faces.truth_of(path.name), cv2.imread(str(path))) for path in paths), today, enet)
        out, source = HERE / "vexpr", faces.SOURCE
        judged = ["", "Not judged: these photos were seen in round 1, so nothing here counts for the bar."]
    text = "\n".join([
        f"Photos: {source}.",
        f"{len(rows)} photos. Combined reader: {FROZEN}, frozen in PREREG.md before this run.",
        "",
        "Today's reader:",
        "",
        table(rows, TODAY),
        "",
        "Combined reader:",
        "",
        table(rows, FROZEN),
        *judged,
    ])
    save(out, rows, source, text)
    if step == "test":
        shown = [dict(r, raw=decide(FROZEN, r["today"], r["enet"])) for r in rows]
        made_by = "python " + " ".join(sys.orig_argv[1:])
        faces.grid(shown, folder, out / "right_and_wrong.png", made_by, (out / "results.json").relative_to(HERE.parents[2]).as_posix(), source)


if __name__ == "__main__":
    main(sys.argv[1:])
