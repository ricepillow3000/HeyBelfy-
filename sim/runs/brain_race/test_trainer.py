import collections
import functools
import hashlib
import itertools
import json
import math
import os
import pathlib
import subprocess
import sys
import types

import numpy as np
import pytest

pytest.importorskip("sb3_contrib")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import judge
import trainer
from fast import TOP_AIR, FastEnv, Trouble, fits
from real_body import MAX_M, clean, sensor

LESSON, EXAM, WHOLE = 160 * 20, 2 * 2 * 20, 4 * 160 * 20
SMALL = trainer.Rules(moves=WHOLE, saves=2, trips=160, practice=range(10_000, 10_002), picking=range(60_000, 60_001), picks=2, trip_s=6)
EYES = {"front": "front", "both": "28"}
HOME = trainer.RUNS


class Crash(Exception):
    pass


@pytest.fixture(scope="module")
def steps(tmp_path_factory):
    """Counts every step really flown, by the homes she could be in, and can crash the run at one of them. What's worked out once goes in a temporary folder."""
    seen, real = {"flown": 0, "homes": collections.Counter(), "crash_at": None}, FastEnv.step

    def step(env, move):
        if seen["flown"] == seen["crash_at"]:
            seen["crash_at"] = None
            raise Crash
        seen["flown"] += 1
        seen["homes"][min(env.homes[0]["seed"] // 1_000, 60)] += 1
        return real(env, move)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(FastEnv, "step", step)
        patch.setattr(trainer, "RUNS", tmp_path_factory.mktemp("runs"))
        patch.setattr(trainer, "T1", pathlib.Path("no t1 here"))
        patch.setattr(trainer, "simulator", functools.cache(trainer.simulator))
        patch.setattr(trainer, "version", functools.cache(trainer.version))
        yield seen


@pytest.fixture(autouse=True)
def fresh_count(steps):
    steps.update(flown=0, homes=collections.Counter(), crash_at=None)


@pytest.fixture(scope="module")
def whole(tmp_path_factory, steps):
    """The folder of one run that nothing stopped. After it, the homes and the other players are ready for every run with the same settings."""
    folder = tmp_path_factory.mktemp("whole")
    trainer.race("memory", 3, "front", folder, SMALL, True)
    return folder


def told(folder, name="run"):
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture
def pretend(tmp_path, monkeypatch, steps):
    """A run that learns and flies nothing, so it's quick. Her brain is the number of lessons behind it. picked says what a picking of it scores, lesson what happens in one, extra how many moves too many it flies, and other what the other players score. Each lesson in crashes kills it once."""

    def race(rules, picked, lesson=lambda: None, other=lambda who: scored(0, 0, 0, 0), crashes=(), extra=0):
        class Learner:
            def __init__(self, seed, rules, homes, bell, *_, **__):
                self.number, self.model, self.bell = 0, self, bell

            def get_parameters(self):
                return self.number

            def set_parameters(self, number, device):
                self.number = number

            def lesson(self, _):
                self.number += 1
                lesson()
                if self.number in crashes:
                    crashes.remove(self.number)
                    raise Crash
                self.bell.rung = getattr(self.bell, "rung", 0) + rules.trips * rules.trip + extra - 1
                self.bell()
                return 0.0

            def brain(self):
                return {"layers": [[self.number]] * 6}

        def exam(who, homes, body, rules, bell=lambda: None):
            said = picked(int(who.layers[0][0])) if isinstance(who, trainer.Memory) else other(who)
            bell()
            return said

        monkeypatch.setattr(trainer, "Net", Learner)
        monkeypatch.setattr(trainer, "exam", exam)
        monkeypatch.setattr(trainer, "simulator", lambda: str(tmp_path))
        monkeypatch.setattr(trainer, "houses", lambda rules: ([], [None] * len(rules.picking)))
        monkeypatch.setattr(judge, "player", lambda who: who)
        monkeypatch.setattr(judge, "sha", lambda _: judge.T1)
        trainer.race("memory", 0, "front", tmp_path, rules, True)
        return told(tmp_path)

    return race


@pytest.mark.parametrize("method, sensors", [("memory", "front"), ("memory", "both"), ("other", "front")])
def test_every_run_practises_exactly_the_budget_and_only_on_practice_homes(tmp_path, monkeypatch, steps, whole, method, sensors):
    monkeypatch.setitem(trainer.METHODS, "other", {**trainer.METHODS["memory"], "envs": 16, "parts": 2, "memory": 8})
    trainer.race(method, 4, sensors, tmp_path, SMALL, True)
    note = told(tmp_path)
    assert steps["homes"][10] == note["moves"] == SMALL.moves and len(note["saves"]) == SMALL.saves
    assert steps["homes"] == {10: WHOLE, 60: (5 if sensors == "both" else 2) * EXAM}


@pytest.mark.parametrize("slow", [1, 4, 11])
def test_a_slow_pc_gives_a_run_the_same_moves_and_the_same_pickings(monkeypatch, pretend, slow):
    spent = []
    monkeypatch.setattr(trainer, "clock", lambda: sum(spent))
    note = pretend(trainer.Rules(), lambda number: spent.append(180 * slow) or scored(number, 0, number, 0), lambda: spent.append(40 * slow))
    assert note["moves"] == 10_000_000 and [save["moves"] for save in note["saves"]] == [2_000_000 * k for k in range(1, 6)]


@pytest.mark.parametrize("extra", [-1, 1])
def test_a_method_that_flies_other_than_the_moves_it_was_given_is_stopped(tmp_path, pretend, extra):
    with pytest.raises(SystemExit, match=f"{LESSON + extra:,} moves"):
        pretend(SMALL, lambda number: scored(0, 0, 0, 0), extra=extra)
    assert not (tmp_path / "brain.json").exists()


@pytest.mark.parametrize("late", [2 * LESSON + EXAM + 100, WHOLE + EXAM + 30], ids=["in a lesson", "while picking"])
def test_a_stuck_run_never_counts_and_the_same_command_starts_over_from_nothing(tmp_path, monkeypatch, steps, whole, late):
    with monkeypatch.context() as patch, pytest.raises(SystemExit, match="starts over"):
        patch.setattr(trainer, "clock", lambda: 6 * 3_600 + 1 if steps["flown"] > late else 0)
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert steps["flown"] == late + 1 and not (tmp_path / "brain.json").exists() and not (tmp_path / "run.json").exists()
    steps["flown"] = 0
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert steps["flown"] == WHOLE + 2 * EXAM and (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes()
    assert (told(tmp_path)["stopped"], told(whole)["stopped"]) == (1, 0)


def test_time_used_before_a_crash_still_counts_for_the_6_hours(tmp_path, monkeypatch, steps, whole):
    monkeypatch.setattr(trainer, "clock", lambda: 2 * steps["flown"])
    steps["crash_at"] = LESSON + 100
    with pytest.raises(Crash):
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    with pytest.raises(SystemExit, match="starts over"):
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert 0 <= steps["flown"] - (LESSON + 100 + (6 * 3_600 - 2 * LESSON) / 2) <= 2


def test_after_two_crashes_the_same_command_flies_only_the_rest_and_ends_with_the_same_brain(tmp_path, whole, steps):
    for crash_at in (LESSON + 300, LESSON + EXAM - 20):
        steps.update(flown=0, crash_at=crash_at)
        with pytest.raises(Crash):
            trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    steps["flown"] = 0
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert steps["flown"] == WHOLE + 2 * EXAM - 2 * LESSON and (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes()
    same = {"minutes": 0, "restarts": 0, "sha256": 0}
    assert {**told(tmp_path), **same} == {**told(whole), **same}


def test_the_note_says_how_often_the_run_was_started_again(tmp_path, whole, steps):
    for crash_at in (10, 20, LESSON + 10):
        steps.update(flown=0, crash_at=crash_at)
        with pytest.raises(Crash):
            trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    for _ in range(2):
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
        assert (told(tmp_path)["restarts"], told(whole)["restarts"]) == (3, 0)


@pytest.mark.parametrize("name, again", [("state-00003.save", WHOLE + 2 * EXAM - 2 * LESSON), ("brain.json", 0), ("run.json", 0)])
def test_a_run_killed_in_the_middle_of_a_file_never_leaves_half_a_brain_to_fly(tmp_path, monkeypatch, whole, steps, name, again):
    cut, real = tmp_path / name, os.fsync

    def fsync(file):
        real(file)
        if cut.exists():
            os.ftruncate(file, cut.stat().st_size // 2)
            raise Crash

    with monkeypatch.context() as patch, pytest.raises(Crash):
        patch.setattr(os, "fsync", fsync)
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    with pytest.raises((AttributeError, SystemExit)):
        trainer.__getattr__(str(tmp_path))
    assert not name.startswith("state") or [bool(trainer.kept(tmp_path / f"state-0000{number}.save")) for number in (1, 2, 3)] == [True, True, False]
    steps["flown"] = 0
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert steps["flown"] == again and (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes() and trainer.__getattr__(str(tmp_path))()


def test_a_second_run_in_the_same_folder_is_refused_while_the_first_one_flies(tmp_path, monkeypatch, whole):
    refused, real = [], trainer.houses

    def houses(rules):
        if not refused:
            with pytest.raises(SystemExit) as stop:
                refused.append(True)
                trainer.race("memory", 3, "front", tmp_path, SMALL, True)
            refused[0] = str(stop.value)
        return real(rules)

    monkeypatch.setattr(trainer, "houses", houses)
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert "another run" in refused[0] and (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes()


def test_a_run_carries_on_while_somebody_reads_every_save_as_it_is_written(tmp_path, monkeypatch, whole):
    readers, real = [], os.fsync

    def fsync(file):
        readers.extend(path.open("rb") for path in tmp_path.iterdir() if path.name != "lock")
        real(file)

    monkeypatch.setattr(os, "fsync", fsync)
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    for reader in readers:
        reader.close()
    assert readers and (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes()


def flipped(data, at):
    return data[:at] + bytes([data[at] ^ 1]) + data[at + 1:]


@pytest.mark.parametrize("harm", [lambda data: data[:-100], lambda data: b"", *(lambda data, part=part: flipped(data, len(data) * part // 4) for part in range(4))], ids=["cut off", "empty", *(f"one bit wrong at {part} quarters" for part in range(4))])
def test_a_save_cut_off_or_damaged_is_skipped_for_the_one_before(tmp_path, steps, whole, harm):
    steps.update(flown=0, crash_at=2 * LESSON + 50)
    with pytest.raises(Crash):
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    newest = max(tmp_path.glob("state*"))
    newest.write_bytes(harm(newest.read_bytes()))
    steps["flown"] = 0
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert newest.name == "state-00002.save" and len(list(tmp_path.glob("state*"))) == 2
    assert steps["flown"] == WHOLE + 2 * EXAM - LESSON and (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes()


def test_a_run_with_nothing_but_damaged_saves_stops_and_says_so(tmp_path, steps, whole):
    for good in whole.glob("state*"):
        (tmp_path / good.name).write_bytes(flipped(good.read_bytes(), good.stat().st_size // 2))
    steps["flown"] = 0
    with pytest.raises(SystemExit, match="damaged"):
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert steps["flown"] == 0


@pytest.mark.parametrize("left, seed, save", [("brain.json", 4, "none"), ("run.json", 4, "none"), ("brain.json", 4, "damaged"), ("brain.json", 3, "older")])
def test_a_finished_folder_without_its_last_save_is_refused_and_the_brain_stays(tmp_path, steps, whole, left, seed, save):
    before, older = (whole / left).read_bytes(), min(whole.glob("state*"))
    (tmp_path / left).write_bytes(before)
    if save != "none":
        (tmp_path / "state-00001.save").write_bytes(older.read_bytes() if save == "older" else b"damaged")
    steps["flown"] = 0
    with pytest.raises(SystemExit, match="missing or damaged"):
        trainer.race("memory", seed, "front", tmp_path, SMALL, True)
    assert steps["flown"] == 0 and (tmp_path / left).read_bytes() == before


def test_a_brain_or_a_score_that_changed_after_its_run_wrote_it_is_never_flown(tmp_path, monkeypatch, whole):
    files = {file: (whole / file).read_bytes() for file in ("brain.json", "run.json")}
    score = files["run.json"].index(b'"rooms": ') + len('"rooms": ')
    monkeypatch.setattr(trainer, "RUNS", tmp_path)
    for file, at in [("brain.json", 40), ("run.json", score), *(("run.json", len(files["run.json"]) * part // 9) for part in range(9)), ("run.json", -2)]:
        for name, data in files.items():
            (tmp_path / name).write_bytes(data)
        assert trainer.__getattr__(".")()
        (tmp_path / file).write_bytes(flipped(files[file], at % len(files[file])))
        with pytest.raises(SystemExit, match="changed"):
            trainer.__getattr__(".")


def test_a_finished_run_flies_nothing_more(whole, steps):
    before = (whole / "brain.json").read_bytes()
    steps["flown"] = 0
    trainer.race("memory", 3, "front", whole, SMALL, True)
    assert steps["flown"] == 0 and (whole / "brain.json").read_bytes() == before


@pytest.mark.parametrize("seed, changed", [(4, {}), (3, {"trip_s": 12}), (3, {"levels": (0,)}), (3, {"pay": {"new_floor": 1.0, "hard": -9.0}})], ids=["seed", "trip length", "kind of home", "pay"])
def test_a_run_never_carries_on_with_other_settings(whole, seed, changed):
    with pytest.raises(SystemExit, match="other settings"):
        trainer.race("memory", seed, "front", whole, SMALL._replace(**changed), True)


@pytest.mark.parametrize("stamp", ["version", "simulator"])
def test_a_run_never_carries_on_with_other_code(monkeypatch, whole, stamp):
    monkeypatch.setattr(trainer, stamp, lambda: "other")
    with pytest.raises(SystemExit, match="other code"):
        trainer.race("memory", 3, "front", whole, SMALL, True)


def test_the_simulators_fingerprint_changes_with_any_file_of_ours(tmp_path, monkeypatch):
    (tmp_path / "some_part.py").write_text("SPEED = 1", encoding="utf-8")
    monkeypatch.syspath_prepend(tmp_path)
    monkeypatch.setitem(sys.modules, "some_part", __import__("some_part"))
    before = trainer.simulator.__wrapped__()
    (tmp_path / "some_part.py").write_text("SPEED = 2", encoding="utf-8")
    assert before != trainer.simulator.__wrapped__()


def test_the_homes_and_the_other_players_are_worked_out_once_and_again_when_code_changes(tmp_path, monkeypatch, steps, whole):
    built, real = [], trainer.pool
    monkeypatch.setattr(trainer, "pool", lambda *asked: built.append(asked) or real(*asked))
    steps.update(flown=0, crash_at=2 * LESSON)
    with pytest.raises(Crash):
        trainer.race("memory", 5, "front", tmp_path / "same", SMALL, True)
    assert not built and steps["homes"] == {10: 2 * LESSON}
    for damaged in (trainer.RUNS / "ready").iterdir():
        damaged.write_bytes(flipped(damaged.read_bytes(), damaged.stat().st_size // 2))
    trainer.race("memory", 3, "front", tmp_path / "damaged", SMALL, True)
    assert len(built) == 2 and (tmp_path / "damaged/brain.json").read_bytes() == (whole / "brain.json").read_bytes()
    monkeypatch.setattr(trainer, "simulator", lambda: "other")
    trainer.race("memory", 3, "front", tmp_path / "other", SMALL, True)
    assert len(built) == 4 and steps["homes"][60] == 2 * (3 + 2) * EXAM


def test_trip_length_kind_of_home_and_pay_are_three_settings(tmp_path, monkeypatch, steps):
    flown, real = [], trainer.pool
    monkeypatch.setattr(trainer, "pool", lambda seeds, levels: flown.append((seeds[0], tuple(levels))) or real(seeds, levels))
    other = SMALL._replace(moves=2 * 160 * 80, trip_s=24, levels=(0,), pay={"new_floor": 0.0, "hard": 0.0, "contacts": 1.0})
    trainer.race("memory", 1, "front", tmp_path, other, True)
    note = told(tmp_path)
    assert flown == [(10_000, (0,)), (60_000, (0,))] and steps["homes"][60] == (3 + len(note["saves"])) * 2 * 2 * 80
    assert all(note["settings"][name] == told(tmp_path, "brain")["settings"][name] == json.loads(json.dumps(getattr(other, name))) for name in ("trip_s", "levels", "pay"))


@pytest.mark.parametrize("uneven", [{"trip_s": 6.3, "moves": 4 * 160 * 21}, {"moves": WHOLE + LESSON}, {"saves": 3}], ids=["a trip", "the moves", "the pickings"])
def test_a_budget_that_does_not_split_evenly_is_refused(tmp_path, steps, uneven):
    with pytest.raises(SystemExit, match="split"):
        trainer.race("memory", 1, "front", tmp_path, SMALL._replace(**uneven), True)
    assert steps["homes"][10] == 0


@pytest.mark.parametrize("pay", [{"new_room": 10.0, "new_floor": 1.0, "hard": -10.0}, {"new_room": 1.0, "new_floor": 2.0, "hard": -1.0}], ids=["race pay", "other pay"])
def test_she_is_paid_what_the_setting_says_for_rooms_floor_and_hard_hits(pay):
    if pay["hard"] == -10:
        assert trainer.Rules().pay == pay
    env = trainer.Practice(trainer.Bell(), trainer.Rules(pay=pay), homes=[judge.home(10_000, 9)], air=0.3)
    env.reset(seed=70_002)
    before, paid, hits, news, late = env.floor_seen(), 0.0, 0, 0, False
    while not late:
        _, reward, _, late, info = env.step(judge.E.FORWARD)
        paid, hits, news = paid + reward, hits + info["hard"], news + info["new_room"]
    assert hits and news and env.floor_seen() > before
    assert paid == pytest.approx(pay["new_room"] * news + pay["new_floor"] * (env.floor_seen() - before) + pay["hard"] * hits)


def walk(home, *spots):
    env = types.SimpleNamespace(homes=[{"map": None, "rooms": [], "doors": []}, home], _dmap=home["map"], radius=0.35, pos=spots[0])
    visited = trainer.Rooms(env)
    return [visited.news(spot) for spot in spots[1:]]


def test_a_room_counts_once_when_her_whole_body_is_in_it():
    home = {"map": object(), "rooms": [[0, 0, 5, 3], [2, 3.1, 4, 5], [0, 5.1, 5, 8], [4, 3.1, 7, 5], [7.1, 3, 11, 7]], "doors": [[2, 3, 3, 3.1], [2, 5, 3, 5.1], [7, 3.1, 7.1, 5]]}
    bed, bed_door, hall, hall_end, last, guest = (1, 1), (2.5, 3.05), (2.5, 4.05), (6, 4), (9, 5), (2.5, 6.5)
    assert walk(home, bed, bed_door, (2.5, 3.4), bed) == [False] * 3
    assert sum(walk(home, bed, hall, hall_end, last, hall, bed, guest, last)) == 3
    assert walk(home, bed_door, bed, hall) == [False, True]


def test_she_gets_her_own_last_look_and_nothing_else():
    home = judge.home(10_000, 9)
    env, plain = trainer.Practice(trainer.Bell(), trainer.Rules(), homes=[home], **trainer.ROOM), FastEnv(homes=[home], **trainer.ROOM)
    (told_her, _), (looks, _) = env.reset(seed=70_002), plain.reset(seed=70_002)
    for move in (1, 1, 3, 1, 2, 4, 1, 1, 0, 1) * 10:
        assert told_her.tolist() == looks[-trainer.LOOK:].tolist()
        told_her, looks = env.step(move)[0], plain.step(move)[0]


@pytest.mark.parametrize("sensors", trainer.SENSORS)
def test_a_practice_look_and_a_race_look_are_the_same_number_in_the_same_place(tmp_path, sensors):
    """In 40 places in a home, in dim light and in the judge's sunny room. Both must also be the number the truer nose gives there, her second sensor 28 degrees to her left."""
    house, dice, heard = judge.home(10_000, 9), np.random.default_rng(3), {}
    body, race_body = judge.bodies((trainer.SENSORS[sensors],), tmp_path)[trainer.SENSORS[sensors]], judge.bodies((EYES[sensors],), tmp_path)[EYES[sensors]]
    practice = trainer.Net(0, SMALL, [house], trainer.Bell(), body, **trainer.METHODS["memory"]).model.env.envs[0].unwrapped
    practice.reset(seed=1)
    for light, race in (("dim", judge.start(house, "still air", race_body)), ("sunny", judge.start(house, "all mixed", race_body))):
        eye, dice, heard[light] = race.eye._replace(jitter=0.0, **({"light": 1.0} if light == "dim" else {})), np.random.default_rng(3), []
        while len(heard[light]) < 40:
            (x, y), way, said = dice.uniform(0, race.room), dice.uniform(-math.pi, math.pi), []
            if not fits(x, y, race.room, race.boxes, race.radius):
                continue
            for env in (practice, race):
                env.eye, env.shine, env.weak, env.trouble, env.physics, env.chip = eye, race.shine, race.weak, Trouble(), race.physics, race.chip
                env.now[:], env.air_now = [x, y, 0, 0, way, 0, 0, 0, 0, 0, 0, judge.E.IDLE, 0, 0, MAX_M, MAX_M, MAX_M, MAX_M], np.array([0, 0, 1, 1, 0, 0], float)
                said.append(env.step(judge.E.IDLE)[0][-trainer.LOOK:].tolist())
            true = [sensor.passed_on(*sensor.look(x, y, way + turn, race.radius, race.room, race.boxes, race.shine, eye)[:2]) for turn in (0, math.radians(28))]
            want = [clean(true[0], race.body["sensor_max_m"]) / MAX_M, clean(true[1], race.body["sensor_max_m"]) / MAX_M if sensors == "both" else 1.0]
            assert said[0] == said[1] and said[0][:2] == pytest.approx(want, abs=1e-6)
            heard[light].append(said[0][:2])
    far = {light: sum(front == 1 for front, _ in looks) for light, looks in heard.items()}
    assert far["dim"] < far["sunny"] < 40 and any(front != left for front, left in heard["dim"])


def entered(folder, whole, settings=None, **changed):
    """The whole run's brain, with a note that says a race run made it, but for what's changed."""
    note = {name: value for name, value in told(whole).items() if name != "sha256"}
    race = {name: str(value) if isinstance(value, range) else value for name, value in trainer.Rules()._asdict().items()}
    note = {**note, "trial": False, "moves": 10_000_000, "saves": note["saves"][:1] * 5, **changed, "settings": {**note["settings"], **race, **(settings or {})}}
    (folder / "brain.json").write_bytes((whole / "brain.json").read_bytes())
    (folder / "run.json").write_bytes(trainer.signed(note))
    return f"{HERE / 'trainer.py'}:{os.path.relpath(folder, HOME)}"


@pytest.fixture
def scoreboard(monkeypatch, capsys):
    """The judge's table. Homes 15110 and 15111 stand in for race homes, and the repo's old brain for t1."""
    monkeypatch.setattr(judge, "RACE", range(15_110, 15_112))
    monkeypatch.setattr(judge, "T1", judge.sha([judge.BRAIN]))

    def table(who, homes="15110-15111", jobs="1"):
        judge.main(["--homes", homes, "--levels", "9", "--eyes", "front", "--rounds", "still air", "--seconds", "3", "--jobs", jobs, "--players", str(judge.BRAIN), who])
        return capsys.readouterr().out

    return table


@pytest.mark.parametrize("jobs", ["1", "2"])
def test_a_race_run_flies_in_race_homes_because_every_file_is_loaded_before_the_first_look(tmp_path, whole, scoreboard, jobs):
    assert "front sensor only" in scoreboard(entered(tmp_path, whole), jobs=jobs)


@pytest.mark.parametrize("settings, changed, why", [({}, {"moves": 9_600_000}, "9600000"), ({}, {"moves": 10_400_000}, "10400000"), ({}, {"saves": [{}] * 4}, "pickings 4"), ({}, {"saves": [{}] * 6}, "pickings 6"), ({}, {"trial": True}, "trial"),
                                                    ({"moves": 20_000_000}, {}, "20000000"), ({"practice": "range(10000, 10100)"}, {}, "10100"), ({"room": {"true_nose": True, "like_chip": True, "shake": False, "gaps": []}}, {}, "room")],
                         ids=["fewer moves", "more moves", "fewer pickings", "more pickings", "a trial", "a bigger budget", "other practice homes", "other practice world"])
def test_a_run_with_another_budget_cannot_enter_the_race_but_still_flies_in_practice_homes(tmp_path, whole, scoreboard, settings, changed, why):
    who = entered(tmp_path, whole, settings, **changed)
    with pytest.raises(SystemExit, match=f"can't enter the race.*{why}"):
        scoreboard(who)
    assert "front sensor only" in scoreboard(who, homes="13000-13001")


@pytest.mark.parametrize("nose", [{}, {"true_nose": False}], ids=["the note never heard of the truer nose", "it was off"])
def test_a_brain_that_learned_with_the_old_nose_is_never_flown_and_the_error_says_why(tmp_path, whole, nose):
    old = {name: value for name, value in told(whole)["settings"]["room"].items() if name != "true_nose"}
    with pytest.raises(SystemExit, match="learned with the old nose"):
        judge.player(entered(tmp_path, whole, {"room": {**old, **nose}}))


def test_the_settings_the_code_and_the_fingerprint_lie_beside_the_brain(whole):
    note, head = told(whole), subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
    assert note["brain_sha256"] == hashlib.sha256((whole / "brain.json").read_bytes()).hexdigest()
    assert note["settings"]["code"].removesuffix("-dirty") == head
    assert (note["settings"]["method"], note["settings"]["seed"], note["settings"]["sensors"]) == ("memory", 3, "front")
    assert note["settings"]["moves"] == SMALL.moves and note["settings"]["how"] and note["settings"]["tools"]["torch"]
    assert note["settings"]["room"] == json.loads(json.dumps(trainer.ROOM)) and note["settings"]["body"]["thrust_m_s2"] == 0.0053 and note["settings"]["body"]["left_present"] is False
    assert told(whole, "brain")["settings"] == note["settings"]


def test_never_moving_random_and_always_forward_stand_beside_her_score(whole, capsys):
    trainer.race("memory", 3, "front", whole, SMALL, True)
    said, beside = capsys.readouterr().out, told(whole)["beside"]
    assert list(beside) == ["never moves", "random", "always forward"] and all(name in said for name in beside)


def scored(still_rooms, still_hits, windy_rooms, windy_hits):
    """What a picking says, from the hard hits in all 1,200 trips of a round."""
    return {"still air": {"rooms": still_rooms, "hits": still_hits / 1_200}, "as she is": {"rooms": windy_rooms, "hits": windy_hits / 1_200}}


@pytest.mark.parametrize("saves, kept", [
    ([(0.30, 4, 0.3, 4), (0.50, 305, 0.5, 305)], 1),
    ([(0.3, 0, 0.3, 0), (0.5, 19, 0.5, 0)], 1),
    ([(0.3, 0, 0.3, 0), (0.5, 0, 0.5, 19)], 1),
    ([(0.3, 0, 0.3, 0), (0.5, 18, 0.5, 18), (0.4, 0, 0.4, 0)], 2),
    ([(0.3, 0, 0.9, 0), (0.4, 0, 0.1, 0)], 2),
    ([(0.9, 40, 0.9, 40), (0.4, 23, 0.9, 1), (0.5, 2, 0.5, 22), (0.8, 0, 0.8, 31)], 3),
    ([(0.5, 30, 0.5, 30), (0.5, 40, 0.5, 0)], 2),
    ([(0.3, 0, 0.3, 0), (0.5, 0, 0.5, 0), (0.5, 0, 0.5, 0)], 2),
], ids=["a bumpy one loses to a safe one", "too many hits in still air", "too many hits in moving air", "6 in 400 trips is still safe", "rooms count in still air", "none is safe: the fewest hits, then the most rooms",
        "none is safe: the hits of both rounds are added up", "on a tie the file and the note name the same brain"])
def test_a_run_keeps_the_save_race_rule_2_would_keep(tmp_path, pretend, saves, kept):
    asked = []
    note = pretend(SMALL._replace(moves=len(saves) * LESSON, saves=len(saves)), lambda number: scored(*saves[number - 1]), other=lambda who: asked.append(who) or scored(len(asked), 0, len(asked), 0))
    assert note["kept"] == kept and told(tmp_path, "brain")["layers"][0] == [kept]
    assert note["saves"] == [{"moves": (number + 1) * LESSON, **scored(*save)} for number, save in enumerate(saves)]
    assert asked == ["still", "random", "forward", str(trainer.T1)] and note["beside"] == {name: scored(number, 0, number, 0) for number, name in enumerate(("never moves", "random", "always forward", "t1"), 1)}


def test_a_run_started_again_still_knows_its_best_brain_and_every_score(tmp_path, pretend):
    rules, picked, crashes = SMALL._replace(moves=3 * LESSON, saves=3), lambda number: scored(1 / number, 0, 0, 0), [2, 3]
    for _ in range(2):
        with pytest.raises(Crash):
            pretend(rules, picked, crashes=crashes)
    note = pretend(rules, picked)
    assert note["restarts"] == 2 and note["saves"] == [{"moves": number * LESSON, **picked(number)} for number in (1, 2, 3)]
    assert note["kept"] == 1 and told(tmp_path, "brain")["layers"][0] == [1]


class Hopper:
    """She hops from room to room by a script of one word a move: the room she's in, and ! for a hard hit."""

    radius, obs, pos = 0.35, np.zeros(trainer.LOOK), (2, 2)

    def __init__(self, script):
        self.script = iter(script.split())

    def step(self, _):
        word = next(self.script)
        self.pos = 5 * int(word[0]) + 2, 2
        return self.obs, 0.0, False, False, {"hard": word.endswith("!")}


def test_a_picking_counts_every_room_and_hard_hit_in_every_home_under_its_own_round(monkeypatch):
    trips = {("still air", 1): "1 2 2", ("still air", 1_001): "1! 1! 0", ("still air", 2): "0 0 0", ("still air", 1_002): "1 0 0",
             ("as she is", 1): "0! 0! 0!", ("as she is", 1_001): "0 0 0", ("as she is", 2): "1! 0! 0", ("as she is", 1_002): "0! 0 0!"}
    homes = [{"seed": seed, "rooms": [[0, 0, 4, 4], [5, 0, 9, 4], [10, 0, 14, 4]]} for seed in (1, 2)]
    monkeypatch.setattr(judge, "start", lambda home, trouble, body: Hopper(trips[trouble, home["seed"]]))
    got = trainer.exam(judge.Always(1), homes, "no body", SMALL._replace(picks=2, trip_s=3 * judge.TICK))
    assert got == {"still air": {"rooms": 4 / 4, "hits": 2 / 4}, "as she is": {"rooms": 1 / 4, "hits": 7 / 4}}


@pytest.mark.parametrize("where, seed", [*itertools.product(("practice", "picking"), (2_000, 2_199, 9_999, 10_200, 13_000, 50_000, 59_999, 60_400)), ("practice", 60_000), ("picking", 10_000)])
def test_other_homes_are_refused_before_one_is_built(tmp_path, monkeypatch, where, seed):
    monkeypatch.setattr(trainer, "pool", lambda *_: pytest.fail("it built a home"))
    with pytest.raises(SystemExit, match=str(seed)):
        trainer.race("memory", 0, "front", tmp_path, SMALL._replace(**{where: range(seed, seed + 1)}), True)


@pytest.mark.parametrize("code, t1, rules", [("abc-dirty", judge.T1, trainer.Rules()), ("abc", "another file", trainer.Rules()), ("abc", judge.T1, SMALL)], ids=["code not committed", "no t1", "other rules"])
def test_a_race_run_refuses_to_start_but_a_trial_may(tmp_path, monkeypatch, code, t1, rules):
    began = []
    monkeypatch.setattr(trainer, "run", lambda *_: began.append(True))
    monkeypatch.setattr(trainer, "version", lambda: code)
    monkeypatch.setattr(judge, "sha", lambda _: t1)
    with pytest.raises(SystemExit, match="race run"):
        trainer.race("memory", 0, "front", tmp_path, rules)
    assert not began
    trainer.race("memory", 0, "front", tmp_path, rules, True)
    monkeypatch.setattr(trainer, "version", lambda: "abc")
    monkeypatch.setattr(judge, "sha", lambda _: judge.T1)
    trainer.race("memory", 0, "front", tmp_path)
    assert len(began) == 2


def test_every_practice_trip_in_a_run_has_its_own_body_air_and_faults_and_never_the_middle_body(tmp_path, monkeypatch, whole):
    trips, real = [], trainer.Practice.reset

    def reset(env, **how):
        obs = real(env, **how)
        trips.append({**env.physics._asdict(), **env.chip._asdict(), **{name: getattr(env.eye, name) for name in sensor.RANGES}, "walls": env.shine[0], "things": env.shine[-1], "weaker side": env.trouble.left_push * env.trouble.right_push, "air": env.air_now[0]})
        assert env.like_chip and env.trouble.broken == 0.01 and trips[-1].pop("missed") == 2 * env.body["wifi_loss_rate"] ** 2 > 0
        return obs

    monkeypatch.setattr(trainer.Practice, "reset", reset)
    trainer.race("memory", 3, "front", tmp_path, SMALL._replace(moves=2 * LESSON, saves=1), True)
    middle = {**FastEnv(homes=[judge.home(10_000, 9)]).nominal._asdict(), "weaker side": 1}
    assert len(trips) >= 2 * SMALL.trips and 0.9 * TOP_AIR < max(trip["air"] for trip in trips) <= TOP_AIR
    for name, drawn in {name: [trip[name] for trip in trips] for name in trips[0]}.items():
        assert len(set(drawn)) > (0.6 if name == "fold" else 0.99) * len(trips) and middle.get(name) not in drawn, name


def test_the_command_starts_the_race_rules_or_a_short_trial_and_saves_outside_the_repo(monkeypatch, tmp_path):
    ran = []
    monkeypatch.setattr(trainer, "race", lambda *args: ran.append(args))
    monkeypatch.setattr(trainer, "RUNS", HOME)
    trainer.main(["memory", "2", "both", "--out", str(tmp_path)])
    trainer.main(["memory", "2", "both", "--trial"])
    assert ran[0] == ("memory", 2, "both", tmp_path, trainer.Rules(), False)
    assert ran[1][4:] == (trainer.TRIAL, True) and ran[1][3].name == "trial-memory-2-both"
    assert HERE.parents[2] not in ran[1][3].parents


@pytest.mark.parametrize("sensors", trainer.SENSORS)
def test_a_picking_trip_is_the_trip_the_scoreboard_would_fly(tmp_path, sensors):
    body = judge.bodies((trainer.SENSORS[sensors],), tmp_path)[trainer.SENSORS[sensors]]
    race = judge.bodies((EYES[sensors],), tmp_path)[EYES[sensors]]
    trips = [(judge.home(seed, 9), trouble) for trouble in ("still air", "as she is") for seed in (10_001, 10_002, 10_003, 10_008, 10_020)]
    got = [trainer.fly(judge.Always(1), *trip, body, trainer.Rules(), lambda: None) for trip in trips]
    want = [judge.fly(judge.Always(1), *trip, race, 600) for trip in trips]
    assert any(rooms for rooms, _ in got) and got == [(trip.rooms, trip.hard) for trip in want]


def test_every_picking_trip_has_its_own_dice_and_starts_with_an_empty_memory(tmp_path, monkeypatch):
    met, empty, real, dice = [], [], judge.start, np.random.default_rng(1)

    def start(home, trouble, body):
        env = real(home, trouble, body)
        met.append((trouble, judge.fingerprint(env)))
        return env

    class Watched(trainer.Memory):
        def pick(self, look):
            empty.append(not self.said.any() and not self.kept.any())
            return super().pick(look)

    monkeypatch.setattr(judge, "start", start)
    who = Watched([dice.normal(size=size) for size in ((32, trainer.LOOK), (32, 8), 32, 32, (5, 8), 5)])
    trainer.exam(who, [judge.home(10_000, 9)], judge.bodies(("front",), tmp_path)["front"], SMALL._replace(picks=3))
    assert [trouble for trouble, _ in met] == ["still air"] * 3 + ["as she is"] * 3 and len(set(met)) == 6
    assert np.flatnonzero(empty).tolist() == list(range(0, 6 * 20, 20))


def test_the_judge_flies_a_finished_brain(whole):
    who = judge.player(f"{HERE / 'trainer.py'}:{os.path.relpath(whole, HOME)}")
    body = str(whole / "body_front.json")
    trip = judge.fly(who, judge.home(10_000, 9), "as she is", body, 60)
    assert trip.floor > 0 and trip == judge.fly(who, judge.home(10_000, 9), "as she is", body, 60)


def test_the_saved_memory_brain_moves_like_the_network_that_learned(tmp_path):
    room = {"homes": [judge.home(10_000, 9)], "bell": trainer.Bell(), "rules": SMALL}
    net = trainer.Net(5, body=judge.bodies(("front",), tmp_path)["front"], **room, **trainer.METHODS["memory"])
    env = trainer.Practice(**{**room, "rules": trainer.Rules()}, **trainer.ROOM)
    for weights in net.model.policy.parameters():
        trainer.torch.nn.init.normal_(weights, std=0.2)
    who, (obs, _), state, moves = trainer.Memory(json.loads(json.dumps(net.brain()))["layers"]), env.reset(seed=77_777), None, []
    for t in range(300):
        want, state = net.model.predict(obs, state=state, episode_start=np.array([t == 0]), deterministic=True)
        moves.append(who.pick(who.observe(obs)))
        assert moves[-1] == want
        obs, *_ = env.step(int(np.random.default_rng(t).integers(5)))
    assert len(set(moves)) > 1
