import hashlib

import pytest

import fetch

BODY = b"pretend model"
GOOD = hashlib.sha256(BODY).hexdigest()


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "source.bin"
    path.write_bytes(BODY)
    return path.as_uri()


def test_good_download_lands_with_no_part_file_left(tmp_path, source):
    fetch.fetch_one("m.onnx", source, GOOD, tmp_path / "models")
    assert (tmp_path / "models" / "m.onnx").read_bytes() == BODY
    assert not list((tmp_path / "models").glob("*.part"))


def test_bad_fingerprint_leaves_nothing_behind(tmp_path, source):
    with pytest.raises(SystemExit):
        fetch.fetch_one("m.onnx", source, "0" * 64, tmp_path / "models")
    assert list((tmp_path / "models").iterdir()) == []


def test_file_that_is_already_right_is_not_downloaded_again(tmp_path):
    (tmp_path / "m.onnx").write_bytes(BODY)
    fetch.fetch_one("m.onnx", "file:///does/not/exist", GOOD, tmp_path)
