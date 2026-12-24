import math
import pathlib
import re
import shutil
import subprocess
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
    judge.fly(Spy(), judge.home(13_011, 0), trouble, bodies["front"])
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
    front, start = looks[:, 0], round(judge.freeze_at(13_011) / 0.3) + 1
    if trouble == "frozen for good":
        assert (front[start + 2:] == 0).all() and front[:start].min() > 0
    if trouble == "frozen 5 s a minute":
        assert (front[start + 2:start + 15] == 0).all() and front[start + 18:start + 40].min() > 0
    if trouble == "lost readings":
        assert (front == 4).mean() > (clean[:, 0] == 4).mean() + 0.05
    if trouble == "1 wrong in 100":
        assert 1 <= (front == 0).sum() < 30


def test_the_mixed_round_draws_all_five_faults_from_the_home(bodies):
    envs = [judge.start(judge.home(seed, 0), "all mixed", bodies["front"]) for seed in range(13_000, 13_008)]
    for drawn in zip(*((e.physics.thrust, e.trouble.sees_m, min(e.trouble.left_push, e.trouble.right_push), e.air_now[0]) for e in envs)):
        assert len(set(drawn)) == len(envs)
    assert {e.trouble.broken for e in envs} == {0.01}


def test_every_round_flies_like_the_chip_and_draws_her_guessed_push_with_her_body(bodies):
    for trouble in judge.ROUNDS:
        envs = [judge.start(judge.home(seed, 0), trouble, bodies["front"]) for seed in range(13_000, 13_008)]
        assert all(env.like_chip and env.chip.half_cone > 0 for env in envs)
        assert len({env.chip.curve for env in envs}) == (8 if trouble in ("wrong body", "all mixed") else 1)
        assert len({judge.fingerprint(env) for env in envs}) == 8


def test_random_flies_its_own_way_in_every_home(bodies):
    flown = set()
    for seed in range(13_000, 13_040):
        who, moves = judge.player("random"), []
        pick, who.pick = who.pick, lambda look: moves.append(pick(look)) or moves[-1]
        judge.fly(who, judge.home(seed, 0), "as she is", bodies["front"])
        flown.add(tuple(moves))
    assert len(flown) == 40


def test_a_wall_with_no_echo_reads_as_open_air(bodies):
    env = judge.start(judge.home(13_011, 0), "as she is", bodies["45"])
    env.now[:2], env.now[4], env.obs[:] = env.room - [1.5, 0.6], 0.0, 0
    env.weak[:] = [False, True, False, False]
    looks = np.array([env.step(0)[0][-10:] for _ in range(20)])
    assert (looks[:, 0] == 1).all() and (looks[:, 1] < 1).any()


def test_with_her_reflex_off_nothing_turns_her_round(bodies):
    def flap_power(trouble):
        env = judge.start(judge.home(13_011, 0), trouble, bodies["front"])
        return min(env.step(1) and env.now[6:8].min() for _ in range(300))

    assert flap_power("as she is") < 0 <= flap_power("reflex off")


def test_the_table_says_how_much_more_floor_each_player_saw_than_the_first_one_in_the_same_homes():
    floors = {"t1.zip": (1.0, 5.0, 9.0), "pilot": (1.5, 5.6, 9.4)}
    said = judge.table([judge.Trip("front", 0, "as she is", name, saw[k], 0, 3, 1.0, "") for k in range(3) for name, saw in floors.items()])
    assert "over t1" in said and "soft in 100 trips" in said and " 300 +-0 " in said and "+0.50 +-0.11" in said.splitlines()[-1] and "+0.00 +-0.00" in said.splitlines()[-2]


def test_a_touch_counts_once_and_a_hard_one_is_not_soft():
    ticks = [(0, 0), (0, 2), (0, 3), (0, 0), (0, 0), (0, 0), (0, 0), (1, 2), (0, 1), (0, 0), (0, 0), (0, 0), (0, 0), (0, 1)]
    assert judge.soft_touches(ticks) == 2


@pytest.mark.parametrize("homes", ["2000", "1990-2005", "2199-2300", "1000-3000"])
def test_sealed_homes_are_refused_before_one_is_built(monkeypatch, homes):
    monkeypatch.setattr(judge, "home", lambda *_: pytest.fail("it built a sealed home"))
    with pytest.raises(SystemExit, match="sealed"):
        judge.main(["--homes", homes, "--jobs", "1"])


def test_a_race_names_t1_first_and_a_sealed_run_names_the_old_brain_first(monkeypatch):
    t1 = str(judge.BRAIN)
    monkeypatch.setattr(judge, "RACE", range(15_110, 15_112))
    monkeypatch.setattr(judge.E, "VALIDATION_SEEDS", range(15_100, 15_102))
    monkeypatch.setattr(judge, "T1", judge.sha([t1]))
    monkeypatch.setattr(judge, "home", lambda *_: pytest.fail("it built the home"))
    for homes, players, no in (("15105-15110", ["still", t1], "t1 first"), ("15111", ["brain"], "t1 first"), ("15101", ["still", "brain"], "brain first"), ("15100", ["brain", "still"], "Put this line")):
        with pytest.raises(SystemExit, match=no):
            judge.main(["--homes", homes, "--jobs", "1", "--players", *players])
    with pytest.raises(pytest.fail.Exception, match="built the home"):
        judge.main(["--homes", "15110", "--jobs", "1", "--players", t1, "still"])


def test_a_home_flown_twice_or_a_brain_that_changes_in_the_middle_gives_no_table(tmp_path, capsys):
    run = ["--homes", "13000", "--seconds", "3", "--jobs", "1", "--eyes", "front"]
    for twice in (["--levels", "0", "0"], ["--rounds", "room air", "room air"], ["--eyes", "28", "28"], ["--players", "still", "still"]):
        with pytest.raises(SystemExit, match="twice"):
            judge.main([*run, *twice])
    pilot, weights = tmp_path / "shifty.py", tmp_path / "weights.npz"
    weights.write_bytes(b"1")
    pilot.write_text(f"import pathlib\nweights = pathlib.Path({str(weights)!r})\nclass Still:\n    n = 0\n    def __init__(self): weights.read_bytes()\n    def reset(self): pass\n    def observe(self, look): return look\n"
                     f"    def pick(self, _):\n        weights.write_bytes(b'2' if CHANGES else b'1')\n        return 0\n", encoding="utf-8")
    code = pilot.read_text(encoding="utf-8")
    for changes in (False, True):
        pilot.write_text(f"CHANGES = {changes}\n{code}", encoding="utf-8")
        weights.write_bytes(b"1")
        try:
            judge.main([*run, "--levels", "0", "--rounds", "as she is", "--players", f"{pilot}:Still"])
            assert not changes and "front sensor only" in capsys.readouterr().out
        except SystemExit as no:
            assert changes and "shifty.py:Still changed" in str(no) and "front sensor only" not in capsys.readouterr().out


def test_the_wrong_body_round_flies_every_drawn_body_in_its_own_moving_air():
    envs = [judge.start(judge.home(seed, 0), "wrong body", judge.REAL_BODY / "body.json") for seed in range(13_000, 13_040)]
    assert len({env.physics for env in envs}) == len({env.air_now[0] for env in envs}) == 40
    airs = [env.air_now[0] / judge.TOP_AIR for env in envs]
    assert 0 <= min(airs) < 0.1 and 0.9 < max(airs) <= 1


def test_only_a_pushed_line_naming_these_players_and_settings_opens_a_sealed_home(monkeypatch, tmp_path, capsys):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=tmp_path, check=True, capture_output=True)

    def opened(*other):
        args = ["--homes", "15100", "--levels", "0", "--eyes", "front", "--rounds", "as she is", "--seconds", "3", "--jobs", "1", "--players", "brain", f"{pilot}:Still", *other]
        try:
            judge.main(args)
        except SystemExit as no:
            return re.search("judge.py --homes .*", str(no))[0]
        return "homes 15100" in capsys.readouterr().out

    plans, pilot, first, later, body = (tmp_path / name for name in ("PREREG.md", "new_pilot.py", "first.zip", "later.zip", "body.json"))
    monkeypatch.setattr(judge.E, "VALIDATION_SEEDS", range(15_100, 15_102))
    monkeypatch.setattr(judge, "PREREG", plans)
    monkeypatch.setattr(judge, "REAL_BODY", tmp_path)
    shutil.copy(judge.HERE.parent / "real_body/body.json", body)
    first.write_bytes(b"1")
    later.write_bytes(b"1")
    pilot.write_text(f"class Still:\n    def __init__(self): open({str(first)!r}).close()\n    def reset(self): open({str(later)!r}).close()\n    def observe(self, look): return look\n    def pick(self, _): return 0\n", encoding="utf-8")
    plans.write_text("an old line\n", encoding="utf-8")
    git("init", "-q", "--bare", "far")
    git("init", "-q")
    git("remote", "add", "origin", "far")
    git("add", "PREREG.md")
    git("commit", "-qm", "old")
    git("push", "-q", "origin", "HEAD:main")
    line = opened()
    plans.write_text(f"an old line\nThe race. {line}\n", encoding="utf-8")
    assert opened() == line
    git("commit", "-qam", "new")
    assert opened() == line
    git("push", "-q", "origin", "HEAD:main")
    assert opened() is True
    for other in (["--homes", "15100-15101"], ["--levels", "9"], ["--eyes", "28"], ["--rounds", "all mixed"], ["--seconds", "6"], ["--players", "brain"]):
        assert opened(*other) not in (True, line)
    for file in (first, later, pilot, body):
        was = file.read_bytes()
        file.write_bytes(was + b"\n")
        assert opened() not in (True, line)
        file.write_bytes(was)
    body.write_bytes(body.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert opened() is True
    body.write_bytes(body.read_bytes().replace(b"\r\n", b"\n"))
    assert opened() is True


def test_a_new_player_joins_by_name(tmp_path):
    (tmp_path / "new_pilot.py").write_text("class Still:\n    def reset(self): pass\n    def observe(self, look): return look\n    def pick(self, _): return 0\n", encoding="utf-8")
    assert judge.player(f"{tmp_path / 'new_pilot.py'}:Still").pick(None) == 0
    with pytest.raises(SystemExit, match="nobody"):
        judge.player("nobody")


def test_a_saved_brain_flies_from_its_zip_like_it_did_in_training(tmp_path):
    PPO = pytest.importorskip("stable_baselines3").PPO
    env = judge.FastEnv(homes=[judge.home(13_000, 0)])
    model = PPO("MlpPolicy", env, seed=3, device="cpu")
    model.save(tmp_path / "ours.zip")
    who, looks = judge.player(str(tmp_path / "ours.zip")), np.random.default_rng(0).uniform(-1, 1, (300, 40)).astype(np.float32)
    moves = [who.pick(look) for look in looks]
    assert moves == model.predict(looks, deterministic=True)[0].tolist() and len(set(moves)) > 1
    PPO("MlpPolicy", env, device="cpu", policy_kwargs={"activation_fn": pytest.importorskip("torch").nn.ReLU}).save(tmp_path / "relu.zip")
    with pytest.raises(SystemExit, match="other moves"):
        judge.player(str(tmp_path / "relu.zip"))


def test_the_margins_are_the_usual_95_percent():
    assert judge.margin(np.array([0.0, 2.0])) == pytest.approx(1.96 * math.sqrt(2) / math.sqrt(2))
