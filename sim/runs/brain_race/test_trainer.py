import collections
import functools
import hashlib
import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import pytest

pytest.importorskip("sb3_contrib")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import judge
import trainer
from fast import FastEnv

SMALL = trainer.Rules(moves=8_400, saves=2, trips=32, practice=range(10_000, 10_002), picking=range(60_000, 60_001), trip_s=18)
LESSON, EXAM, WHOLE = 32 * 60, 2 * 60, 2 * (2 * 32 * 60 + 2 * 60)
METHODS = ("pilot", "leash", "memory")


class Crash(Exception):
    pass


@pytest.fixture(scope="module")
def steps():
    """Counts every step really flown, by the homes she could be in, and can crash the run at one of them. Homes are built once, to save time."""
    seen, real = {"flown": 0, "homes": collections.Counter(), "crash_at": None}, FastEnv.step

    def step(env, move):
        if seen["flown"] == seen["crash_at"]:
            seen["crash_at"] = None
            raise Crash
        seen["flown"] += 1
        seen["homes"][tuple(sorted({home["seed"] // 1_000 for home in env.homes}))] += 1
        return real(env, move)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(FastEnv, "step", step)
        patch.setattr(trainer, "pool", functools.cache(trainer.pool))
        patch.setattr(trainer, "version", functools.cache(trainer.version))
        yield seen


@pytest.fixture(autouse=True)
def fresh_count(steps):
    steps.update(flown=0, homes=collections.Counter(), crash_at=None)


@pytest.fixture(scope="module")
def whole(tmp_path_factory, steps):
    """One run of each method that nothing stopped, and where it flew."""
    made, flown = {}, {}

    def run(method):
        if method not in made:
            made[method] = tmp_path_factory.mktemp(method)
            steps.update(flown=0, homes=collections.Counter())
            trainer.race(method, 3, "front", made[method], SMALL, True)
            flown[method] = steps["homes"]
        return made[method]

    run.flown = flown

    return run


def told(folder, name="run"):
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("method", METHODS)
def test_every_flight_counts_and_she_only_practises_on_practice_homes(whole, method):
    note = told(whole(method))
    assert whole.flown[method] == {(10,): WHOLE - 2 * EXAM, (60,): 2 * EXAM} and 0.8 * SMALL.moves < WHOLE <= SMALL.moves
    assert note["moves"] == WHOLE and len(note["saves"]) == SMALL.saves


@pytest.mark.parametrize("method", METHODS)
def test_a_run_stops_at_its_last_minute_with_a_brain_that_was_picked_in_time(tmp_path, monkeypatch, steps, method):
    steps["crash_at"] = 7_000
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 10)
    trainer.race(method, 1, "front", tmp_path, SMALL._replace(moves=10_000_000, minutes=10), True)
    assert 0.6 * 6_000 < steps["flown"] <= 6_001
    assert told(tmp_path)["minutes"] <= 10.1 and told(tmp_path)["saves"] and (tmp_path / "brain.json").exists()


def test_time_used_before_a_crash_still_counts(tmp_path, monkeypatch, steps):
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 10)
    timed = SMALL._replace(moves=10_000_000, minutes=10)
    steps["crash_at"] = 3_000
    with pytest.raises(Crash):
        trainer.race("pilot", 1, "front", tmp_path, timed, True)
    trainer.race("pilot", 1, "front", tmp_path, timed, True)
    assert steps["flown"] <= 3_000 + 6_000 - LESSON + 1


def test_when_the_pc_suddenly_crawls_the_run_still_stops_and_keeps_the_brain_it_had(tmp_path, monkeypatch, steps):
    late = WHOLE // 2 + 100
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 10 + 10 * max(steps["flown"] - late, 0))
    trainer.race("pilot", 1, "front", tmp_path, SMALL._replace(minutes=20), True)
    assert late < steps["flown"] <= late + 90 and len(told(tmp_path)["saves"]) == 1 and (tmp_path / "brain.json").exists()


@pytest.mark.parametrize("method", METHODS)
def test_after_two_crashes_the_same_command_flies_only_the_rest_and_ends_with_the_same_brain(tmp_path, whole, steps, method):
    clean = whole(method)
    for crash_at in (LESSON + 100, LESSON + EXAM - 20):
        steps.update(flown=0, crash_at=crash_at)
        with pytest.raises(Crash):
            trainer.race(method, 3, "front", tmp_path, SMALL, True)
    steps["flown"] = 0
    trainer.race(method, 3, "front", tmp_path, SMALL, True)
    assert (tmp_path / "brain.json").read_bytes() == (clean / "brain.json").read_bytes()
    assert told(tmp_path)["saves"] == told(clean)["saves"] and steps["flown"] == WHOLE - 2 * LESSON


def test_a_second_run_in_the_same_folder_is_refused_while_the_first_one_flies(tmp_path, monkeypatch, whole):
    refused, real = [], trainer.houses

    def houses(rules):
        if not refused:
            with pytest.raises(SystemExit) as stop:
                refused.append(True)
                trainer.race("pilot", 3, "front", tmp_path, SMALL, True)
            refused[0] = str(stop.value)
        return real(rules)

    monkeypatch.setattr(trainer, "houses", houses)
    trainer.race("pilot", 3, "front", tmp_path, SMALL, True)
    assert "another run" in refused[0] and (tmp_path / "brain.json").read_bytes() == (whole("pilot") / "brain.json").read_bytes()


def test_a_run_carries_on_while_somebody_reads_every_save_as_it_is_written(tmp_path, monkeypatch, whole):
    readers, real = [], os.fsync

    def fsync(file):
        readers.extend(path.open("rb") for path in tmp_path.iterdir() if path.name != "lock")
        real(file)

    monkeypatch.setattr(os, "fsync", fsync)
    trainer.race("pilot", 3, "front", tmp_path, SMALL, True)
    for reader in readers:
        reader.close()
    assert readers and (tmp_path / "brain.json").read_bytes() == (whole("pilot") / "brain.json").read_bytes()


def flipped(data, at):
    return data[:at] + bytes([data[at] ^ 1]) + data[at + 1:]


@pytest.mark.parametrize("harm", [lambda data: data[:-100], lambda data: b"", *(lambda data, part=part: flipped(data, len(data) * part // 8) for part in range(8))], ids=["cut off", "empty", *(f"one bit wrong at {part} eighths" for part in range(8))])
def test_a_save_cut_off_or_damaged_is_skipped_for_the_one_before(tmp_path, steps, whole, harm):
    steps["crash_at"] = LESSON + 100
    with pytest.raises(Crash):
        trainer.race("pilot", 3, "front", tmp_path, SMALL, True)
    [good] = tmp_path.glob("state*")
    good.with_name("state-00002.save").write_bytes(harm(good.read_bytes()))
    steps["flown"] = 0
    trainer.race("pilot", 3, "front", tmp_path, SMALL, True)
    assert good.name == "state-00001.save" and len(list(tmp_path.glob("state*"))) == 1
    assert steps["flown"] == WHOLE - LESSON and (tmp_path / "brain.json").read_bytes() == (whole("pilot") / "brain.json").read_bytes()


def test_a_run_with_nothing_but_a_damaged_save_stops_and_says_so(tmp_path, steps, whole):
    [good] = whole("pilot").glob("state*")
    (tmp_path / good.name).write_bytes(flipped(good.read_bytes(), good.stat().st_size // 2))
    steps["flown"] = 0
    with pytest.raises(SystemExit, match="damaged"):
        trainer.race("pilot", 3, "front", tmp_path, SMALL, True)
    assert steps["flown"] == 0


def test_a_brain_that_changed_after_its_run_wrote_it_is_never_flown(tmp_path, monkeypatch, whole):
    monkeypatch.setattr(trainer, "RUNS", tmp_path)
    for file in ("brain.json", "run.json"):
        (tmp_path / file).write_bytes((whole("pilot") / file).read_bytes())
    assert trainer.__getattr__(".")()
    (tmp_path / "brain.json").write_bytes(flipped((tmp_path / "brain.json").read_bytes(), 40))
    with pytest.raises(SystemExit, match="changed"):
        trainer.__getattr__(".")


def test_a_finished_run_flies_nothing_more(whole, steps):
    before = (whole("pilot") / "brain.json").read_bytes()
    steps["flown"] = 0
    trainer.race("pilot", 3, "front", whole("pilot"), SMALL, True)
    assert steps["flown"] == 0 and (whole("pilot") / "brain.json").read_bytes() == before


@pytest.mark.parametrize("seed, changed", [(4, {}), (3, {"trip_s": 24}), (3, {"levels": (9,)}), (3, {"pay": {"new_floor": 1.0, "hard": -9.0}})], ids=["seed", "trip length", "kind of home", "pay"])
def test_a_run_never_carries_on_with_other_settings(whole, seed, changed):
    with pytest.raises(SystemExit, match="other settings"):
        trainer.race("pilot", seed, "front", whole("pilot"), SMALL._replace(**changed), True)


@pytest.mark.parametrize("stamp", ["version", "simulator"])
def test_a_run_never_carries_on_with_other_code(monkeypatch, whole, stamp):
    whole("pilot")
    monkeypatch.setattr(trainer, stamp, lambda: "other")
    with pytest.raises(SystemExit, match="other code"):
        trainer.race("pilot", 3, "front", whole("pilot"), SMALL, True)


def test_the_simulators_fingerprint_changes_with_any_file_of_ours(tmp_path, monkeypatch):
    (tmp_path / "some_part.py").write_text("SPEED = 1", encoding="utf-8")
    monkeypatch.syspath_prepend(tmp_path)
    monkeypatch.setitem(sys.modules, "some_part", __import__("some_part"))
    before = trainer.simulator()
    (tmp_path / "some_part.py").write_text("SPEED = 2", encoding="utf-8")
    assert before != trainer.simulator()


def test_trip_length_kind_of_home_and_pay_are_three_settings(tmp_path, monkeypatch, steps):
    flown, real = [], trainer.pool
    monkeypatch.setattr(trainer, "pool", lambda seeds, levels: flown.append((seeds[0], tuple(levels))) or real(seeds, levels))
    other = SMALL._replace(trip_s=24, levels=(9,), pay={"new_floor": 0.0, "hard": 0.0, "contacts": 1.0})
    trainer.race("memory", 1, "front", tmp_path, other, True)
    note = told(tmp_path)
    assert flown == [(10_000, (9,)), (60_000, (9,))] and steps["homes"][60,] == 2 * 80
    assert all(note["settings"][name] == told(tmp_path, "brain")["settings"][name] == json.loads(json.dumps(getattr(other, name))) for name in ("trip_s", "levels", "pay"))


def test_a_trip_the_network_cannot_split_evenly_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="split"):
        trainer.race("memory", 1, "front", tmp_path, SMALL._replace(trip_s=18.3), True)


@pytest.mark.parametrize("pay", [{"new_floor": 1.0, "hard": -10.0}, {"new_floor": 2.0, "hard": -1.0}], ids=["race pay", "other pay"])
def test_she_is_paid_what_the_setting_says_for_floor_and_hard_hits(pay):
    if pay["hard"] == -10:
        assert trainer.Rules().pay == pay
    env = trainer.Practice(trainer.Meter(), trainer.Rules(pay=pay), homes=[judge.home(10_000, 9)], air=0.3)
    env.reset(seed=70_001)
    before, paid, hits, late = env.floor_seen(), 0.0, 0, False
    while not late:
        _, reward, _, late, info = env.step(judge.E.FORWARD)
        paid, hits = paid + reward, hits + info["hard"]
    assert hits and env.floor_seen() > before and paid == pytest.approx(pay["new_floor"] * (env.floor_seen() - before) + pay["hard"] * hits)


@pytest.mark.parametrize("pilot", [False, True], ids=["alone", "with the pilot's move"])
def test_she_gets_her_own_looks_and_the_pilots_move_and_nothing_else(pilot):
    home, who = judge.home(10_000, 9), trainer.Simple()
    env, plain = trainer.Practice(trainer.Meter(), trainer.Rules(), pilot, homes=[home], **trainer.ROOMS["practice"]), FastEnv(homes=[home], **trainer.ROOMS["practice"])
    (told_her, _), (looks, _) = env.reset(seed=70_002), plain.reset(seed=70_002)
    for move in (1, 1, 3, 1, 2, 4, 1, 1, 0, 1) * 10:
        said = np.eye(5)[who.pick(who.observe(looks[-trainer.LOOK:]))] if pilot else np.zeros(5)
        assert told_her.tolist() == [*looks.tolist(), *said.tolist()]
        told_her, looks = env.step(move)[0], plain.step(move)[0]


@pytest.mark.parametrize("method", ("leash", "memory"))
def test_no_two_practice_trips_in_a_run_are_the_same(tmp_path, monkeypatch, method):
    met, real = [], FastEnv.reset

    def reset(env, **how):
        told_her = real(env, **how)
        if env.homes[0]["seed"] < 60_000:
            met.append(judge.fingerprint(env))
        return told_her

    monkeypatch.setattr(FastEnv, "reset", reset)
    trainer.race(method, 3, "front", tmp_path, SMALL, True)
    assert len(set(met)) == len(met) >= 4 * SMALL.trips


def test_the_settings_the_code_and_the_fingerprint_lie_beside_the_brain(whole):
    note, head = told(whole("leash")), subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
    assert note["brain_sha256"] == hashlib.sha256((whole("leash") / "brain.json").read_bytes()).hexdigest()
    assert note["settings"]["code"].removesuffix("-dirty") == head
    assert (note["settings"]["method"], note["settings"]["seed"], note["settings"]["sensors"]) == ("leash", 3, "front")
    assert note["settings"]["moves"] == SMALL.moves and note["settings"]["how"] and note["settings"]["tools"]["torch"]
    body = note["settings"]["body"]
    assert body["rooms"] == json.loads(json.dumps(trainer.ROOMS)) and body["numbers"]["thrust_m_s2"] == 0.0053 and body["numbers"]["left_present"] is False
    assert told(whole("leash"), "brain")["settings"] == note["settings"]


@pytest.mark.parametrize("exams, kept", [
    ([(5.3, 0), (6.9, 1), (6.0, 2), (9.0, 3)], 2),
    ([(5.0, 2), (4.0, 0), (5.5, 2), (5.2, 1)], 3),
    ([(9.0, 5), (7.0, 3), (7.5, 3), (8.0, 4)], 3),
], ids=["a slow one loses to a better one with 1 hit", "2 hits is still fine", "nobody has 2 or fewer"])
def test_a_run_keeps_the_save_with_the_most_floor_of_those_with_at_most_2_hits(tmp_path, monkeypatch, exams, kept):
    class Learner:
        def __init__(self, seed, rules, room):
            self.meter, self.moves, self.saves = room["meter"], rules.trips * rules.trip, 0

        def lesson(self, *_):
            for _ in range(self.moves):
                self.meter.tick()
            self.saves += 1
            return 0.0

        def state(self):
            return self.saves

        def brain(self):
            return {"kind": "simple", "knobs": [float(self.saves)] * len(START)}

    def fly(who, env, _):
        floor, hits = exams[int(who.knobs[0]) - 1]
        first = env.homes[0]["level"] == 0
        return floor - 10 * hits * first, hits * first

    monkeypatch.setitem(trainer.METHODS, "pilot", (Learner, {}))
    monkeypatch.setattr(trainer, "fly", fly)
    trainer.race("pilot", 0, "front", tmp_path, SMALL._replace(moves=4 * 2_100, saves=4), True)
    note = told(tmp_path)
    assert [(save["earned"], save["hits"]) for save in note["saves"]] == [(pytest.approx(floor), hits) for floor, hits in exams]
    assert note["kept"] == kept and told(tmp_path, "brain")["knobs"][0] == kept


@pytest.mark.parametrize("where", ["practice", "picking"])
@pytest.mark.parametrize("seed", [2_000, 2_199, 9_999, 10_200, 13_000, 50_000, 59_999, 60_400])
def test_other_homes_are_refused_before_one_is_built(tmp_path, monkeypatch, where, seed):
    monkeypatch.setattr(trainer, "pool", lambda *_: pytest.fail("it built a home"))
    with pytest.raises(SystemExit, match=str(seed)):
        trainer.race("pilot", 0, "front", tmp_path, SMALL._replace(**{where: range(seed, seed + 1)}), True)


def test_she_never_practises_on_a_picking_home_or_picks_on_a_practice_one(tmp_path, monkeypatch):
    monkeypatch.setattr(trainer, "pool", lambda *_: pytest.fail("it built a home"))
    for swapped in ({"practice": SMALL.picking}, {"picking": SMALL.practice}):
        with pytest.raises(SystemExit, match="not for"):
            trainer.race("pilot", 0, "front", tmp_path, SMALL._replace(**swapped), True)


READY = {"practice": {"like_chip": True, "shake": True, "gaps": ("push", "sun", "bad")}, "picking": {"like_chip": True, "air": 0.05}}


def without(where, name, value=None):
    room = {key: worth for key, worth in READY[where].items() if key != name}
    return {**READY, where: room if value is None else {**room, name: value}}


@pytest.mark.parametrize("rooms, code, rules", [
    (without("practice", "like_chip"), "abc", trainer.Rules()), (without("picking", "like_chip"), "abc", trainer.Rules()),
    (without("practice", "like_chip", False), "abc", trainer.Rules()), (without("picking", "like_chip", False), "abc", trainer.Rules()),
    (without("practice", "gaps"), "abc", trainer.Rules()), *((without("practice", "gaps", two), "abc", trainer.Rules()) for two in (("sun", "bad"), ("push", "bad"), ("push", "sun"))),
    (READY, "abc-dirty", trainer.Rules()), (READY, "abc", SMALL),
], ids=["no chip", "no chip in picking", "chip off", "chip off in picking", "no gaps", "no push gap", "no sun gap", "no bad readings gap", "code not committed", "other rules"])
def test_a_race_run_refuses_to_start_but_a_trial_may(tmp_path, monkeypatch, rooms, code, rules):
    class Began(Exception):
        pass

    def houses(_):
        raise Began

    monkeypatch.setattr(trainer, "houses", houses)
    monkeypatch.setattr(trainer, "ROOMS", rooms)
    monkeypatch.setattr(trainer, "version", lambda: code)
    with pytest.raises(SystemExit, match="race run"):
        trainer.race("pilot", 0, "front", tmp_path, rules)
    with pytest.raises(Began):
        trainer.race("pilot", 0, "front", tmp_path, rules, True)
    monkeypatch.setattr(trainer, "ROOMS", READY)
    monkeypatch.setattr(trainer, "version", lambda: "abc")
    with pytest.raises(Began):
        trainer.race("pilot", 0, "front", tmp_path)


def test_she_practises_like_the_chip_with_everything_drawn_fresh_each_trip():
    env, trips = trainer.Practice(trainer.Meter(), trainer.Rules(), homes=[judge.home(10_000, 0)], **trainer.ROOMS["practice"]), []
    for seed in range(70_000, 70_006):
        env.reset(seed=seed)
        trips.append((env.physics.thrust, env.trouble.sees_m, env.chip.curve, env.chip.late_s, env.chip.half_cone, env.air_now[0], env.trouble.left_push * env.trouble.right_push))
    assert env.like_chip and env.trouble.broken == 0.01 and all(len(set(drawn)) == len(trips) for drawn in zip(*trips))


def test_the_command_starts_the_race_rules_or_a_short_trial_and_saves_outside_the_repo(monkeypatch, tmp_path):
    ran = []
    monkeypatch.setattr(trainer, "race", lambda *args: ran.append(args))
    trainer.main(["leash", "2", "both", "--out", str(tmp_path)])
    trainer.main(["leash", "2", "both", "--trial", "2"])
    assert ran[0] == ("leash", 2, "both", tmp_path, trainer.Rules(), False)
    assert ran[1][4:] == (trainer.TRIAL._replace(minutes=2.0), True) and ran[1][3].name == "trial-leash-2-both"
    assert HERE.parents[2] not in ran[1][3].parents


@pytest.mark.parametrize("sensors", trainer.SENSORS)
def test_a_picking_trip_is_the_trip_the_scoreboard_would_fly(tmp_path, sensors):
    body, home = judge.bodies((trainer.SENSORS[sensors],), tmp_path)[trainer.SENSORS[sensors]], judge.home(10_001, 9)
    env = trainer.Practice(trainer.Meter(), trainer.Rules(), homes=[home], body_path=body, **trainer.ROOMS["picking"])
    hits, scored = trainer.fly(trainer.Simple(), env, home["seed"])[1], judge.fly(trainer.Simple(), home, "as she is", body)
    assert (env.floor_seen(), hits) == (scored.floor, scored.hard) and env.meter.moves == 600


START = np.array([trainer.START[knob] for knob in trainer.KNOBS])


def made_up_search(gain, seed, crashes=False):
    """A whole race run's search on a made up score. The best answer is 3 sizes of push away and pays gain more than her start. Her luck on a trip is as big as in a real one.
    The trip's own luck is far bigger, so it has to cancel out. With crashes, every lesson starts from what the last one saved."""
    class Paper:
        def __init__(self, **_):
            pass

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(trainer, "Practice", Paper)
        begin = functools.partial(trainer.Search, seed, trainer.Rules(), {}, **trainer.METHODS["pilot"][1])
        search = begin()
        dice, size = np.random.default_rng([seed, 1]), np.where(START == 0, 0.03, 0.25 * START)
        away = abs(dice.normal(size=len(START))) * np.where(START == 0, 1, dice.choice((-1, 1), len(START)))
        best = START + 3 * size * away / np.linalg.norm(away)

        def worth(knobs):
            return gain * (1 - (((np.asarray(knobs) - best) / size) ** 2).sum() / 9)

        patch.setattr(trainer, "fly", lambda who, _, trip: (worth(who.knobs) + 30 * np.random.default_rng(trip).normal() + 3.3 * dice.normal(), 0))
        for number in range(79):
            if crashes:
                saved, search = json.loads(json.dumps(search.state())), begin()
                search.load(saved)
            search.lesson(number, 0)
    return worth(search.brain()["knobs"]), np.linalg.norm((search.brain()["knobs"] - START) / size)


@pytest.mark.parametrize("gain, share", [(0.5, 0.5), (5.0, 0.7)], ids=["hard to see", "easy to see"])
def test_the_search_finds_most_of_a_known_best_answer_through_the_luck(gain, share):
    assert min(made_up_search(gain, seed)[0] for seed in (1, 2)) > share * gain


def test_a_search_that_crashes_all_the_time_ends_up_in_the_same_place():
    assert made_up_search(5.0, 1, crashes=True) == made_up_search(5.0, 1)


def test_the_search_stays_near_her_start_when_no_knob_matters():
    assert max(made_up_search(0.0, seed)[1] for seed in (1, 2)) < 1.5


@pytest.mark.parametrize("method", METHODS)
def test_the_judge_flies_a_finished_brain(whole, method):
    who = judge.player(f"{HERE / 'trainer.py'}:{os.path.relpath(whole(method), trainer.RUNS)}")
    body = str(whole(method) / "body_front.json")
    trip = judge.fly(who, judge.home(10_000, 9), "as she is", body, 60)
    assert trip.floor > 0 and trip == judge.fly(who, judge.home(10_000, 9), "as she is", body, 60)


def test_the_saved_memory_brain_moves_like_the_network_that_learned():
    room = {"meter": trainer.Meter(), "homes": trainer.houses(SMALL)[0], "shake": True}
    learner, env = trainer.Net(5, SMALL, room, **trainer.METHODS["memory"][1]), trainer.Practice(rules=trainer.Rules(), **room)
    for weights in learner.model.policy.parameters():
        trainer.torch.nn.init.normal_(weights, std=0.2)
    who, (obs, _), state, moves = trainer.player(json.loads(json.dumps(learner.brain()))), env.reset(seed=77_777), None, []
    who.reset()
    for t in range(300):
        want, state = learner.model.predict(obs, state=state, episode_start=np.array([t == 0]), deterministic=True)
        moves.append(who.pick(who.observe(obs[-trainer.SAID - trainer.LOOK:-trainer.SAID])))
        assert moves[-1] == want
        obs, *_ = env.step(int(np.random.default_rng(t).integers(5)))
    assert len(set(moves)) > 1
