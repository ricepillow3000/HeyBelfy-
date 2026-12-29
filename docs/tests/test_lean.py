import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "sim"
PYTHON, BLENDER = str(SIM / "python"), str(SIM / "blender")
OUTSIDE_API = {
    "close_connection": "http.server reads close_connection on a request handler",
    "logger": "FakePPO.set_logger matches SB3's signature",
    "n_stack": "the fake VecFrameStack is called with n_stack=",
    "old_body": "pytest runs fixtures named in usefixtures",
    "pytestmark": "pytest reads a module's pytestmark",
    "a_clean_commit_in_a_temp_folder": "pytest runs autouse fixtures by itself",
    "a_starting_brain_in_a_temp_folder": "pytest runs autouse fixtures by itself",
    "nothing_touches_the_real_log": "pytest runs autouse fixtures by itself",
    "stand_ins": "pytest runs autouse fixtures by itself",
    "do_GET": "http.server calls a test server's handler by the request's method name",
    "do_HEAD": "http.server calls a test server's handler by the request's method name",
    "log_message": "http.server calls it to log, the test servers keep quiet",
}
SAFE_ENOUGH = {
    "S101": "pytest needs assert",
    "S310": "the fetch starts only from https urls, and every file is pinned by sha256 in textures.json",
    "S603": "every subprocess call passes a fixed list and never a shell",
    "S607": "tests start git, godot and blender by name on purpose",
}
NOT_ON_GITHUB = ["tkinter", "torch", "stable_baselines3", "train", "matplotlib", "PIL", "sounddevice", "ziglang"]
LOADED_ON_GITHUB = ("hardware/", "robot/", "sim/python/", "sim/runs/power/", "sim/runs/real_body/", "sim/runs/sim_to_real/")
RUNS_AT_HOME = ("/train.py", "/evaluate.py", "/snapshot.py")


def tool(name, *args):
    done = subprocess.run([sys.executable, "-m", name, *args], cwd=ROOT, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert not done.stderr, f"{name} complained. Fix what it says below. If it is missing, install the ruff and vulture pins from .github/workflows/agent-automerge.yml\n{done.stderr}"
    return done


def python_files(*folders):
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "*.py"], cwd=ROOT, capture_output=True, encoding="utf-8", check=True, stdin=subprocess.DEVNULL)
    return [path for path in listed.stdout.split("\0") if path.startswith(folders or "") and (ROOT / path).is_file()]


def test_no_unused_imports_variables_functions_or_settings():
    ruff = tool("ruff", "check", "--isolated", "--no-cache", "--select", "F,B007", "--output-format", "concise", *python_files())
    python = tool("vulture", PYTHON, "--min-confidence", "60", "--ignore-names", ",".join(OUTSIDE_API))
    blender = [line for line in tool("vulture", BLENDER, "--min-confidence", "60").stdout.splitlines() if "unused attribute" not in line]
    assert ruff.returncode == python.returncode == 0 and not blender, (
        "This code is never used. Delete it, or use it in this same change. Only a name an outside API needs goes in "
        "OUTSIDE_API (gymnasium, SB3, pytest) in docs/tests/test_lean.py, with the reason:\n" + "\n".join([ruff.stdout, python.stdout, *blender]))


def test_github_can_load_every_file_its_tests_need():
    files = [path for path in python_files(*LOADED_ON_GITHUB) if not path.endswith(RUNS_AT_HOME)]
    ruff = tool("ruff", "check", "--isolated", "--no-cache", "--select", "TID253", "--config", f"lint.flake8-tidy-imports.banned-module-level-imports={NOT_ON_GITHUB}",
                "--output-format", "concise", *files)
    assert ruff.returncode == 0, (
        "GitHub's computer doesn't have this, so its tests stop before they start. Import it inside the function that "
        "uses it, or in a test with pytest.importorskip:\n" + ruff.stdout)


def test_no_unsafe_calls():
    ruff = tool("ruff", "check", "--isolated", "--no-cache", "--select", "S", "--ignore", ",".join(SAFE_ENOUGH), "--output-format", "concise", PYTHON, BLENDER)
    assert ruff.returncode == 0, (
        "This call is unsafe (eval, exec, pickle, a shell, a network call, a secret, a temp path). Load only our own files "
        "with json, pass subprocess a fixed list, and keep secrets out of the code:\n" + ruff.stdout)
