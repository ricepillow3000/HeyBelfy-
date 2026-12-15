import statistics
import sys
from pathlib import Path

import cv2

import accuracy
import cmu
import eyes

HEAD = "| photos | happy read as happy | neutral read as neutral | face found |"


def scale_of(cmu_heights, london_heights):
    """The shrink that turns the London median face height into the CMU median."""
    return statistics.median(cmu_heights) / statistics.median(london_heights)


def cmu_like(image, scale):
    """The picture as grey, back to 3 channels, shrunk by scale with INTER_AREA."""
    grey = cv2.cvtColor(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    height, width = grey.shape[:2]
    return cv2.resize(grey, (max(1, round(width * scale)), max(1, round(height * scale))), interpolation=cv2.INTER_AREA)


def tally(rows):
    """The (right, total) for happy and neutral photos and for faces found, from (truth, said) rows."""
    happy = [said for truth, said in rows if truth == "happy"]
    neutral = [said for truth, said in rows if truth == "neutral"]
    return {
        "happy": (happy.count("happy"), len(happy)),
        "neutral": (neutral.count("neutral"), len(neutral)),
        "found": (sum(said != "no_face" for _, said in rows), len(rows)),
    }


def row_text(name, counts):
    """One markdown table row."""
    return f"| {name} | " + " | ".join(f"{right}/{total} ({100 * right / total:.1f}%)" for right, total in (counts["happy"], counts["neutral"], counts["found"])) + " |"


def cmu_heights(finder, folder):
    """Face box heights on the full size straight CMU photos where a face was found."""
    heights = []
    for path in sorted(Path(folder).rglob("*.pgm")):
        if path.name.endswith(cmu.SMALL_COPIES) or cmu.parse(path)[1] != "straight":
            continue
        image = cv2.cvtColor(cv2.imread(str(path), cv2.IMREAD_GRAYSCALE), cv2.COLOR_GRAY2BGR)
        face = finder.find(image)[1]
        if face is not None:
            heights.append(float(face[3]))
    return heights


def main(argv, finder=None, london=None):
    """Read the held out London front photos full size and CMU-like, print a markdown table and write nothing."""
    finder = finder or eyes.Eyes()
    london = london if london is not None else accuracy.london_photos()
    _, calibration = accuracy.split_people([(path, truth) for path, truth, _ in london])
    seen = []
    for path, truth, _ in london:
        if path.stem[:3] not in calibration:
            seen.append((truth, *finder.find(cv2.imread(str(path)))))
    heights = [float(face[3]) for _, _, face in seen if face is not None]
    cmu_found = cmu_heights(finder, argv[0])
    scale = scale_of(cmu_found, heights)
    full = [(truth, finder.sense(image)[0]) for truth, image, _ in seen]
    small = [(truth, finder.sense(cmu_like(image, scale))[0]) for truth, image, _ in seen]
    print(f"CMU straight median face height: {statistics.median(cmu_found):.1f} pixels on {len(cmu_found)} photos")
    print(f"London held-out median face height: {statistics.median(heights):.1f} pixels on {len(heights)} photos")
    print(f"scale: {scale:.3f}\n")
    print(HEAD)
    print("|---|---|---|---|")
    print(row_text("full-size", tally(full)))
    print(row_text("CMU-like", tally(small)))


if __name__ == "__main__":
    main(sys.argv[1:])
