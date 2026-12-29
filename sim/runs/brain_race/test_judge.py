import math
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import judge


class Spy:
    """Flies straight and writes down every look."""
    looks = []

    def reset(self):
        Spy.looks = []

    def observe(self, look):
        Spy.looks.append(look.copy())
        return look

    def pick(self, _):
        return 1


@pytest.fixture(scope="module")
def bodies(tmp_path_factory):
    return judge.bodies(("front", "45"), tmp_path_factory.mktemp("bodies"))


def flown(bodies, trouble):
    """What a straight flier saw in one home: front, left and touching, a row a look."""
    judge.fly(Spy(), judge.home(13_014, 0), trouble, bodies["front"])
    return np.array(Spy.looks)[:, [0, 1, 9]] * [4, 4, 1]


def test_the_same_run_prints_the_same_table(capsys):
    args = ["--homes", "13000-13001", "--levels", "0", "--rounds", "as she is", "1 wrong in 100", "wrong body", "--seconds", "20", "--jobs", "1"]
    judge.main(args)
    first = capsys.readouterr().out
    judge.main(args)
    assert capsys.readouterr().out == first and first.count("\n") > 15 and "pilot" in first


def test_every_player_meets_the_same_home_and_the_same_air(bodies):
    trips = judge.one_home((13_002, 0, ("brain", "random", "forward", "pilot"), tuple(judge.ROUNDS), bodies, 60, False))
    for trouble in judge.ROUNDS:
        for eyes in bodies:
            met = [t.met for t in trips if (t.trouble, t.eyes) == (trouble, eyes)]
            assert len(met) == 4 and len(set(met)) == 1
    assert len({t.floor for t in trips}) > 3


@pytest.mark.parametrize("trouble", judge.ROUNDS)
def test_each_planted_fault_reaches_the_player(bodies, trouble):
    clean, looks = flown(bodies, "as she is"), flown(bodies, trouble)
    assert np.array_equal(clean, looks) == (trouble == "as she is")
    front, start = looks[:, 0], round(judge.freeze_at(13_014) / 0.3) + 1
    if trouble == "frozen for good":
        assert np.ptp(front[start:]) == 0 and np.ptp(front[:start]) > 0
    if trouble == "frozen 5 s a minute":
        assert np.ptp(front[start:start + 15]) == 0 and np.ptp(front[start + 18:start + 40]) > 0
    if trouble == "lost readings":
        assert (front == 4).mean() > (clean[:, 0] == 4).mean() + 0.05
    if trouble == "1 wrong in 100":
        assert 1 <= (front == 0).sum() < 30


def test_a_wall_with_no_echo_reads_as_open_air(bodies):
    env = judge.start(judge.home(13_014, 0), "as she is", bodies["45"])
    env.now[:2], env.now[4], env.obs[:] = env.room - [1.5, 0.6], 0.0, 0
    env.weak[:] = [False, True, False, False]
    looks = np.array([env.step(0)[0][-10:] for _ in range(20)])
    assert (looks[:, 0] == 1).all() and (looks[:, 1] < 1).any()


def test_with_her_reflex_off_nothing_turns_her_round(bodies):
    def flap_power(trouble):
        env = judge.start(judge.home(13_014, 0), trouble, bodies["front"])
        return min(env.step(1) and env.now[6:8].min() for _ in range(300))

    assert flap_power("as she is") < 0 <= flap_power("reflex off")


def test_a_touch_counts_once_and_a_hard_one_is_not_soft():
    ticks = [(0, 0), (0, 2), (0, 3), (0, 0), (0, 0), (0, 0), (0, 0), (1, 2), (0, 1), (0, 0), (0, 0), (0, 0), (0, 0), (0, 1)]
    assert judge.soft_touches(ticks) == 2


@pytest.mark.parametrize("homes", ["2000", "1990-2005", "2199-2300", "1000-3000"])
def test_sealed_homes_are_refused_before_one_is_built(monkeypatch, homes):
    monkeypatch.setattr(judge, "home", lambda *_: pytest.fail("it built a sealed home"))
    for flag in ([], ["--sealed", "a line nobody pushed"], ["--sealed", ""]):
        with pytest.raises(SystemExit, match="sealed"):
            judge.main(["--homes", homes, "--jobs", "1", *flag])


def test_a_new_player_joins_by_name(tmp_path):
    (tmp_path / "new_pilot.py").write_text("class Still:\n    def reset(self): pass\n    def observe(self, look): return look\n    def pick(self, _): return 0\n", encoding="utf-8")
    assert judge.player(f"{tmp_path / 'new_pilot.py'}:Still").pick(None) == 0
    with pytest.raises(SystemExit, match="nobody"):
        judge.player("nobody")


def test_the_margins_are_the_usual_95_percent():
    assert judge.margin(np.array([0.0, 2.0])) == pytest.approx(1.96 * math.sqrt(2) / math.sqrt(2))
