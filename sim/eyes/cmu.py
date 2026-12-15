import sys
from pathlib import Path

import cv2

import eyes

POSES = ("straight", "left", "right", "up")
EXPRESSIONS = ("happy", "sad", "neutral", "angry")
COLUMNS = ("happy", "sad", "neutral", "no_face")
SMALL_COPIES = ("_2.pgm", "_4.pgm")


def parse(path):
    """The (person, pose, expression, eyes) from a CMU file name."""
    person, pose, expression, looks = Path(path).stem.split("_")
    return person, pose, expression, looks


def tally(rows):
    """Count rows of (pose, expression, said, raw, turn) into the report numbers."""
    tables = {e: {p: dict.fromkeys(COLUMNS, 0) for p in POSES} for e in EXPRESSIONS}
    cut = dict.fromkeys(POSES, 0)
    bad = 0
    for pose, expression, said, raw, turn in rows:
        tables[expression][pose][said] += 1
        if expression == "sad":
            cut[pose] += raw == "sad" and turn >= eyes.FEEL_LIMIT and said == "neutral"
            bad += pose != "straight" and said == "happy"
    return {"tables": tables, "sad_neutral_by_turn": cut, "turned_sad_happy": bad}


def report(counts):
    """The markdown text for the tally."""
    lines = []
    for expression in EXPRESSIONS:
        lines += [f"### True expression: {expression}", "", "| pose | " + " | ".join(COLUMNS) + " |", "|---|---|---|---|---|"]
        lines += [f"| {pose} | " + " | ".join(str(counts["tables"][expression][pose][c]) for c in COLUMNS) + " |" for pose in POSES]
        lines.append("")
    lines += ["### Sad came out neutral because of the turn limit", ""]
    lines += [f"- {pose}: {counts['sad_neutral_by_turn'][pose]}" for pose in POSES]
    lines += [
        "",
        f"### Turned sad faces read as happy: {counts['turned_sad_happy']}",
        "",
        "The photos are 128x120 grey, unlike the ESP32 color frames. They are not resized: find only shrinks a picture whose",
        f"longest side is over {eyes.LONGEST_SIDE}, and they are far smaller, so the face finder sees them at 128x120 as they are.",
    ]
    return "\n".join(lines)


def main(argv, finder=None):
    """Read every full size CMU photo in a folder, print the report and write nothing."""
    finder = finder or eyes.Eyes()
    rows = []
    for path in sorted(Path(argv[0]).rglob("*.pgm")):
        if path.name.endswith(SMALL_COPIES):
            continue
        _, pose, expression, _ = parse(path)
        grey = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        image = cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)
        turn = finder.turn(image)
        rows.append((pose, expression, finder.sense(image)[0], finder.label(image), 0.0 if turn is None else turn))
    print(report(tally(rows)))


if __name__ == "__main__":
    main(sys.argv[1:])
