import json
import math
import re
import sys
from collections import Counter, namedtuple
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eyes"))
import accuracy
import fetch
from eyes import FEELINGS, TO_LABEL, Eyes

HERE = Path(__file__).resolve().parent
TRUTHS = ("happy", "sad", "angry", "neutral")
WORDS = ("happy", "sad", "neutral", "no_face")
SOURCE = "V_Expression by Hoang-Anh Nguyen The, Ha Nguyen Dang and Chau Ma Thi, CC BY 4.0, https://doi.org/10.17632/9gr9cn3bbn.1"
TILE, STRIP, EDGE, SHOWN, NAME_W, GAP_W, HEAD_H = 120, 24, 3, 3, 110, 20, 30
GREEN, RED = (0, 150, 0), (0, 0, 200)
SEVEN = ("angry", "disgust", "fearful", "happy", "neutral", "sad", "surprised")
Model = namedtuple("Model", "file url sha256 side gray scale mean std resize names")
READERS = {
    "ferplus": Model(
        "emotion-ferplus-8.onnx",
        "https://huggingface.co/onnxmodelzoo/emotion-ferplus-8/resolve/4d016bfebdb4122b1f37511c5a9d40b5c87054a8/emotion-ferplus-8.onnx",
        "a2a2ba6a335a3b29c21acb6272f962bd3d47f84952aaffa03b60986e04efa61c",
        64, True, 1.0, 0.0, 1.0, cv2.INTER_AREA,
        ("neutral", "happy", "surprised", "sad", "angry", "disgust", "fearful", "contempt"),
    ),
    "vit": Model(
        "vit-face-expression.onnx",
        "https://huggingface.co/trpakov/vit-face-expression/resolve/ef0bc6fc34241b6587e7e009e7711357be28c024/onnx/model.onnx",
        "e279a0eec58bba13c563598268768560c550c6e247676a2cb06bab644b39158a",
        224, False, 1 / 255, 0.5, 0.5, cv2.INTER_LINEAR, SEVEN,
    ),
    "enet": Model(
        "enet_b2_7.onnx",
        "https://raw.githubusercontent.com/sb-ai-lab/EmotiEffLib/8de2d590c5d6174cd6c381848db64da54daff46f/models/affectnet_emotions/onnx/enet_b2_7.onnx",
        "7863032d8c0c0bc259aa0dd7b8ebf6b607af454e7a0ea82be2b37767914ecd0f",
        260, False, 1 / 255, (0.485, 0.456, 0.406), (0.229, 0.224, 0.225), cv2.INTER_LINEAR, SEVEN,
    ),
}


def truth_of(name):
    feeling = accuracy.VEXPR_CODES.get(re.search(r"_(E0\d)_", name).group(1))
    return feeling if feeling in TRUTHS else None


def get_photos(listing, folder, download=accuracy.download):
    keep = sorted((item for item in listing if truth_of(item["filename"])), key=lambda item: item["filename"])
    return [
        download(item["content_details"]["download_url"], Path(folder) / item["filename"], "sha256", item["content_details"]["sha256_hash"])
        for item in keep
    ]


def cut(image, box):
    height, width = image.shape[:2]
    x, y, w, h = box
    return image[max(round(y), 0):min(round(y + h), height), max(round(x), 0):min(round(x + w), width)]


def blob(face, model):
    pixels = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY if model.gray else cv2.COLOR_BGR2RGB)
    pixels = cv2.resize(pixels, (model.side, model.side), interpolation=model.resize)
    pixels = (pixels.astype(np.float32) * np.float32(model.scale) - np.float32(model.mean)) / np.float32(model.std)
    return (pixels[None] if model.gray else pixels.transpose(2, 0, 1))[None]


def in_belfy_order(scores, names):
    return np.array([scores[names.index(feeling)] for feeling in FEELINGS])


class Reader(Eyes):
    def __init__(self, name, model_dir=HERE / "models"):
        self.model = READERS[name]
        fetch.fetch_one(self.model.file, self.model.url, self.model.sha256, Path(model_dir))
        super().__init__()
        self.net = cv2.dnn.readNet(str(Path(model_dir) / self.model.file))

    def read(self, image_bgr, face):
        self.net.setInput(blob(cut(image_bgr, face[:4]), self.model))
        return in_belfy_order(self.net.forward()[0], self.model.names)


def read(paths, seeing):
    rows = []
    for path in paths:
        image = cv2.imread(str(path))
        small, face = seeing.find(image)
        scale = image.shape[1] / small.shape[1]
        box = None if face is None else [round(float(v) * scale) for v in face[:4]]
        rows.append({"photo": path.name, "truth": truth_of(path.name), "raw": seeing.feeling(image), "word": seeing.sense(image)[0], "box": box})
    return rows


def wilson(right, total, z=1.96):
    share, pull = right / total, z * z / total
    middle = (share + pull / 2) / (1 + pull)
    half = z * math.sqrt(share * (1 - share) / total + pull / (4 * total)) / (1 + pull)
    return max(0.0, middle - half), min(1.0, middle + half)


def scored(cells, right, total):
    low, high = wilson(right, total)
    return "| " + " | ".join(str(c) for c in (*cells, right, f"{100 * right / total:.1f}%", f"{100 * low:.1f}% to {100 * high:.1f}%")) + " |"


def baseline(answers):
    return f"Always giving the most common right answer scores {100 * max(Counter(answers).values()) / len(answers):.1f}% on all."


def confusion(rows, shown, key, columns):
    lines = [f"| true \\ {key} | " + " | ".join(columns) + " |", "|---|" + "---|" * len(columns)]
    for truth in shown:
        said = Counter(r[key] or "no_face" for r in rows if r["truth"] == truth)
        lines.append("| " + " | ".join([truth, *(str(said[c]) for c in columns)]) + " |")
    return lines


def report(rows):
    shown = [t for t in TRUTHS if any(r["truth"] == t for r in rows)]
    groups = [(t, [r for r in rows if r["truth"] == t]) for t in shown] + [("all", rows)]
    lines = [
        f"Photos: {SOURCE}.",
        f"{len(rows)} photos of {len({r['photo'].split('_')[0] for r in rows})} people. Nothing in Belfy was tuned on them.",
        "",
        "Raw reading: the feeling reader picks 1 of 7 feelings. A blind guess is right 1 in 7 (14.3%).",
        "",
        "| true face | photos | face found | read right | accuracy | 95% range |",
        "|---|---|---|---|---|---|",
    ]
    lines += [scored((t, len(g), sum(r["raw"] is not None for r in g)), sum(r["raw"] == r["truth"] for r in g), len(g)) for t, g in groups]
    lines += ["", baseline([r["truth"] for r in rows]), "", "Rows are the true face, columns are what the reader said:", ""]
    lines += confusion(rows, shown, "raw", (*FEELINGS, "no_face"))
    lines += [
        "",
        "Belfy's word is the word her brain would get for a face: happy, sad or neutral. She says no_face when she finds no face.",
        "Today the sim brain gets zeros in those senses, so this word does not reach her brain yet.",
        "Her rule turns angry, disgust and fearful into sad, and surprised into neutral.",
        "A blind guess of the 3 face words is right 1 in 3 (33.3%).",
        "",
        "| true face | right word | photos | said it | accuracy | 95% range |",
        "|---|---|---|---|---|---|",
    ]
    lines += [scored((t, TO_LABEL.get(t, "-"), len(g)), sum(r["word"] == TO_LABEL[r["truth"]] for r in g), len(g)) for t, g in groups]
    lines += ["", baseline([TO_LABEL[r["truth"]] for r in rows])]
    lines += ["", "Rows are the true face, columns are the word Belfy said:", ""]
    lines += confusion(rows, shown, "word", WORDS)
    return "\n".join(lines)


def crop(image, box):
    height, width = image.shape[:2]
    if box is None:
        side, cx, cy = min(height, width), width / 2, height / 2
    else:
        x, y, w, h = box
        side, cx, cy = 1.6 * max(w, h), x + w / 2, y + h / 2
    top, left = max(int(cy - side / 2), 0), max(int(cx - side / 2), 0)
    return image[top:int(cy + side / 2), left:int(cx + side / 2)]


def label(text, width, height):
    cell = np.full((height, width, 3), 255, np.uint8)
    cv2.putText(cell, text, (6, height // 2 + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
    return cell


def tiles(chosen, folder, color):
    made = []
    for row in chosen:
        photo = cv2.imread(str(Path(folder) / row["photo"]))
        face = np.full((TILE, TILE, 3), 200, np.uint8) if photo is None else cv2.resize(crop(photo, row["box"]), (TILE, TILE), interpolation=cv2.INTER_AREA)
        said = label(f"read: {row['raw']}" if row["raw"] else "no face found", TILE, STRIP)
        made.append(cv2.copyMakeBorder(np.vstack((face, said)), EDGE, EDGE, EDGE, EDGE, cv2.BORDER_CONSTANT, value=color))
    blank = np.full((TILE + STRIP + 2 * EDGE, TILE + 2 * EDGE, 3), 255, np.uint8)
    return made + [blank] * (SHOWN - len(made))


def grid(rows, folder, out, made_by, source, credit=SOURCE):
    tall, wide = TILE + STRIP + 2 * EDGE, TILE + 2 * EDGE
    bands = [np.hstack([label("true face", NAME_W, HEAD_H), label("read right", SHOWN * wide, HEAD_H), label("", GAP_W, HEAD_H), label("read wrong", SHOWN * wide, HEAD_H)])]
    ordered = sorted(rows, key=lambda r: r["photo"])
    for truth in TRUTHS:
        mine = [r for r in ordered if r["truth"] == truth]
        right = [r for r in mine if r["raw"] == truth][:SHOWN]
        wrong = [r for r in mine if r["raw"] != truth][:SHOWN]
        bands.append(np.hstack([label(truth, NAME_W, tall), *tiles(right, folder, GREEN), label("", GAP_W, tall), *tiles(wrong, folder, RED)]))
    cv2.imwrite(str(out), np.vstack(bands))
    Path(f"{out}.proof.txt").write_text(
        f"made by: {made_by}\nfrom: {source}\npicked: the first {SHOWN} right and first {SHOWN} wrong per face, by file name, not by hand\n"
        f"photos: {credit}. Changed: cut down to the face and shrunk.\n",
        encoding="utf-8",
    )


def main(argv):
    folder, name = Path(argv[0]), argv[1] if len(argv) > 1 else None
    out = HERE if name is None else HERE / name
    out.mkdir(exist_ok=True)
    results = out / "results.json"
    rows = read(get_photos(accuracy.get_json(accuracy.MENDELEY), folder), Eyes() if name is None else Reader(name))
    results.write_text(json.dumps({"photos": SOURCE, "rows": rows}, indent=1), encoding="utf-8")
    rows = json.loads(results.read_text(encoding="utf-8"))["rows"]
    text = report(rows) if name is None else f"Reader: {name}, {READERS[name].file}, sha256 {READERS[name].sha256}.\n" + report(rows)
    print(text)
    (out / "report.txt").write_text(text + "\n", encoding="utf-8")
    grid(rows, folder, out / "right_and_wrong.png", "python " + " ".join(sys.orig_argv[1:]), results.relative_to(HERE.parents[2]).as_posix())


if __name__ == "__main__":
    main(sys.argv[1:])
