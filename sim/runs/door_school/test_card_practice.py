"""Does the quick way to practise fly like flock.py and learn like school.py? This needs the graphics card.

Run: python -m pytest -q test_card_practice.py"""
import pathlib
import sys

import numpy as np
import pytest
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import card_practice as P
import school as S
import test_card_flock as T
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


HOW, PLAYS = {**S.HOW, "decisions": 16}, 5
LESSONS = (S.Lesson(2.0, 0.5, 20), S.Lesson(2.5, 1.0, 30))


class Watched(P.Flight):
    """Also shows every home and lesson she was given, so flock.py can fly the same trips."""

    def begin(self, who):
        super().begin(who)
        self.given = [*getattr(self, "given", []), (self.crew.home.clone(), self.which.clone())]


def play(town, n, plays, how, lessons, **body):
    """One recording, played again and again. flock.py flies the same moves, homes and lessons with the same dice.
    Before the second play everybody gets one extra new room, so a room that leaks into the next trip shows."""
    torch.manual_seed(3)
    fly = Watched(T.C.Flock(town, n, 7, **body), S.Net(LOOKS).cuda(), how, lessons, len(town.size), "nose")
    cores, pieces, far = T.Cores(town, n, 7), [], {}

    def begin(who, given):
        home, which = (x.cpu().numpy() for x in given)
        for e in np.flatnonzero(who):
            cores.begin(np.arange(n) == e, home, *lessons[which[e]])
        return home, which

    def differ(name, a, b):
        far[name] = max(far.get(name, 0), float(np.nan_to_num(np.abs(a - b), nan=np.inf).max()))

    first = begin(np.ones(n, bool), fly.given[0])[1]
    cores.crew.ticks[:] = fly.crew.ticks.cpu().numpy()
    for k in range(plays):
        if k == 3 and len(lessons) > 1:
            fly.next_lesson()
        fly.got += k == 1
        piece = P.Piece(*([m.clone() for m in x] if name == "start" else x.clone() for name, x in zip(P.Piece._fields, fly())))
        rows = []
        for k, given in enumerate(fly.given[-how["decisions"]:]):
            before = cores.seen()
            differ("the 48 numbers", before.told.clip(-5, 5), piece.told[k].cpu().numpy())
            differ("what her brain sees", before.looks.clip(-5, 5), piece.seen[k].cpu().numpy())
            cores.step(piece.moves[k].cpu().numpy()[:, None])
            core = cores.seen()
            over = core.counts[:, 2] > 0
            rows.append((core.pay, over, core.counts[:, 1], *begin(over, given)))
        for name, x in T.off(cores.seen(), T.card_seen(fly.crew)).items():
            if name not in ("pay", "hard hits, new rooms, the end"):
                far[name] = max(far.get(name, 0), float(np.nan_to_num(x, nan=np.inf).max()))
        pieces.append((piece, *map(np.stack, zip(*rows))))
    return fly, first, pieces, far, bool((np.array([T.C.dice(rng) for rng in cores.dice]) == fly.crew.dice.cpu().numpy().astype(np.uint64)).all())


@pytest.fixture(scope="module")
def played():
    return play(T.place(range(10_000, 10_004)), 60, PLAYS, HOW, LESSONS)


def test_a_recording_flies_like_flock_py_every_time_it_plays(played):
    _, _, pieces, far, same_dice = played
    assert T.too_far(far) == {}
    assert same_dice
    assert sum(over.sum() for _, _, over, *_ in pieces) > 50


def test_no_two_plays_roll_the_same(played):
    _, _, pieces, _, _ = played
    moves, homes = [p.moves for p, *_ in pieces], [home for *_, home, _ in pieces]
    for k in range(PLAYS):
        for j in range(k):
            assert (moves[k] != moves[j]).float().mean() > 0.6
            assert (homes[k] != homes[j]).mean() > 0.6


def test_she_learns_from_what_really_happened(played):
    fly, was, pieces, _, _ = played
    n = len(was)
    got, counted, ended, fresh, worths = np.zeros(n), np.zeros(n, bool), 0, np.ones(n), []
    for play, (piece, pay, over, news, _, which) in enumerate(pieces):
        with torch.no_grad():
            will, worth, _ = fly.net.look_back(piece.seen, piece.told, piece.start, piece.begun)
        assert torch.allclose(will.log_softmax(2).gather(2, piece.moves[:, :, None])[:, :, 0], piece.said, atol=1e-5)
        assert torch.allclose(piece.aim - piece.better, worth, atol=1e-5)
        worths.append(worth.cpu().numpy())
        assert (piece.begun.cpu().numpy() == np.vstack([fresh, over[:-1]])).all()
        fresh = over[-1]
        got += play == 1
        if play == 3:
            counted[:] = False
        for k in range(len(pay)):
            got += news[k]
            right = np.where(over[k] & (was == (play >= 3)) & counted, got > 0, np.nan)
            assert np.array_equal(piece.ended[k].cpu().numpy(), right, equal_nan=True)
            ended += np.isfinite(right).sum()
            got[over[k]], was = 0, which[k]
            counted |= over[k]
    assert ended > 20
    for (piece, pay, over, *_), worth, after in zip(pieces, worths, worths[1:]):
        gain, after = np.zeros(n), after[0]
        for k in reversed(range(len(pay))):
            gain = pay[k] - worth[k] + HOW["gamma"] * (1 - over[k]) * (after + HOW["smooth"] * gain)
            after = worth[k]
            assert np.allclose(piece.better[k].cpu().numpy(), gain, atol=1e-4)


def test_she_picks_with_the_same_chances_as_school():
    will = torch.randn(4000, S.MOVES, device="cuda")
    torch.manual_seed(8)
    theirs = torch.distributions.Categorical(logits=will).sample()
    torch.manual_seed(8)
    assert torch.equal(P.pick(will), theirs)


def test_a_belfy_with_no_free_spot_is_noticed_while_it_plays():
    town = T.F.pack([T.F.homes.make_home(10_000, 7), T.TIGHT])
    fly = P.Flight(T.C.Flock(town, 40, 1), S.Net(LOOKS).cuda(), HOW, LESSONS[:1], 1, "nose")
    fly.homes = 2
    with pytest.raises(ValueError, match="no free spot"):
        for _ in range(5):
            fly()


def test_a_recording_thinks_with_her_newest_brain():
    town, net = T.place(range(10_000, 10_002)), S.Net(LOOKS).cuda()
    fly, teacher = P.Flight(T.C.Flock(town, 60, 5), net, HOW, LESSONS, len(town.size), "nose"), torch.optim.Adam(net.parameters(), 0.01)
    fly()

    def wrong(piece):
        will, worth, _ = net.look_back(piece.seen, piece.told, piece.start, piece.begun)
        return (will.log_softmax(2).gather(2, piece.moves[:, :, None])[:, :, 0] - piece.said).abs().max(), will, worth, piece

    for _ in range(3):
        off, will, worth, piece = wrong(fly())
        assert off < 1e-5
        (worth.square().mean() + will.square().mean()).backward()
        teacher.step()
        assert wrong(piece)[0] > 0.01
