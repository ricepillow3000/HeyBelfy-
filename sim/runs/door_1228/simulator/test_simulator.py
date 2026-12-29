import pathlib
import sys

import pytest

pytest.importorskip("numba")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import crew
import pilots
import score

TONIGHT = {
    ("map", 0.0): ("123123123123123123123123123123", 0),
    ("map", 0.05): ("122102103122122122123121123100", 18),
    ("forward", 0.05): ("000000000100001011010000100100", 19),
    ("never", 0.05): ("000000000000000012000000000000", 0),
    ("calm_1", 0.0): ("000101001010000002002000000000", 0),
    ("calm_1", 0.05): ("000002000001100010010000000100", 15),
    ("sure_1", 0.0): ("000022121111120022022121021100", 0),
}


@pytest.fixture(scope="module")
def town():
    return crew.build_town(crew.SCORE_HOMES[:10], (0.71,))


@pytest.mark.parametrize("name, air", TONIGHT)
def test_every_trip_finds_the_same_rooms_as_tonight(town, name, air):
    rooms, hits = score.trips(town, name, air)
    assert ("".join(map(str, rooms)), hits.sum()) == TONIGHT[name, air]


def test_a_brain_that_ignores_the_door_note_flies_the_same(town, monkeypatch):
    layers = pilots.brain_layers("calm_1")
    deaf = {**layers, "eye.weight": [row + [0.0] * 3 for row in layers["eye.weight"]]}
    monkeypatch.setattr(pilots, "brain_layers", lambda name: deaf)
    assert "".join(map(str, score.trips(town, "deaf", 0.0)[0])) == TONIGHT["calm_1", 0.0][0]


def test_only_the_homes_we_share_can_be_built():
    with pytest.raises(SystemExit):
        crew.build_town([47_100], (0.71,))


@pytest.mark.parametrize("words, why", [(["calm"], "already in brains"), (["brand_new", "--moves", "0.5"], "0.52 million")])
def test_practice_never_replaces_a_brain_or_saves_an_untaught_one(words, why, monkeypatch, capsys):
    pytest.importorskip("torch")
    import practise

    monkeypatch.setattr(sys, "argv", ["practise.py", *words])
    monkeypatch.setattr(crew, "build_town", lambda *_: pytest.fail("it went on to practise"))
    with pytest.raises(SystemExit):
        practise.main()
    assert why in capsys.readouterr().err


@pytest.mark.parametrize("note", [False, True])
def test_a_short_practice_changes_the_brain_and_saves_one_that_flies(town, note, tmp_path, monkeypatch):
    pytest.importorskip("torch").set_num_threads(1)
    import practise

    start = pilots.brain_layers("calm_1")
    monkeypatch.setattr(pilots, "brain_layers", lambda name: start)
    monkeypatch.setattr(pilots, "BRAINS", tmp_path)
    for name, small in {"DEVICE": "cpu", "COPIES": 8, "LENGTH": 4, "WARM_ROUNDS": 1}.items():
        monkeypatch.setattr(practise, name, small)
    practise.practise("new", 1, 64, "calm_1", note, town)
    monkeypatch.undo()
    monkeypatch.setattr(pilots, "BRAINS", tmp_path)
    saved = pilots.brain_layers("new_1")
    assert saved["will.bias"] != start["will.bias"]
    assert len(saved["eye.weight"][0]) == (43 if note else 40)
    assert len(score.trips(town, "new_1", 0.0)[0]) == 30
