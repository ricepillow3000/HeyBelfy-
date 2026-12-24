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
from fast import FastEnv

SMALL = trainer.Rules(moves=8_000, saves=2, trips=32, practice=range(10_000, 10_002), picking=range(60_000, 60_001), picks=2, trip_s=18)
LESSON, EXAM, WHOLE = 32 * 60, 2 * 60, 4 * 32 * 60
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


def test_every_practice_move_counts_and_she_only_practises_on_practice_homes(tmp_path, steps, whole):
    trainer.race("memory", 4, "front", tmp_path, SMALL, True)
    note = told(tmp_path)
    assert steps["homes"] == {10: WHOLE, 60: 2 * EXAM}
    assert note["moves"] == WHOLE and 0.8 * SMALL.moves < WHOLE <= SMALL.moves and len(note["saves"]) == SMALL.saves


def test_a_run_stops_at_its_last_minute_with_a_brain_that_was_picked_in_time(tmp_path, monkeypatch, steps, whole):
    steps.update(flown=0, crash_at=7_000)
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 10)
    trainer.race("memory", 1, "front", tmp_path, SMALL._replace(moves=10_000_000, minutes=10), True)
    assert 0.6 * 6_000 < steps["flown"] <= 6_001
    assert told(tmp_path)["minutes"] <= 10.1 and told(tmp_path)["saves"] and (tmp_path / "brain.json").exists()


def test_time_used_before_a_crash_still_counts(tmp_path, monkeypatch, steps, whole):
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 10)
    timed = SMALL._replace(moves=10_000_000, minutes=10)
    steps.update(flown=0, crash_at=3_000)
    with pytest.raises(Crash):
        trainer.race("memory", 1, "front", tmp_path, timed, True)
    trainer.race("memory", 1, "front", tmp_path, timed, True)
    assert steps["flown"] <= 3_000 + 6_000 - LESSON + 1


def test_when_the_pc_suddenly_crawls_the_run_still_stops_and_keeps_the_brain_it_had(tmp_path, monkeypatch, steps, whole):
    steps["flown"], late = 0, 2 * LESSON + EXAM + 100
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 10 + 10 * max(steps["flown"] - late, 0))
    trainer.race("memory", 1, "front", tmp_path, SMALL._replace(minutes=20), True)
    assert late < steps["flown"] <= late + 90 and len(told(tmp_path)["saves"]) == 1 and (tmp_path / "brain.json").exists()


def test_after_two_crashes_the_same_command_flies_only_the_rest_and_ends_with_the_same_brain(tmp_path, whole, steps):
    for crash_at in (LESSON + 300, LESSON + EXAM - 20):
        steps.update(flown=0, crash_at=crash_at)
        with pytest.raises(Crash):
            trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes()
    assert {**told(tmp_path), "minutes": 0} == {**told(whole), "minutes": 0}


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
    steps.update(flown=0, crash_at=LESSON + 100)
    with pytest.raises(Crash):
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    [good] = tmp_path.glob("state*")
    good.with_name("state-00002.save").write_bytes(harm(good.read_bytes()))
    steps["flown"] = 0
    trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert good.name == "state-00001.save" and len(list(tmp_path.glob("state*"))) == 1
    assert steps["flown"] == WHOLE + 2 * EXAM - LESSON and (tmp_path / "brain.json").read_bytes() == (whole / "brain.json").read_bytes()


def test_a_run_with_nothing_but_a_damaged_save_stops_and_says_so(tmp_path, steps, whole):
    [good] = whole.glob("state*")
    (tmp_path / good.name).write_bytes(flipped(good.read_bytes(), good.stat().st_size // 2))
    steps["flown"] = 0
    with pytest.raises(SystemExit, match="damaged"):
        trainer.race("memory", 3, "front", tmp_path, SMALL, True)
    assert steps["flown"] == 0


def test_a_brain_that_changed_after_its_run_wrote_it_is_never_flown(tmp_path, monkeypatch, whole):
    files = {file: (whole / file).read_bytes() for file in ("brain.json", "run.json")}
    monkeypatch.setattr(trainer, "RUNS", tmp_path)
    for file, data in files.items():
        (tmp_path / file).write_bytes(data)
    assert trainer.__getattr__(".")()
    (tmp_path / "brain.json").write_bytes(flipped(files["brain.json"], 40))
    with pytest.raises(SystemExit, match="changed"):
        trainer.__getattr__(".")


def test_a_finished_run_flies_nothing_more(whole, steps):
    before = (whole / "brain.json").read_bytes()
    steps["flown"] = 0
    trainer.race("memory", 3, "front", whole, SMALL, True)
    assert steps["flown"] == 0 and (whole / "brain.json").read_bytes() == before


@pytest.mark.parametrize("seed, changed", [(4, {}), (3, {"trip_s": 24}), (3, {"levels": (0,)}), (3, {"pay": {"new_floor": 1.0, "hard": -9.0}})], ids=["seed", "trip length", "kind of home", "pay"])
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
    other = SMALL._replace(trip_s=24, levels=(0,), pay={"new_floor": 0.0, "hard": 0.0, "contacts": 1.0})
    trainer.race("memory", 1, "front", tmp_path, other, True)
    note = told(tmp_path)
    assert flown == [(10_000, (0,)), (60_000, (0,))] and steps["homes"][60] == (3 + len(note["saves"])) * 2 * 80
    assert all(note["settings"][name] == told(tmp_path, "brain")["settings"][name] == json.loads(json.dumps(getattr(other, name))) for name in ("trip_s", "levels", "pay"))


def test_a_trip_the_network_cannot_split_evenly_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="split"):
        trainer.race("memory", 1, "front", tmp_path, SMALL._replace(trip_s=18.3), True)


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


def flights(rooms, hits):
    return np.column_stack([np.broadcast_to(rooms, 400), np.broadcast_to(hits, 400)]).astype(float)


BUSY = np.arange(400) % 10
STILL, RANDOM, T1 = flights(0.1, 0), flights(0.2, BUSY), flights(0.2, BUSY / 2)


@pytest.mark.parametrize("saves, kept", [
    ([(0.9, BUSY + 1), (0.4, BUSY / 2), (0.3, 0)], 2),
    ([(0.4, BUSY / 2), (0.5, BUSY / 2 + (BUSY == 3)), (0.45, 0)], 3),
    ([(0.4, BUSY / 2), (0.5, BUSY / 2 + (np.arange(400) == 3)), (0.45, 0)], 2),
    ([(0.9, BUSY + 3), (0.4, BUSY + 1), (0.5, BUSY + 1), (0.8, BUSY + 2)], 3),
], ids=["a bumpy one loses to the most rooms of the rest", "one more hit in every 10th home is too bumpy", "one more hit in 400 homes could be luck", "all too bumpy: the fewest hits, then the most rooms"])
def test_a_run_keeps_the_save_with_the_most_rooms_that_hits_no_more_than_the_safer_of_random_and_t1(tmp_path, monkeypatch, whole, saves, kept):
    class Learner:
        def __init__(self, *_, **__):
            self.lessons, self.model = 0, types.SimpleNamespace(get_parameters=lambda: None)

        def lesson(self, _):
            self.lessons += 1
            return 0.0

        def brain(self):
            return {"layers": [[self.lessons]] * 6}

    def exam(who, *_):
        return flights(*saves[int(who.layers[0][0]) - 1]) if isinstance(who, trainer.Memory) else next(others)

    others = iter([STILL, RANDOM, flights(0.5, BUSY / 4), T1])
    monkeypatch.setattr(trainer, "Net", Learner)
    monkeypatch.setattr(trainer, "exam", exam)
    asked = []
    monkeypatch.setattr(judge, "player", asked.append)
    monkeypatch.setattr(trainer, "simulator", lambda: str(tmp_path))
    monkeypatch.setattr(trainer, "houses", lambda _: ([], [None]))
    monkeypatch.setattr(judge, "sha", lambda _: judge.T1)
    trainer.race("memory", 0, "front", tmp_path, SMALL._replace(moves=len(saves) * LESSON, saves=len(saves)), True)
    note = told(tmp_path)
    assert note["kept"] == kept and told(tmp_path, "brain")["layers"][0] == [kept]
    assert [save["rooms"] for save in note["saves"]] == [pytest.approx(rooms) for rooms, _ in saves]
    assert dict(zip(note["beside"], asked)) == {"never moves": "still", "random": "random", "always forward": "forward", "t1": str(trainer.T1)} and note["beside"]["t1"]["hits"] == pytest.approx(2.25)


def test_a_brain_that_hits_hard_twice_as_often_hardly_ever_slips_through_and_an_equal_one_seldom_falls():
    dice, rules, slipped, fair = np.random.default_rng(1), trainer.Rules(), 0, 0
    for _ in range(200):
        homes = dice.gamma(1, 1, len(rules.picking))
        safer, hers, same = (flights(0, dice.negative_binomial(0.35, 0.35 / (0.35 + np.outer(times * 0.133 * homes, np.ones(rules.picks)))).mean(1)) for times in (1, 2, 1))
        slipped += trainer.graded(hers, {"random": safer})["bumps"] == 0
        fair += trainer.graded(same, {"random": safer})["bumps"] == 0
    assert slipped < 0.01 * 200 and fair > 0.9 * 200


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
    trips, real = [], FastEnv.reset

    def reset(env, **how):
        obs = real(env, **how)
        if env.homes[0]["seed"] == 10_000:
            trips.append({**env.physics._asdict(), **env.chip._asdict(), "sees": env.trouble.sees_m, "weaker side": env.trouble.left_push * env.trouble.right_push, "air": env.air_now[0]})
            assert env.like_chip and env.trouble.broken == 0.01 and trips[-1].pop("missed") == 2 * env.body["wifi_loss_rate"] ** 2 > 0
        return obs

    monkeypatch.setattr(FastEnv, "reset", reset)
    trainer.race("memory", 3, "front", tmp_path, SMALL._replace(moves=2 * LESSON, saves=1), True)
    middle = {**FastEnv(homes=[judge.home(10_000, 9)]).nominal._asdict(), "sees": math.inf, "weaker side": 1}
    assert len(trips) >= 2 * SMALL.trips
    for name, drawn in {name: [trip[name] for trip in trips] for name in trips[0]}.items():
        assert len(set(drawn)) > (0.6 if name == "fold" else 0.99) * len(trips) and middle.get(name) not in drawn, name


def test_the_command_starts_the_race_rules_or_a_short_trial_and_saves_outside_the_repo(monkeypatch, tmp_path):
    ran = []
    monkeypatch.setattr(trainer, "race", lambda *args: ran.append(args))
    monkeypatch.setattr(trainer, "RUNS", HOME)
    trainer.main(["memory", "2", "both", "--out", str(tmp_path)])
    trainer.main(["memory", "2", "both", "--trial", "2"])
    assert ran[0] == ("memory", 2, "both", tmp_path, trainer.Rules(), False)
    assert ran[1][4:] == (trainer.TRIAL._replace(minutes=2.0), True) and ran[1][3].name == "trial-memory-2-both"
    assert HERE.parents[2] not in ran[1][3].parents


@pytest.mark.parametrize("sensors", trainer.SENSORS)
def test_a_picking_trip_is_the_trip_the_scoreboard_would_fly(tmp_path, sensors):
    body, home = judge.bodies((trainer.SENSORS[sensors],), tmp_path)[trainer.SENSORS[sensors]], judge.home(10_001, 9)
    trips = [{**home, "seed": seed} for seed in range(10_001, 10_005)]
    hits = [trainer.fly(judge.Always(1), trip, body, trainer.Rules(), lambda: None)[1] for trip in trips]
    assert any(hits) and hits == [judge.fly(judge.Always(1), trip, "wrong body", body, 600).hard for trip in trips]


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
