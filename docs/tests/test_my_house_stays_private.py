import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()


def test_git_ignores_everything_in_johns_house_folder():
    files = [f"sim/my_house/{name}" for name in ("home.txt", "home.json", "home_homes.json", "home_flights.svg", "home.json.new", "scan.usdz", "photos/kitchen.jpg")]
    assert _git("check-ignore", "--no-index", *files) == files, "John's house could be pushed: put sim/my_house/.gitignore back"


def test_the_repos_own_ignore_file_names_the_folder_too():
    assert "sim/my_house/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_nobody_forced_a_file_of_johns_house_into_git():
    assert _git("ls-files", "sim/my_house") == ["sim/my_house/.gitignore"], "take it out with git rm --cached before you push"
