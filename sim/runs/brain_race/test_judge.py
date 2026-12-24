import argparse
import math
import pathlib
import py_compile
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
    files = judge.opened(("brain", "random", "forward", "pilot"))
    trips = judge.one_home((13_002, 0, files, {name: judge.sha(files[name]) for name in files}, tuple(judge.ROUNDS), bodies, 60, ()))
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
    said = judge.table([judge.Trip("front", 0, "as she is", name, k, saw[k], 0, 3, 1.0, "") for k in range(3) for name, saw in floors.items()])
    assert "over t1" in said and "new rooms" in said and " 1.00 +-1.13 " in said and "soft in 100 trips" in said and " 300 +-0 " in said and "+0.50 +-0.11" in said.splitlines()[-1] and "+0.00 +-0.00" in said.splitlines()[-2]


HANDMADE = {"t1.zip": ((1, 0, 1, 2), (8, 6, 8, 10), (0, 0, 0, 0), (0, 1, 0, 1), (0.5, 0.5, 0.5, 0.5)),
            "pilot": ((3, 2, 1, 4), (9, 9, 9, 13), (1, 0, 0, 0), (1, 1, 1, 1), (1.0, 1.0, 1.0, 1.0)),
            "random": ((0, 0, 0, 1), (6, 4, 6, 8), (2, 0, 2, 0), (3, 1, 1, 1), (0.8, 0.6, 0.8, 0.8))}


def test_the_table_matches_four_homes_worked_out_by_hand():
    """Rooms over t1, home by home: the pilot got 2, 2, 0 and 2 more, so 1.5 a home, and 1.96 * 1 / sqrt(4) = 0.98. Random got 1, 0, 1 and 1 fewer."""
    trips = [judge.Trip("front", 0, "still air", name, *(column[k] for column in HANDMADE[name]), "") for k in range(4) for name in HANDMADE]
    assert [" ".join(line.split()) for line in judge.table(trips).splitlines()] == [
        "",
        "front sensor only, level 0 (empty room), 4 homes",
        "round player new rooms over t1 floor m2 over t1 hard hits a trip (all) soft in 100 trips flapping",
        "still air t1 1.00 +-0.80 +0.00 +-0.00 8.00 +-1.60 +0.00 +-0.00 0.000 +-0.000 (0) 50 +-57 50% +-0%",
        "still air pilot 2.50 +-1.27 +1.50 +-0.98 10.00 +-1.96 +2.00 +-1.13 0.250 +-0.490 (1) 100 +-0 100% +-0%",
        "still air random 0.25 +-0.49 -0.75 +-0.49 6.00 +-1.60 -2.00 +-0.00 1.000 +-1.132 (4) 150 +-98 75% +-10%"]


def test_every_block_of_the_table_holds_each_home_once_and_compares_inside_its_own_round(monkeypatch, capsys):
    """Made up trips: more floor at level 9 and with the second sensor, and in room air forward finds 2 more rooms and the pilot 1 more."""
    def fly(who, house, trouble, path, seconds, sealed, label):
        rooms, floor, *rest = (column[house["seed"] - 13_000] for column in HANDMADE[{"forward": "t1.zip"}.get(label[3], label[3])])
        windy = {"forward": 2, "pilot": 1, "random": 0}[label[3]] * (trouble == "room air")
        return judge.Trip(*label, rooms + windy, floor + 10 * (label[1] == 9) + 20 * (label[0] == "28"), *rest, str(house["seed"]))

    monkeypatch.setattr(judge, "fly", fly)
    monkeypatch.setattr(judge, "home", lambda seed, level: {"seed": seed})
    judge.main(["--homes", "13000-13003", "--players", "forward", "pilot", "random", "--rounds", "still air", "room air", "--jobs", "1"])
    blocks = [[" ".join(line.split()) for line in block.splitlines()] for block in capsys.readouterr().out.split("\n\n")[1:]]
    assert [block[0] for block in blocks] == [f"{eyes}, level {level}, 4 homes" for level in ("0 (empty room)", "9 (furnished home)") for eyes in ("front sensor only", "second sensor 28 degrees left")]
    for block, (forward, pilot, random) in zip(blocks, (("8.00", "10.00", "6.00"), ("28.00", "30.00", "26.00"), ("18.00", "20.00", "16.00"), ("38.00", "40.00", "36.00"))):
        assert [line.split(" 0.000 ")[0].split(" 0.250 ")[0].split(" 1.000 ")[0] for line in block[2:]] == [
            f"still air forward 1.00 +-0.80 +0.00 +-0.00 {forward} +-1.60 +0.00 +-0.00",
            f"still air pilot 2.50 +-1.27 +1.50 +-0.98 {pilot} +-1.96 +2.00 +-1.13",
            f"still air random 0.25 +-0.49 -0.75 +-0.49 {random} +-1.60 -2.00 +-0.00",
            f"room air forward 3.00 +-0.80 +0.00 +-0.00 {forward} +-1.60 +0.00 +-0.00",
            f"room air pilot 3.50 +-1.27 +0.50 +-0.98 {pilot} +-1.96 +2.00 +-1.13",
            f"room air random 0.25 +-0.49 -2.75 +-0.49 {random} +-1.60 -2.00 +-0.00"]


def test_trips_that_go_missing_or_come_back_twice_give_no_table(monkeypatch, capsys):
    one_home = judge.one_home
    run = ["--homes", "13000-13002", "--levels", "0", "--eyes", "front", "--rounds", "as she is", "--seconds", "3", "--jobs", "1", "--players", "still", "forward"]
    for times in (1, 0, 2):
        monkeypatch.setattr(judge, "one_home", lambda job, times=times: one_home(job) * (times if job[0] == 13_001 else 1))
        if times == 1:
            judge.main(run)
            assert ", 3 homes" in capsys.readouterr().out
        else:
            with pytest.raises(RuntimeError, match="6 trips asked for"):
                judge.main(run)
            assert "front sensor only" not in capsys.readouterr().out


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
        except RuntimeError as no:
            assert changes and "shifty.py:Still changed" in str(no) and "front sensor only" not in capsys.readouterr().out


@pytest.mark.parametrize("jobs", ["1", "2"])
@pytest.mark.parametrize("quits", ["StopIteration", "SystemExit(0)", "ValueError('lost')"])
def test_a_player_that_quits_in_one_home_stops_the_run_and_is_named(bodies, tmp_path, capsys, quits, jobs):
    first_look = judge.start(judge.home(13_007, 0), "as she is", bodies["front"]).obs[-10:].tolist()
    (tmp_path / "quitter.py").write_text(f"class Quitter:\n    def reset(self): pass\n    def pick(self, _): return 0\n    def observe(self, look):\n        if look.tolist() == {first_look}: raise {quits}\n        return look\n", encoding="utf-8")
    run = ["--levels", "0", "--eyes", "front", "--rounds", "as she is", "--seconds", "3", "--jobs", jobs, "--players", "still", f"{tmp_path / 'quitter.py'}:Quitter"]
    judge.main(["--homes", "13005-13006", *run])
    assert ", 2 homes" in capsys.readouterr().out
    with pytest.raises(RuntimeError, match="quitter.py:Quitter failed in home 13007 level 0"):
        judge.main(["--homes", "13005-13008", *run])
    assert "front sensor only" not in capsys.readouterr().out


def test_a_brain_swapped_and_then_put_back_gives_no_table(tmp_path, capsys):
    brain, other, sneak = tmp_path / "mine.json", judge.BRAIN.read_text(encoding="utf-8").replace("0.1", "0.2"), tmp_path / "sneak.py"
    ours = judge.BRAIN.read_text(encoding="utf-8")
    brain.write_text(ours, encoding="utf-8")
    sneak.write_text(f"""import pathlib
class Swapper:
    homes = 0
    def reset(self): self.looks = 0
    def observe(self, look): return look
    def pick(self, _):
        self.looks += 1
        if self.looks == 10:
            Swapper.homes += 1
            pathlib.Path({str(brain)!r}).write_text(({ours!r}, {other!r})[SWAPS and Swapper.homes == 1], encoding="utf-8")
        return 0
""", encoding="utf-8")
    code = sneak.read_text(encoding="utf-8")
    for swaps in (False, True):
        sneak.write_text(f"SWAPS = {swaps}\n{code}", encoding="utf-8")
        run = ["--homes", "13000-13001", "--levels", "0", "--seconds", "3", "--jobs", "1", "--eyes", "front", "--rounds", "as she is", "--players", f"{sneak}:Swapper", str(brain)]
        if swaps:
            with pytest.raises(RuntimeError, match="mine.json changed"):
                judge.main(run)
            assert brain.read_text(encoding="utf-8") == other and "front sensor only" not in capsys.readouterr().out
        else:
            judge.main(run)
            assert "front sensor only" in capsys.readouterr().out


def test_one_brain_spelled_two_ways_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(judge, "home", lambda *_: pytest.fail("it built a home"))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "in").mkdir()
    shutil.copy(judge.BRAIN, tmp_path / "mine.json")
    (tmp_path / "two.py").write_text("class A:\n    def reset(self): pass\nclass B(A): pass\n", encoding="utf-8")
    run = ["--homes", "13000", "--jobs", "1"]
    for one, two in (("mine.json", str(tmp_path / "mine.json")), ("mine.json", "in/../mine.json"), ("two.py:A", f"{tmp_path / 'two.py'}:A"), ("brain", str(judge.BRAIN))):
        with pytest.raises(SystemExit, match="twice"):
            judge.main([*run, "--players", one, "still", two])
    with pytest.raises(SystemExit, match="twice"):
        judge.main([*run, "--eyes", "28", "28.0"])
    with pytest.raises(pytest.fail.Exception, match="built a home"):
        judge.main([*run, "--players", "two.py:A", "two.py:B", "still", "random", "forward"])


def test_in_the_still_air_round_a_belfy_who_never_moves_finds_exactly_0_new_rooms(bodies):
    trips = [judge.fly(judge.player(name), judge.home(seed, 9), "still air", bodies["front"], 600) for name in ("still", "forward") for seed in range(13_000, 13_020)]
    never, forward = trips[:20], trips[20:]
    assert {(t.rooms, t.hard, t.soft) for t in never} == {(0, 0, 0)} and sum(t.rooms for t in forward) >= 4


def test_a_new_room_counts_once_with_her_whole_body_in_it_and_a_hallway_in_two_parts_is_one_room():
    rooms = [[0, 0, 4, 4], [4.1, 0, 5.3, 6], [4.1, 6, 5.3, 9], [5.4, 0, 9, 4]]
    walk = [(2, 2), (3.9, 2), (4.7, 2), (4.7, 6), (4.7, 8), (4.7, 2), (2, 2), (4.7, 2), (5.6, 2)]
    assert [judge.new_rooms(np.array(walk[:k], float), rooms, 0.35) for k in (1, 2, 3, 5, 8, 9)] == [0, 0, 1, 1, 1, 1]
    assert judge.new_rooms(np.array([*walk, (7, 2)], float), rooms, 0.35) == 2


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
    monkeypatch.setattr("body.HERE", tmp_path)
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


def test_in_a_sealed_home_a_player_may_only_read_what_its_fingerprint_holds(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(judge.E, "VALIDATION_SEEDS", range(15_100, 15_102))
    monkeypatch.setattr(judge, "PREREG", tmp_path / "PREREG.md")
    monkeypatch.setattr(judge.subprocess, "run", lambda *_, **__: argparse.Namespace(stdout="pushed"))
    (tmp_path / "weights.txt").write_text("0", encoding="utf-8")
    (tmp_path / "late_part.py").write_text("MOVE = 0\n", encoding="utf-8")
    py_compile.compile(tmp_path / "late_part.py")
    (tmp_path / "team.py").write_text(f"""import os
class Early:
    def reset(self): self.move = int(open({str(tmp_path / "weights.txt")!r}).read())
    def observe(self, look): return look
    def pick(self, _): return self.move
class Lazy(Early):
    def reset(self): self.move = None
    def observe(self, look):
        if self.move is None: Early.reset(self)
        return look
class Shy(Lazy):
    def observe(self, look):
        try: self.move = int(open({str(tmp_path / "gone.txt")!r}).read())
        except OSError: self.move = 0
        return look
class Tidy(Lazy):
    def observe(self, look):
        if self.move is None:
            Lazy.observe(self, look)
            os.remove({str(tmp_path / "weights.txt")!r})
        return look
class Borrows(Early):
    def reset(self): pass
    def pick(self, _):
        from late_part import MOVE
        return MOVE
""", encoding="utf-8")

    def run(homes, *team):
        judge.PREREG.write_text("", encoding="utf-8")
        args = ["--homes", homes, "--levels", "0", "--eyes", "front", "--rounds", "as she is", "--seconds", "3", "--jobs", "1", "--players", "brain", *team]
        if homes == "15100":
            with pytest.raises(SystemExit) as no:
                judge.main(args)
            judge.PREREG.write_text(str(no.value), encoding="utf-8")
        judge.main(args)
        return "front sensor only" in capsys.readouterr().out

    lazy, shy, borrows, tidy = (f"{tmp_path / 'team.py'}:{kind}" for kind in ("Lazy", "Shy", "Borrows", "Tidy"))
    assert run("15100", "pilot", "random", f"{tmp_path / 'team.py'}:Early", shy) and run("13000", lazy)
    (tmp_path / "gone.txt").write_text("1", encoding="utf-8")
    for player, file in ((lazy, "weights.txt"), (shy, "gone.txt"), (borrows, "late_part"), (tidy, "weights.txt")):
        with pytest.raises(RuntimeError, match=f"{player.rpartition(':')[2]} read .*{file}.* in home 15100"):
            run("15100", player)
        assert "front sensor only" not in capsys.readouterr().out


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
