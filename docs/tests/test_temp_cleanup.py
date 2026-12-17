import subprocess, sys, tempfile
from pathlib import Path


def test_temp_folders_land_where_pytest_cleans_up(tmp_path_factory):
    base = tmp_path_factory.getbasetemp()
    mine = Path(tempfile.mkdtemp())
    child = Path(subprocess.run([sys.executable, "-c", "import tempfile; print(tempfile.mkdtemp())"], stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip())
    for folder in (mine, child):
        assert base in folder.parents, f"{folder} is outside pytest's temp folder, so nothing deletes it: point TMP at pytest's basetemp in conftest.py"
