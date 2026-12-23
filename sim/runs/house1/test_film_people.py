import json, sys, pathlib
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "python"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import film_people
import people

PERSON = {"pose": "stand", "at": [3.0, 1.0], "turn": 0.0, "lift": 0.0, "rect": [2.7, 0.85, 3.3, 1.15], "room": 0}
LOG = {"seed": 7, "level": 10, "line": "trip seed=7 end=landed steps=4/99 hard=0 left=0.20m people=1 touch=0 person_hard=0",
       "steps": [[0.5, 1.0, 0.0, False], [1.5, 1.0, 0.0, False], [2.2, 1.0, 0.0, False], [2.0, 2.0, 0.0, False], [1.0, 2.5, 0.0, False]],
       "people": [PERSON]}
WALKER = {**PERSON, "route": [[3.0, 1.0], [1.0, 2.0]], "stops": [0, 1], "waits": [0.0, 0.0], "speed": 1.0}
WALK_LOG = {**LOG, "people": [WALKER], "walks": [[[3.0, 1.0, 0.0]], [[3.0, 1.0, 0.0]], [[3.0, 1.0, 0.0]], [[1.0, 2.5, 0.0]], [[1.0, 2.0, 0.0]]]}


def test_only_a_trip_whose_exact_line_is_in_the_scored_results_is_filmed(tmp_path):
    results = tmp_path / "results.txt"
    results.write_text("settings: x\n" + LOG["line"] + "\nlevel 10: landed 1/1\n")
    film_people.check_scored(LOG, results)
    results.write_text("settings: x\n" + LOG["line"].replace("steps=4", "steps=5") + "\n")
    with pytest.raises(ValueError, match="not in"):
        film_people.check_scored(LOG, results)


def test_pictures_are_her_start_her_nearest_pass_by_each_person_and_her_last_step():
    assert film_people.shot_steps(LOG) == [0, 2, 4]


def test_every_picture_gets_a_proof_card_with_its_command_and_one_from_line_per_file(tmp_path):
    png = tmp_path / "step00002_close.png"
    png.write_bytes(b"png")
    files = [tmp_path / "results.txt", tmp_path / "trip.json"]
    card = film_people.proof_card(png, "python film_people.py a b c", files, "step 2 of 4, 0.50 m from person 0")
    text = card.read_text(encoding="utf-8").splitlines()
    assert card.name == "step00002_close.png.proof.txt"
    assert text[0] == "made by: python film_people.py a b c"
    assert [t for t in text if t.startswith("from: ")] == [f"from: {f.resolve()}" for f in files]
    assert "shows: step 2 of 4, 0.50 m from person 0" in text


def test_the_nearest_gap_to_a_person_is_from_her_middle_to_their_box():
    assert film_people.gap_to(PERSON["rect"], [2.2, 1.0]) == pytest.approx(0.5)
    assert film_people.gap_to(PERSON["rect"], [3.0, 1.0]) == 0.0
    json.dumps(LOG)


def test_a_walker_is_measured_where_they_are_at_that_step():
    assert film_people.rects_at(WALK_LOG, 3) == [people._box("stand", [1.0, 2.5], 0.0)]
    assert film_people.rects_at(LOG, 3) == [PERSON["rect"]]
    assert film_people.shot_steps(WALK_LOG) == [0, 4], "her nearest pass is when the walker came to her, not where they started"
    assert "0.34 m from person 0" in film_people.what(WALK_LOG, 4)
