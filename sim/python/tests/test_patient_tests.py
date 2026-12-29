import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HURRY = re.compile(r"(?:timeout ?= ?|\.wait\()([1-9]|[1-5]\d)(?:\.\d+)?\b")


def test_no_test_gives_a_busy_computer_less_than_a_minute():
    files = subprocess.run(["git", "ls-files", "sim/**/test_*.py", "hardware/prototype-1/laptop/test_*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    hurried = [f"{name}:{n}: {line.strip()}" for name in files
               for n, line in enumerate((ROOT / name).read_text(encoding="utf-8").splitlines(), 1) if HURRY.search(line)]
    assert files and not hurried, "A busy computer can miss this wait and fail for no reason. Wait 60 seconds or more:\n" + "\n".join(hurried)
