import os
import tempfile


def pytest_sessionstart(session):
    tmp = str(session.config._tmp_path_factory.mktemp("tmp", numbered=False))
    for name in ("TMPDIR", "TEMP", "TMP"):
        os.environ[name] = tmp
    tempfile.tempdir = tmp
