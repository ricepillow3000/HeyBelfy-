"""Does the quick way to practise learn the same as school.py? This needs the graphics card.

Run: python -m pytest -q test_card_practice.py"""
import pathlib
import sys

import pytest
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import card_practice as P
import school as S
from flock import LOOKS, TOLD


def lesson(look_back, net, pieces):
    """What a look back says, and how it would change every weight."""
    net.zero_grad()
    said = look_back(*pieces)
    sum((x * torch.linspace(-1, 1, x.numel(), device=x.device).view_as(x)).sum() for x in said).backward()
    return [*said, *(p.grad for p in net.parameters() if p.grad is not None)]


@pytest.mark.parametrize(("ends", "kind", "most"), [*((ends, torch.float64, 1e-12) for ends in (0.0, 0.004, 0.3, 1.0)), (0.0, torch.float32, 3e-5), (0.3, torch.float32, 3e-5)])
def test_learning_a_whole_piece_at_once_teaches_the_same_as_move_by_move(ends, kind, most):
    torch.manual_seed(4)
    net = S.Net(LOOKS).to("cuda", kind)
    long, n = 64, 50

    def chance(*size):
        return torch.rand(size, dtype=kind, device="cuda")

    pieces = chance(long, n, LOOKS), chance(long, n, TOLD), [chance(n, S.SIZE) for _ in range(2)], (chance(long, n) < ends).to(kind)
    old, new = lesson(net.look_back, net, pieces), lesson(lambda *x: P.look_back(net, *x), net, pieces)
    assert len(old) == len(new) == 3 + sum(p.requires_grad for name, p in net.named_parameters() if not name.startswith("guess"))
    for a, b in zip(old, new):
        assert a.shape == b.shape
        assert (a - b).abs().max() <= most * max(a.abs().max(), 1)
