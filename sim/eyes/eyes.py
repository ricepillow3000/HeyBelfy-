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


class Eyes:
    """Reads one photo and says what the face feels, all on this computer."""

    def __init__(self, model_dir=MODEL_DIR):
        face_path = Path(model_dir) / FACE_MODEL
        feeling_path = Path(model_dir) / FEELING_MODEL
        if not (face_path.exists() and feeling_path.exists()):
            raise FileNotFoundError(f"model files missing in {model_dir}, run python fetch.py")
        self.finder = cv2.FaceDetectorYN.create(str(face_path), "", (320, 320), score_threshold=0.9)
        self.net = cv2.dnn.readNet(str(feeling_path))

    def scores(self, image_bgr):
        """The 7 raw scores for the biggest face, or None when there is no face."""
        height, width = image_bgr.shape[:2]
        scale = min(1.0, LONGEST_SIDE / max(height, width))
        if scale < 1.0:
            image_bgr = cv2.resize(image_bgr, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA)
            height, width = image_bgr.shape[:2]
        self.finder.setInputSize((width, height))
        _, faces = self.finder.detect(image_bgr)
        if faces is None:
            return None
        face = max(faces, key=lambda row: row[2] * row[3])
        points = face[4:14].reshape(5, 2)
        sc, ss, tx, ty = np.linalg.lstsq(FIT_ROWS, np.concatenate((points[:, 0], points[:, 1])), rcond=None)[0]
        matrix = cv2.invertAffineTransform(np.array([[sc, ss, tx], [-ss, sc, ty]]))
        aligned = cv2.warpAffine(image_bgr, matrix, (FACE_SIZE, FACE_SIZE))
        rgb = cv2.cvtColor(aligned, cv2.COLOR_BGR2RGB)
        blob = cv2.dnn.blobFromImage(((rgb / 255.0) - 0.5) / 0.5)
        self.net.setInput(blob, "data")
        return self.net.forward("label")[0]

    def feeling(self, image_bgr):
        """One of the 7 feeling names, or None when there is no face."""
        scores = self.scores(image_bgr)
        return None if scores is None else FEELINGS[int(np.argmax(scores))]

    def label(self, image_bgr):
        """One of LABELS."""
        feeling = self.feeling(image_bgr)
        return "no_face" if feeling is None else TO_LABEL[feeling]
