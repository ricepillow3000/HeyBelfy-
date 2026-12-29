import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body")]

from flap_ideas import BUILD_FIRST
from on_edge import DOOR, FLAT, ON_EDGE, fly_both, wide


def test_lying_flat_her_flaps_do_not_fit_a_bedroom_door_moving_or_still():
    assert [wide(FLAT), wide(FLAT, still=True)] == pytest.approx([0.90, 0.81], abs=0.005)
    assert [wide(FLAT, BUILD_FIRST), wide(FLAT, BUILD_FIRST, still=True)] == pytest.approx([0.96, 0.86], abs=0.005)
    assert wide(FLAT, still=True) > DOOR


def test_on_edge_she_fits_even_while_flapping():
    assert wide(ON_EDGE, still=True) < wide(ON_EDGE) < wide(ON_EDGE, BUILD_FIRST) < DOOR


def test_standing_up_does_not_make_her_faster_but_makes_her_sink_faster():
    flat, edge = fly_both()
    assert edge["forward"] == pytest.approx(flat["forward"], rel=0.1)
    assert edge["sinks"] > 1.5 * flat["sinks"]
    assert edge["blown"] > flat["blown"]
