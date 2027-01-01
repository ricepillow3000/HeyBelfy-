"""Once the learning list is recorded, learn() must refuse anything it would ignore. And her chip's rest after 60 seconds."""

import pytest

torch = pytest.importorskip("torch", reason="needs the graphics card version of torch")

import numpy as np

import bodies
import practise
from bodies import CARD, IDLE, LEFT, Crew
from brain import Net


def two_rooms():
    """One home with a wall and a doorway, as plain as a home can be."""
    wall, rooms = [3, 0, 3.1, 1.6, 3, 2.4, 3.1, 4], [0, 0, 3, 4, 3.1, 0, 6, 4]
    home = [6, 4, 121, 81, 2, 2, 2, *wall, *[0] * 112, *rooms, *[0] * 12, 0, 1, -1, -1, -1, 3, 1.6, 3.1, 2.4, *[0] * 8]
    x = np.repeat(np.linspace(0, 6, 121), 81)
    way = np.concatenate([np.maximum(x - 3, 0), np.maximum(3.1 - x, 0)]) * 1000
    starts = np.tile(np.float32([1.5, 2, 0, 0]), (1, 5, 64, 1))
    return {"home": np.float32([home]), "first": np.int64([[0, len(x), 0, 0]]), "way": np.uint16(way), "starts": starts}


def new_practice(folder, **options):
    np.savez(folder / "homes_tiny.npz", **two_rooms())
    torch.manual_seed(1)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(bodies, "HERE", folder)
        return practise.Practice(Net().to(CARD), Crew("tiny", 1024, 1), **options)


@pytest.fixture(scope="module")
def work(tmp_path_factory):
    ready = new_practice(tmp_path_factory.mktemp("homes"))
    for _ in range(4):
        ready.learn(*ready.fly(), judge_only=False)
    return ready


def weights(work):
    return torch.cat([p.detach().flatten() for p in work.net.parameters()])


def test_her_own_flights_still_teach_her(work):
    before = weights(work)
    work.learn(*work.fly(), judge_only=False)
    assert not torch.equal(before, weights(work))


def test_guessing_leaves_her_flying_alone_until_she_may_learn(tmp_path):
    work = new_practice(tmp_path, guess=0.5)
    flying, says = [name for name, _ in work.net.named_parameters() if "worth" not in name], work.says.weight.clone()
    before = {name: work.net.get_parameter(name).clone() for name in flying}
    work.learn(*work.fly(), judge_only=True)
    assert not torch.equal(says, work.says.weight)
    assert all(torch.equal(before[name], work.net.get_parameter(name)) for name in flying)


def test_the_asked_share_of_trips_is_still(tmp_path):
    air = new_practice(tmp_path, calm=0.33).crew.body.air
    assert 0.25 < (air == 0).float().mean() < 0.41


def test_the_first_notes_of_a_still_trip_show_no_wind(tmp_path):
    crew = new_practice(tmp_path, calm=0.33).crew
    wind, still = crew.told[:, 6:8], crew.body.air == 0
    assert still.any() and not still.all()
    assert (wind[still] == 0).all()
    assert torch.allclose(wind[~still].norm(dim=1), 20 * crew.body.air[~still], rtol=1e-3)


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


def flaps(tmp_path, monkeypatch, moves, **world):
    """Which tenths of a second her flippers push, and which looks tell her brain she's idle."""
    np.savez(tmp_path / "homes_tiny.npz", **two_rooms())
    monkeypatch.setattr(bodies, "HERE", tmp_path)
    crew = Crew("tiny", 64, 1, looks_a_move=1, late=0.05, missed=0.0, air=0.0, **world)
    crew.begin(torch.ones(64, dtype=torch.bool))
    pushing, idle = [], []
    for move in moves:
        crew.fly(torch.full((64,), move, device=CARD))
        pushing.append(torch.maximum(crew.now.left.abs(), crew.now.right.abs()) >= 0.02)
        idle.append(crew.looks[:, -6] == 1)
    return torch.stack(pushing).cpu().numpy(), torch.stack(idle).cpu().numpy()


def test_she_rests_after_a_minute_and_her_brain_is_told(tmp_path, monkeypatch):
    pushing, idle = flaps(tmp_path, monkeypatch, [LEFT] * 230, rest=5)
    assert pushing[:200].all()
    assert not pushing[202:217].any()
    assert idle[202:217].all()
    assert pushing[220:].all()


def test_a_rest_she_takes_herself_counts(tmp_path, monkeypatch):
    pushing, _ = flaps(tmp_path, monkeypatch, [LEFT] * 100 + [IDLE] * 20 + [LEFT] * 195, rest=5)
    assert pushing[121:].all()


def test_without_the_rest_she_flies_on(tmp_path, monkeypatch):
    pushing, idle = flaps(tmp_path, monkeypatch, [LEFT] * 230)
    assert pushing.all()
    assert not idle.any()
