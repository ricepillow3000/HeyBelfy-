import math

import torch

import practise
from bodies import CARD
from brain import Net
from watch import CELL, R, floor

WIDE, DEEP = 4.0, 3.0


def share(way, *boxes):
    home = torch.zeros(1, 164, device=CARD)
    home[0, 0], home[0, 1], home[0, 4] = WIDE, DEEP, len(boxes)
    for k, box in enumerate(boxes):
        home[0, 7 + 4 * k : 11 + 4 * k] = torch.tensor(box)
    return float(floor(home, torch.tensor([way], dtype=torch.float32, device=CARD))[0])


def test_hanging_still_covers_one_circle():
    assert abs(share([[2.0, 1.5]]) - math.pi * R**2 / (WIDE * DEEP)) < 0.004


def test_going_everywhere_covers_it_all():
    way = [[x * 0.2, y * 0.2] for x in range(21) for y in range(16)]
    assert share(way) == 1


def test_furniture_is_not_floor():
    left_half = [[x * 0.2, y * 0.2] for x in range(10) for y in range(16)]
    assert share(left_half, (2.0, 0.0, WIDE, DEEP)) == 1
    assert share(left_half) < 0.6 and CELL < R


def test_a_blank_brain_starts_from_nothing_and_keeps_its_marks(tmp_path, monkeypatch):
    monkeypatch.setattr(practise, "HERE", tmp_path)
    practise.practise("new", 7, 6e5, start="blank", marks=[0.2, 0], air=0.0)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["p_new_7.json", "p_new_7_at0.2.json", "p_new_7_at0.json"]
    torch.manual_seed(7)
    nothing, first, last = Net(), Net().load(tmp_path / "p_new_7_at0.json"), Net().load(tmp_path / "p_new_7.json")
    same = [torch.allclose(a, b, atol=1e-4) for a, b in zip(nothing.will.parameters(), first.will.parameters(), strict=True)]
    assert all(same)
    assert not all(torch.equal(a, b) for a, b in zip(first.parameters(), last.parameters(), strict=True))
