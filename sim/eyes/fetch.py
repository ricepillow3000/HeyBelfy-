import hashlib
import sys
import urllib.request
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent / "models"
MODELS = {
    "face_detection_yunet_2023mar.onnx": (
        "https://huggingface.co/opencv/face_detection_yunet/resolve/3cc26e7f1014a5ee5d74a42acee58bafc9d0a310/face_detection_yunet_2023mar.onnx",
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    ),
    "facial_expression_recognition_mobilefacenet_2022july.onnx": (
        "https://huggingface.co/opencv/facial_expression_recognition/resolve/b473270576eabddaacffd08adb4bed27b3fc54e6/facial_expression_recognition_mobilefacenet_2022july.onnx",
        "4f61307602fc089ce20488a31d4e4614e3c9753a7d6c41578c854858b183e1a9",
    ),
}


def sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch_one(name, url, sha256, model_dir):
    model_dir.mkdir(exist_ok=True)
    path = model_dir / name
    if path.exists() and sha256_of(path) == sha256:
        print(f"have {name}")
        return
    part = model_dir / f"{name}.part"
    urllib.request.urlretrieve(url, part)
    if sha256_of(part) != sha256:
        part.unlink()
        sys.exit(f"{name} did not match its fingerprint, I deleted it")
    part.replace(path)
    print(f"got {name}")


def main():
    for name, (url, sha256) in MODELS.items():
        fetch_one(name, url, sha256, MODEL_DIR)


if __name__ == "__main__":
    main()
