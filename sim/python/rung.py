"""Did this lesson's attempt pass all 3 seeds? Run: python rung.py <lesson>
Reads the exam log, since seeds run as separate gate.py processes and none of them can say it alone."""
import json
import sys
from pathlib import Path

import gate


def report(lesson, path):
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    official = [h for h in map(json.loads, lines) if h["lesson"] == lesson and "attempt_id" in h]
    out = []
    for attempt in dict.fromkeys(h["attempt_id"] for h in official):
        passed = sorted({h["seed"] for h in official if h["attempt_id"] == attempt and h["passed"]})
        out.append(f"attempt {attempt}: seeds passed so far {passed}")
        if {0, 1, 2} <= set(passed):
            out.append(f"RUNG PASSED: {lesson} attempt {attempt}, set passed=True in lessons.py")
    return "\n".join(out)


if __name__ == "__main__":
    print(report(sys.argv[1], gate.exams_path(Path(__file__).resolve().parent)))
