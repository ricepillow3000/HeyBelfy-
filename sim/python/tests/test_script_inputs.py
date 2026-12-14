import re
import subprocess
from pathlib import Path

SIM = Path(__file__).resolve().parents[2]


def uses(flag):
    pattern = f"(^|[^[:alnum:]_-]){flag}($|[^[:alnum:]_-])"
    found = subprocess.run(["git", "grep", "-c", "-I", "-E", "-e", pattern], cwd=SIM.parent, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL).stdout
    return sum(int(row.rpartition(":")[2]) for row in found.splitlines())


def test_every_flag_a_script_offers_is_passed_or_documented():
    offered = [(script.name, flag) for script in [*SIM.glob("python/*.py"), *SIM.glob("blender/*.py")]
               for flag in re.findall(r"add_argument\((?:[\"']-\w[\"'],\s*)?[\"'](--[\w-]+)", script.read_text(encoding="utf-8"))]
    unused = [f"{name} {flag}" for name, flag in offered if uses(flag) < 2]
    assert offered and not unused, (
        f"Nothing passes or documents these flags: {unused}. Delete the flag and use a fixed value, "
        "or pass it from a test or write it in the script's Run: line")
