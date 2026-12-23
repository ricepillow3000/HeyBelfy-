"""Runs the whole beam film maker, tiny, on the repo's own practice flight. It needs Blender and ffmpeg, like the other tests here."""
import json
import pathlib
import subprocess
import sys

SIM = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SIM / "blender"), str(SIM / "python" / "tests")]
import make_beam_film
from beam_flights import TRIP, repo_flight


def make(folder, moments):
    repo_flight(folder)
    table = folder / "table.json"
    table.write_text(json.dumps({"nose": {"rows": [{"soft_touches": 1, "hard_hits": 0}]}}))
    return subprocess.run([sys.executable, str(SIM / "blender" / "make_beam_film.py"), str(folder / "repo_flight.json"), str(table), str(folder), "--moments", moments, "--shapes", "wide", "--speed", "12",
                           "--percent", "10", "--samples", "1", "--blenders", "1"], check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)


def test_a_film_drawn_by_blender_matches_its_flight(tmp_path):
    done = make(tmp_path, "30-32")
    assert done.returncode == 0, done.stdout + done.stderr
    film = json.loads((tmp_path / "wide.json").read_text())
    assert len(film["pictures"]) == 5 and (tmp_path / "wide.mp4").stat().st_size > 1000
    assert film["flight_sha256"] == make_beam_film.sha(tmp_path / "repo_flight.json") != make_beam_film.sha(TRIP)
    said = (tmp_path / "wide.mp4.proof.txt").read_text(encoding="utf-8").splitlines()
    assert said[0].startswith("made by: ") and said[1] == f"from: {tmp_path / 'repo_flight.json'}"


def test_a_moment_where_a_beam_stops_in_the_air_is_refused(tmp_path):
    done = make(tmp_path, "42.4-43.2")
    assert done.returncode != 0 and "empty air" in done.stderr
    assert not (tmp_path / "wide.mp4.proof.txt").exists()
