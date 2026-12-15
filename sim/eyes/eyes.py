import math
from pathlib import Path

import cv2
import numpy as np

LABELS = ("no_face", "happy", "sad", "neutral")
FEELINGS = ("angry", "disgust", "fearful", "happy", "neutral", "sad", "surprised")
TO_LABEL = {
    "happy": "happy",
    "neutral": "neutral",
    "sad": "sad",
    "angry": "sad",
    "disgust": "sad",
    "fearful": "sad",
    "surprised": "neutral",
}

DOINGS = ("facing", "looking_away", "waving", "gone")
SLOT_FEELINGS = ("happy", "sad", "neutral", "no_face")
TURN_LIMIT = 0.17
FOV_DEG = 55.35
EYE_GAP_M = 0.063
FACE_PER_EYE_GAP = 2.93
FACE_CUTOFF = 0.85
FEEL_LIMIT = 0.7

MODEL_DIR = Path(__file__).resolve().parent / "models"
FACE_MODEL = "face_detection_yunet_2023mar.onnx"
FEELING_MODEL = "facial_expression_recognition_mobilefacenet_2022july.onnx"

LONGEST_SIDE = 640
FACE_SIZE = 112
STANDARD_POINTS = np.array(
    [[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366], [41.5493, 92.3655], [70.7299, 92.2041]],
)
_X, _Y = STANDARD_POINTS.T
FIT_ROWS = np.vstack(
    (
        np.column_stack((_X, _Y, np.ones(5), np.zeros(5))),
        np.column_stack((_Y, -_X, np.zeros(5), np.ones(5))),
    )
)


def turn_of(face):
    """Nose offset from the eyes' middle, divided by the gap between the eyes."""
    right_eye_x, left_eye_x, nose_x = face[4], face[6], face[8]
    return abs(nose_x - (right_eye_x + left_eye_x) / 2) / max(abs(left_eye_x - right_eye_x), 1e-6)


def gap_ratio(face):
    """Face box height divided by the gap between the eyes, in pixels."""
    return face[3] / max(abs(face[6] - face[4]), 1e-6)


def where_of(face, width):
    """The (sin, cos, meters) of a face box in a picture this many pixels wide, bearing positive to Belfy's left."""
    focal = (width / 2) / math.tan(math.radians(FOV_DEG / 2))
    angle = math.atan((width / 2 - face[0] - face[2] / 2) / focal)
    return math.sin(angle), math.cos(angle), focal * EYE_GAP_M * FACE_PER_EYE_GAP / face[3]


def slots(label, doing):
    """The 8 brain numbers: one-hot of the feeling, then one-hot of the doing, zeros for a None half."""
    for word, words in ((label, SLOT_FEELINGS), (doing, DOINGS)):
        if word is not None and word not in words:
            raise ValueError(f"unknown word {word!r}")
    return [float(word == label) for word in SLOT_FEELINGS] + [float(word == doing) for word in DOINGS]


class Eyes:
    """Reads one photo and says what the face feels, all on this computer."""

    def __init__(self, model_dir=MODEL_DIR):
        face_path = Path(model_dir) / FACE_MODEL
        feeling_path = Path(model_dir) / FEELING_MODEL
        if not (face_path.exists() and feeling_path.exists()):
            raise FileNotFoundError(f"model files missing in {model_dir}, run python fetch.py")
        self.finder = cv2.FaceDetectorYN.create(str(face_path), "", (320, 320), score_threshold=FACE_CUTOFF)
        self.net = cv2.dnn.readNet(str(feeling_path))

    def find(self, image_bgr):
        """The (resized image, biggest face row) pair, face is None when there is no face."""
        height, width = image_bgr.shape[:2]
        scale = min(1.0, LONGEST_SIDE / max(height, width))
        if scale < 1.0:
            image_bgr = cv2.resize(image_bgr, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA)
            height, width = image_bgr.shape[:2]
        self.finder.setInputSize((width, height))
        _, faces = self.finder.detect(image_bgr)
        return image_bgr, None if faces is None else max(faces, key=lambda row: row[2] * row[3])

    def read(self, image_bgr, face):
        """The 7 raw scores for one found face."""
        points = face[4:14].reshape(5, 2)
        sc, ss, tx, ty = np.linalg.lstsq(FIT_ROWS, np.concatenate((points[:, 0], points[:, 1])), rcond=None)[0]
        matrix = cv2.invertAffineTransform(np.array([[sc, ss, tx], [-ss, sc, ty]]))
        aligned = cv2.warpAffine(image_bgr, matrix, (FACE_SIZE, FACE_SIZE))
        rgb = cv2.cvtColor(aligned, cv2.COLOR_BGR2RGB)
        blob = cv2.dnn.blobFromImage(((rgb / 255.0) - 0.5) / 0.5)
        self.net.setInput(blob, "data")
        return self.net.forward("label")[0]

    def scores(self, image_bgr):
        """The 7 raw scores for the biggest face, or None when there is no face."""
        image_bgr, face = self.find(image_bgr)
        return None if face is None else self.read(image_bgr, face)

    def turn(self, image_bgr):
        """How far the nose sits from the middle of the eyes, in eye gaps, or None when there is no face."""
        return None if (face := self.find(image_bgr)[1]) is None else turn_of(face)

    def sense(self, image_bgr):
        """The (label, doing, sin, cos, meters) of the biggest face, all zeros for the numbers when there is none."""
        image_bgr, face = self.find(image_bgr)
        if face is None:
            return "no_face", "gone", 0.0, 0.0, 0.0
        turn = turn_of(face)
        label = "neutral" if turn >= FEEL_LIMIT else TO_LABEL[FEELINGS[int(np.argmax(self.read(image_bgr, face)))]]
        return (label, "looking_away" if turn > TURN_LIMIT else "facing") + where_of(face, image_bgr.shape[1])

    def see(self, image_bgr):
        """The (label, doing) pair from one look at the photo."""
        return self.sense(image_bgr)[:2]

    def feeling(self, image_bgr):
        """One of the 7 feeling names, or None when there is no face."""
        scores = self.scores(image_bgr)
        return None if scores is None else FEELINGS[int(np.argmax(scores))]

    def label(self, image_bgr):
        """One of LABELS."""
        feeling = self.feeling(image_bgr)
        return "no_face" if feeling is None else TO_LABEL[feeling]
