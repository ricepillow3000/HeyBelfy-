import runpy
import sys
from pathlib import Path
from types import ModuleType

import pytest

import export_brain


class Loaded(Exception):
    pass


def test_export_loads_zips_only_from_our_models_folder(tmp_path, monkeypatch):
    outside = tmp_path / "not_ours_hb110.zip"
    outside.write_bytes(b"a zip from somewhere else")

    def load(path, **kw):
        raise Loaded(path)

    sb3 = ModuleType("stable_baselines3")
    sb3.PPO = type("PPO", (), {"load": staticmethod(load)})
    monkeypatch.setitem(sys.modules, "stable_baselines3", sb3)
    monkeypatch.setattr(sys, "argv", ["export_brain.py", str(outside)])
    with pytest.raises((Loaded, SystemExit)) as hit:
        runpy.run_path(str(Path(export_brain.__file__)), run_name="__main__")
    assert str(export_brain.MODEL.parent / outside.name) in str(hit.value), (
        f"export_brain.py tried {hit.value}. PPO.load unpickles the zip, so a zip from outside sim/models could run code: "
        "take only the file name of the argument and look for it in sim/models")
