"""Once the learning list is recorded, learn() must refuse anything it would ignore."""

import pytest

torch = pytest.importorskip("torch", reason="needs the graphics card version of torch")

import numpy as np

import bodies
import practise
from bodies import CARD, Crew
from brain import Net


def two_rooms():
    """One home with a wall and a doorway, as plain as a home can be."""
    wall, rooms = [3, 0, 3.1, 1.6, 3, 2.4, 3.1, 4], [0, 0, 3, 4, 3.1, 0, 6, 4]
    home = [6, 4, 121, 81, 2, 2, 2, *wall, *[0] * 112, *rooms, *[0] * 12, 0, 1, -1, -1, -1, 3, 1.6, 3.1, 2.4, *[0] * 8]
    x = np.repeat(np.linspace(0, 6, 121), 81)
    way = np.concatenate([np.maximum(x - 3, 0), np.maximum(3.1 - x, 0)]) * 1000
    starts = np.tile(np.float32([1.5, 2, 0, 0]), (1, 5, 64, 1))
    return {"home": np.float32([home]), "first": np.int64([[0, len(x), 0, 0]]), "way": np.uint16(way), "starts": starts}


@pytest.fixture(scope="module")
def work(tmp_path_factory):
    folder = tmp_path_factory.mktemp("homes")
    np.savez(folder / "homes_tiny.npz", **two_rooms())
    torch.manual_seed(1)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(bodies, "HERE", folder)
        ready = practise.Practice(Net().to(CARD), Crew("tiny", 1024, 1))
    for _ in range(4):
        ready.learn(*ready.fly(), judge_only=False)
    return ready


def weights(work):
    return torch.cat([p.detach().flatten() for p in work.net.parameters()])


def test_her_own_flights_still_teach_her(work):
    before = weights(work)
    work.learn(*work.fly(), judge_only=False)
    assert not torch.equal(before, weights(work))


def test_other_flights_are_refused(work):
    (flown, begun), before = work.fly(), weights(work)
    with pytest.raises(ValueError):
        work.learn(flown | {"better": -flown["better"]}, begun, judge_only=False)
    assert torch.equal(before, weights(work))


def test_other_memories_are_refused(work):
    (flown, begun), before = work.fly(), weights(work)
    with pytest.raises(ValueError):
        work.learn(flown, tuple(part + 1 for part in begun), judge_only=False)
    assert torch.equal(before, weights(work))


def test_flights_swapped_inside_the_same_list_are_refused(work):
    (flown, begun), before = work.fly(), weights(work)
    real = flown["better"]
    flown["better"] = -real
    try:
        with pytest.raises(ValueError):
            work.learn(flown, begun, judge_only=False)
    finally:
        flown["better"] = real
    assert torch.equal(before, weights(work))


def test_another_group_size_is_refused(work, monkeypatch):
    (flown, begun), before = work.fly(), weights(work)
    monkeypatch.setattr(practise, "TOGETHER", 512)
    with pytest.raises(ValueError):
        work.learn(flown, begun, judge_only=False)
    assert torch.equal(before, weights(work))


def test_a_finished_brain_is_never_saved_over(tmp_path, monkeypatch):
    done = tmp_path / "p_best_1.json"
    done.write_text("finished")
    monkeypatch.setattr(practise, "HERE", tmp_path)
    with pytest.raises(SystemExit, match="already"):
        practise.practise("best", 1, 1)
    assert done.read_text() == "finished"
