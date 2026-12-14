import pytest

pytest.importorskip("cv2")

import accuracy


def test_poly_haven_photos_are_pinned_not_picked_from_a_live_list():
    ids = accuracy.POLYHAVEN_IDS
    assert isinstance(ids, tuple)
    assert len(set(ids)) == 25
