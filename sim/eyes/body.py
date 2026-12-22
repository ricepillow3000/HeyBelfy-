import argparse
import csv
import math
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

import eyes

NANO_MODEL = "object_detection_nanodet_2022nov.onnx"
PERSON_MODEL = "person_detection_mediapipe_2023mar.onnx"
FLOOR = 0.05
CUTOFFS = [round(0.05 * step, 2) for step in range(1, 20)]
ONE_FALSE_PER = 10
GALLERY_SIZE = 6
BLUR_WIDTH = 32
WHITE = (255, 255, 255)
FINDER_COLORS = ((0, 255, 0), (0, 165, 255))
NANO_SIZE = 416
NANO_STRIDES = (8, 16, 32)
NANO_REG_MAX = 7
NANO_CLASSES = 80
NANO_IOU = 0.6
NANO_MEAN = np.array([103.53, 116.28, 123.675], np.float32)
NANO_STD = np.array([57.375, 57.12, 58.395], np.float32)
PERSON_SIZE = 224
PERSON_IOU = 0.3
NOTE = "Open Images V5 validation, CC BY 2.0 photos, split by photographer: cutoff picked on the lower half, scored on the upper half."


def center(box):
    """The middle point of an (x, y, w, h) box."""
    return box[0] + box[2] / 2, box[1] + box[3] / 2


def inside(point, box):
    """True when the point sits in the (x, y, w, h) box, edges included."""
    return box[0] <= point[0] <= box[0] + box[2] and box[1] <= point[1] <= box[1] + box[3]


def hits(person, box):
    """True when each box has its center inside the other one."""
    return inside(center(box), person) and inside(center(person), box)


def found(person, boxes, cutoff):
    """True when some finder box at or above the cutoff hits the labeled person."""
    return any(box[4] >= cutoff and hits(person, box) for box in boxes)


def false_finds(people, boxes, cutoff, ignores=()):
    """How many finder boxes at or above the cutoff hit nobody and are not centered in an ignore region."""
    return sum(
        box[4] >= cutoff and not any(hits(person, box) for person in people) and not any(inside(center(box), region) for region in ignores)
        for box in boxes
    )


def face_hidden(person, faces):
    """True when no face center sits inside the person's box."""
    return not any(inside(center(face), person) for face in faces)


def score(photos, cutoff):
    """The (hidden found, hidden total, all found, all total, false finds) over photos of (people, boxes, ignores)."""
    marks = [(hidden, found(box, boxes, cutoff)) for people, boxes, _ in photos for box, hidden in people]
    false = sum(false_finds([box for box, _ in people], boxes, cutoff, ignores) for people, boxes, ignores in photos)
    return sum(h and f for h, f in marks), sum(h for h, _ in marks), sum(f for _, f in marks), len(marks), false


def pick_cutoff(photos):
    """The highest cutoff with the best face-hidden recall and at most one false find per ten photos."""
    best = None
    for cutoff in CUTOFFS:
        hidden_found, _, _, _, false = score(photos, cutoff)
        if false <= len(photos) // ONE_FALSE_PER and (best is None or hidden_found >= best[0]):
            best = (hidden_found, cutoff)
    return CUTOFFS[-1] if best is None else best[1]


def nms(boxes, scores, iou):
    """The (x, y, w, h, score) rows that survive non-maximum suppression."""
    if not len(boxes):
        return []
    keep = np.array(cv2.dnn.NMSBoxes(np.asarray(boxes).tolist(), np.asarray(scores).tolist(), FLOOR, iou)).reshape(-1)
    return [(*boxes[i], scores[i]) for i in keep]


def nanodet_anchors():
    """The anchor centers of the three NanoDet strides on a 416 px input."""
    rows = []
    for stride in NANO_STRIDES:
        size = NANO_SIZE // stride
        grid = np.arange(size) * stride + 0.5 * (stride - 1)
        xs, ys = np.meshgrid(grid, grid)
        rows.append(np.column_stack((xs.ravel(), ys.ravel())))
    return rows


NANO_ANCHORS = nanodet_anchors()


def decode_nanodet(outputs, width, height):
    """Person (x, y, w, h, score) boxes in a width by height picture from the 6 raw NanoDet outputs, in any order."""
    boxes, scores = [], []
    by_cells = sorted(outputs, key=lambda out: -out.shape[1])
    classes = [out for out in by_cells if out.shape[2] == NANO_CLASSES]
    regs = [out for out in by_cells if out.shape[2] == 4 * (NANO_REG_MAX + 1)]
    for stride, cls, reg, anchors in zip(NANO_STRIDES, classes, regs, NANO_ANCHORS):
        logits = reg.reshape(-1, NANO_REG_MAX + 1)
        spread = np.exp(logits - logits.max(axis=1, keepdims=True))
        reach = (spread / spread.sum(axis=1, keepdims=True) @ np.arange(NANO_REG_MAX + 1)).reshape(-1, 4) * stride
        left, top = anchors[:, 0] - reach[:, 0], anchors[:, 1] - reach[:, 1]
        right, bottom = anchors[:, 0] + reach[:, 2], anchors[:, 1] + reach[:, 3]
        left, right = np.clip((left, right), 0, NANO_SIZE) * width / NANO_SIZE
        top, bottom = np.clip((top, bottom), 0, NANO_SIZE) * height / NANO_SIZE
        boxes.append(np.column_stack((left, top, right - left, bottom - top)))
        scores.append(cls.reshape(len(anchors), -1)[:, 0])
    boxes, scores = np.concatenate(boxes), np.concatenate(scores)
    keep = scores >= FLOOR
    return nms(boxes[keep].tolist(), scores[keep].tolist(), NANO_IOU)


class NanoDet:
    """NanoDet person finder (OpenCV Zoo, Apache 2.0), class 0 of its 80 classes."""

    def __init__(self, model_dir=eyes.MODEL_DIR):
        path = Path(model_dir) / NANO_MODEL
        if not path.exists():
            raise FileNotFoundError(f"model file missing in {model_dir}, run python fetch.py")
        self.net = cv2.dnn.readNet(str(path))

    def find(self, image_bgr):
        """All person (x, y, w, h, score) boxes at or above 0.05, in this image's pixels."""
        height, width = image_bgr.shape[:2]
        small = cv2.resize(image_bgr, (NANO_SIZE, NANO_SIZE)).astype(np.float32)
        self.net.setInput(cv2.dnn.blobFromImage((small - NANO_MEAN) / NANO_STD))
        return decode_nanodet(self.net.forward(self.net.getUnconnectedOutLayersNames()), width, height)


def person_anchors():
    """The 2254 anchor centers MediaPipe's SSD makes for 224 px: strides 8, 16, 32, 32, 32 with 2, 2 and 6 anchors a cell."""
    return np.array([((x + 0.5) / size, (y + 0.5) / size) for size, per in ((28, 2), (14, 2), (7, 6)) for y in range(size) for x in range(size) for _ in range(per)])


PERSON_ANCHORS = person_anchors()


def body_box(hip, circle):
    """The (x, y, w, h) square around the full-body circle: centered on keypoint 0 (hip middle), half side = distance to keypoint 1."""
    radius = math.dist(hip, circle)
    return hip[0] - radius, hip[1] - radius, 2 * radius, 2 * radius


def clip_box(box, width, height):
    """The (x, y, w, h) box cut to fit a width by height picture."""
    left, top = min(max(box[0], 0), width), min(max(box[1], 0), height)
    right, bottom = min(max(box[0] + box[2], 0), width), min(max(box[1] + box[3], 0), height)
    return left, top, right - left, bottom - top


def decode_person(outputs, width, height, pad_bias):
    """Clipped person boxes from the 2 raw MediaPipe outputs, from keypoint 0 (hip middle) and keypoint 1 (body circle), not its face box."""
    raw_scores, raw_boxes = sorted(outputs, key=lambda out: out.shape[2])
    scores = 1 / (1 + np.exp(-np.clip(raw_scores[0, :, 0].astype(np.float64), -100, 100)))
    keep = scores >= FLOOR
    points = raw_boxes[0, keep, 4:8].reshape(-1, 2, 2) / PERSON_SIZE + PERSON_ANCHORS[keep][:, None, :]
    points = points * max(width, height) - pad_bias
    boxes = [clip_box(body_box(hip, circle), width, height) for hip, circle in points]
    return nms(boxes, scores[keep].tolist(), PERSON_IOU)


class MediaPipePerson:
    """MediaPipe person finder (OpenCV Zoo, Apache 2.0), whole body boxes from its hip and body circle keypoints."""

    def __init__(self, model_dir=eyes.MODEL_DIR):
        path = Path(model_dir) / PERSON_MODEL
        if not path.exists():
            raise FileNotFoundError(f"model file missing in {model_dir}, run python fetch.py")
        self.net = cv2.dnn.readNet(str(path))

    def find(self, image_bgr):
        """All person (x, y, w, h, score) boxes at or above 0.05, in this image's pixels."""
        height, width = image_bgr.shape[:2]
        ratio = PERSON_SIZE / max(height, width)
        rgb = (cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0 - 0.5) * 2
        small = cv2.resize(rgb, (int(width * ratio), int(height * ratio)))
        pad_h, pad_w = PERSON_SIZE - small.shape[0], PERSON_SIZE - small.shape[1]
        top, left = pad_h // 2, pad_w // 2
        padded = cv2.copyMakeBorder(small, top, pad_h - top, left, pad_w - left, cv2.BORDER_CONSTANT, value=0)
        self.net.setInput(padded.transpose(2, 0, 1)[np.newaxis])
        outputs = self.net.forward(self.net.getUnconnectedOutLayersNames())
        return decode_person(outputs, width, height, (np.array([left, top]) / ratio).astype(np.int32))


def yunet_faces():
    """A function giving every face (x, y, w, h) in a picture, with the same YuNet settings Eyes uses."""
    detector = cv2.FaceDetectorYN.create(str(eyes.MODEL_DIR / eyes.FACE_MODEL), "", (320, 320), score_threshold=eyes.FACE_CUTOFF)

    def faces(image_bgr):
        detector.setInputSize((image_bgr.shape[1], image_bgr.shape[0]))
        _, rows = detector.detect(image_bgr)
        return [] if rows is None else [tuple(row[:4]) for row in rows]

    return faces


def read_photo(path):
    """The photo shrunk so its longest side is at most 640, the way Eyes sees it."""
    image = cv2.imread(str(path))
    if image is None:
        sys.exit(f"I could not read {path}")
    height, width = image.shape[:2]
    scale = min(1.0, eyes.LONGEST_SIDE / max(height, width))
    if scale < 1.0:
        image = cv2.resize(image, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA)
    return image


def read_people(data_dir):
    """The people2.csv rows grouped by ImageID, in ImageID order."""
    groups = {}
    with (Path(data_dir) / "people2.csv").open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            groups.setdefault(row["ImageID"], []).append(row)
    return dict(sorted(groups.items()))


def pixel_box(row, width, height):
    """The (x, y, w, h) pixel box of one csv row."""
    x0, x1, y0, y1 = (float(row[key]) for key in ("XMin", "XMax", "YMin", "YMax"))
    return x0 * width, y0 * height, (x1 - x0) * width, (y1 - y0) * height


def blur(image):
    """The picture shrunk to 32 px wide and blown back up, so no face can be seen."""
    height, width = image.shape[:2]
    small = cv2.resize(image, (BLUR_WIDTH, max(1, round(height * BLUR_WIDTH / width))), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (width, height), interpolation=cv2.INTER_LINEAR)


def corners(box):
    """The two rounded corner points of an (x, y, w, h) box."""
    return (round(box[0]), round(box[1])), (round(box[0] + box[2]), round(box[1] + box[3]))


def save_gallery(folder, stamp, shots, cutoffs):
    """Write each shot as a blurred PNG with the labeled and found boxes drawn on it."""
    folder.mkdir(parents=True, exist_ok=True)
    for image_id, half, image, people, found_boxes in shots:
        canvas = blur(image)
        for person in people:
            cv2.rectangle(canvas, *corners(person), WHITE, 1)
        for (name, boxes), color in zip(found_boxes.items(), FINDER_COLORS):
            for box in boxes:
                if box[4] >= cutoffs[name]:
                    cv2.rectangle(canvas, *corners(box), color, 1)
        caption = f"{image_id} {half} " + " ".join(f"{name} {cutoff:.2f}" for name, cutoff in cutoffs.items())
        cv2.rectangle(canvas, (0, 0), (canvas.shape[1], 14), (200, 200, 200), -1)
        cv2.putText(canvas, caption, (2, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
        cv2.imwrite(str(folder / f"{stamp}-pod10-HB-176-{image_id}.png"), canvas)


def share(found_count, total):
    """Found over total with a percent."""
    return f"{found_count}/{total} ({100 * found_count / max(total, 1):.1f}%)"


def main(argv, finders=None, face_finder=None):
    """Pick each finder's cutoff on the lower half, score it on the upper half, print a markdown table."""
    parser = argparse.ArgumentParser()
    parser.add_argument("data_dir")
    parser.add_argument("--gallery")
    args = parser.parse_args(argv)
    finders = finders or {"NanoDet": NanoDet(), "MediaPipe": MediaPipePerson()}
    face_finder = face_finder or yunet_faces()
    groups = read_people(args.data_dir)
    images = Path(args.data_dir) / "images"
    for finder in finders.values():
        finder.find(read_photo(images / f"{next(iter(groups))}.jpg"))
    photos = {name: {"lower": [], "upper": []} for name in finders}
    times = {name: [] for name in finders}
    shots = []
    for image_id, rows in groups.items():
        image = read_photo(images / f"{image_id}.jpg")
        height, width = image.shape[:2]
        half = rows[0]["half"]
        boxes = [pixel_box(r, width, height) for r in rows if r["Kind"] == "person"]
        ignores = [pixel_box(r, width, height) for r in rows if r["Kind"] == "ignore"]
        faces = face_finder(image)
        people = [(box, face_hidden(box, faces)) for box in boxes]
        found_boxes = {}
        for name, finder in finders.items():
            start = time.perf_counter()
            found_boxes[name] = finder.find(image)
            if half == "upper":
                times[name].append((time.perf_counter() - start) * 1000)
            photos[name][half].append((people, found_boxes[name], ignores))
        if half == "upper" and any(hidden for _, hidden in people) and len(shots) < GALLERY_SIZE:
            shots.append((image_id, half, image, boxes, found_boxes))
    cutoffs = {name: pick_cutoff(photos[name]["lower"]) for name in finders}
    print("| finder | cutoff | face-hidden people found | all people found | false finds per photo | median ms | photos | people | face-hidden |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name in finders:
        upper = photos[name]["upper"]
        hidden_found, hidden_total, all_found, all_total, false = score(upper, cutoffs[name])
        print(
            f"| {name} | {cutoffs[name]:.2f} | {share(hidden_found, hidden_total)} | {share(all_found, all_total)} "
            f"| {false / len(upper):.2f} | {statistics.median(times[name]):.1f} | {len(upper)} | {all_total} | {hidden_total} |"
        )
    print()
    print(NOTE)
    if args.gallery:
        save_gallery(Path(args.gallery), datetime.now().strftime("%H%M"), shots, cutoffs)


if __name__ == "__main__":
    main(sys.argv[1:])
