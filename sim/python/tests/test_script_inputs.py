import re
import subprocess
from collections import Counter
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]


def uses():
    """How many lines in the repo use each flag, from one search instead of one per flag."""
    found = subprocess.run(["git", "grep", "-h", "-I", "-e", "--[[:alnum:]_-]"], cwd=SIM.parent, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, check=True).stdout
    return Counter(flag for line in found.split("\n") for flag in set(re.findall(r"(?<![A-Za-z0-9_-])--[A-Za-z0-9_-]+", line)))


def test_every_flag_a_script_offers_is_passed_or_documented():
    offered = [(script.name, flag) for script in [*SIM.glob("python/*.py"), *SIM.glob("blender/*.py")]
               for flag in re.findall(r"add_argument\((?:[\"']-\w[\"'],\s*)?[\"'](--[\w-]+)", script.read_text(encoding="utf-8"))]
    used = uses()
    unused = [f"{name} {flag}" for name, flag in offered if used[flag] < 2]
    assert offered and not unused, (
        f"Nothing passes or documents these flags: {unused}. Delete the flag and use a fixed value, "
        "or pass it from a test or write it in the script's Run: line")
