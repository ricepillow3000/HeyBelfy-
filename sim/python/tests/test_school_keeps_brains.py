"""The door school never replaces a finished brain. GitHub has no torch or numba, so stand-ins take their place."""
import importlib
import json
import os
import pathlib
import sys
from unittest import mock

import pytest

SCHOOL = pathlib.Path(__file__).resolve().parents[2] / "runs" / "door_school"


class Practised(Exception):
    pass


class Crash(Exception):
    pass


@pytest.fixture
def school(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    monkeypatch.syspath_prepend(SCHOOL)
    monkeypatch.chdir(tmp_path)
    fake = {"flock": mock.MagicMock(**{"town.side_effect": Practised}), "real_body": mock.MagicMock(), "cross_house": mock.MagicMock()}
    with mock.patch.dict(sys.modules, {**fake, "torch": mock.MagicMock(**{"nn.Module": object})}):
        loaded = importlib.import_module("school")
        monkeypatch.setattr(loaded, "HERE", tmp_path)
        monkeypatch.setattr(loaded, "idle", lambda: None)
        yield loaded


@pytest.mark.parametrize("used, words", [("saved/paddles/nose_0.json", []), ("saved/paddles/nose_0.tmp", []), ("mine.json", ["--out", "mine.json"])], ids=["its own name", "a save that never got its name", "a name I picked"])
def test_a_used_name_is_refused_before_any_practice(school, tmp_path, used, words):
    brain = tmp_path / used
    brain.parent.mkdir(parents=True, exist_ok=True)
    brain.write_text("a finished brain", encoding="utf-8")
    with pytest.raises(SystemExit, match="Pick a new name"):
        school.main(["learn", "nose", "0", *words])
    assert brain.read_text(encoding="utf-8") == "a finished brain"


def test_a_new_name_still_practises(school, tmp_path):
    (tmp_path / "mine.json").write_text("a finished brain", encoding="utf-8")
    with pytest.raises(Practised):
        school.main(["learn", "nose", "0", "--out", "new.json"])


def test_a_save_that_stops_halfway_leaves_the_old_file_whole(school, tmp_path, monkeypatch):
    brain = tmp_path / "nose_0.json"
    school.keep(brain, {"layers": "old", "fingerprint": "1"})

    def stop(file):
        os.ftruncate(file, 5)
        raise Crash

    monkeypatch.setattr(os, "fsync", stop)
    with pytest.raises(Crash):
        school.keep(brain, {"layers": "new", "fingerprint": "2"})
    assert json.loads(brain.read_text(encoding="utf-8"))["layers"] == "old"
