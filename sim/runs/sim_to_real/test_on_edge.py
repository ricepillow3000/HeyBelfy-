import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body")]

import flight
from on_edge import DOOR, FLAT, ON_EDGE, fly_both, wide


def test_flat_and_flapping_she_is_wider_than_a_bedroom_door():
    assert 2 * flight.RADIUS < DOOR < wide(FLAT)
    assert wide(FLAT, tucked=True) == pytest.approx(2 * flight.RADIUS)


def test_on_edge_she_fits_even_while_flapping():
    assert wide(ON_EDGE, tucked=True) < wide(ON_EDGE) < DOOR


def test_standing_up_does_not_make_her_faster_but_makes_her_sink_faster():
    flat, edge = fly_both()
    assert edge["forward"] == pytest.approx(flat["forward"], rel=0.1)
    assert edge["sinks"] > 1.5 * flat["sinks"]
    assert edge["blown"] > flat["blown"]
