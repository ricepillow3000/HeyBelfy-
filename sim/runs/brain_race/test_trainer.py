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

SMALL = trainer.Rules(moves=85_000, minutes=60, saves=2, trips=32, practice=range(10_000, 10_002), picking=range(60_000, 60_001))
METHODS = ("pilot", "leash", "memory")


class Crash(Exception):
    pass


@pytest.fixture
def steps(monkeypatch):
    """Counts every step really flown, and can crash the run at one of them."""
    seen, real = {"flown": 0, "crash_at": None}, FastEnv.step

    def step(env, move):
        if seen["flown"] == seen["crash_at"]:
            raise Crash
        seen["flown"] += 1
        return real(env, move)

    monkeypatch.setattr(FastEnv, "step", step)
    return seen


@pytest.fixture(scope="module")
def whole(tmp_path_factory):
    """One run of each method that nothing stopped."""
    made = {}

    def run(method):
        if method not in made:
            made[method] = tmp_path_factory.mktemp(method)
            trainer.race(method, 3, "front", made[method], SMALL, True)
        return made[method]

    return run


def told(folder):
    return json.loads((folder / "run.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("method", METHODS)
def test_every_flight_counts_and_no_run_flies_more_than_its_moves(tmp_path, steps, method):
    trainer.race(method, 1, "both", tmp_path, SMALL, True)
    assert 0.8 * SMALL.moves < steps["flown"] <= SMALL.moves
    assert told(tmp_path)["moves"] == steps["flown"] and len(told(tmp_path)["saves"]) == SMALL.saves


@pytest.mark.parametrize("method", METHODS)
def test_a_run_stops_at_its_last_minute_with_a_brain_that_was_picked_in_time(tmp_path, monkeypatch, steps, method):
    steps["crash_at"] = 70_000
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 100)
    trainer.race(method, 1, "front", tmp_path, SMALL._replace(moves=10_000_000, minutes=10), True)
    assert 0.6 * 60_000 < steps["flown"] <= 60_001
    assert told(tmp_path)["minutes"] <= 10.1 and told(tmp_path)["saves"] and (tmp_path / "brain.json").exists()


def test_when_the_pc_suddenly_crawls_the_run_still_stops_and_keeps_the_brain_it_had(tmp_path, monkeypatch, steps):
    monkeypatch.setattr(trainer, "clock", lambda: steps["flown"] / 100 + 10 * max(steps["flown"] - 41_000, 0))
    trainer.race("pilot", 1, "front", tmp_path, SMALL._replace(minutes=20), True)
    assert 41_000 < steps["flown"] <= 41_080 and len(told(tmp_path)["saves"]) == 1 and (tmp_path / "brain.json").exists()


@pytest.mark.parametrize("crash_at, saved", [(39_000, 38_400), (45_000, 39_600)], ids=["while picking", "while learning"])
@pytest.mark.parametrize("method", METHODS)
def test_after_a_crash_the_same_command_flies_only_the_rest_and_ends_with_the_same_brain(tmp_path, whole, steps, method, crash_at, saved):
    clean = whole(method)
    steps.update(flown=0, crash_at=crash_at)
    with pytest.raises(Crash):
        trainer.race(method, 3, "front", tmp_path, SMALL, True)
    steps.update(flown=0, crash_at=None)
    trainer.race(method, 3, "front", tmp_path, SMALL, True)
    assert (tmp_path / "brain.json").read_bytes() == (clean / "brain.json").read_bytes()
    assert told(tmp_path)["saves"] == told(clean)["saves"] and steps["flown"] == 2 * (2 * 19_200 + 1_200) - saved


def test_a_finished_run_flies_nothing_more(whole, steps):
    before = (whole("pilot") / "brain.json").read_bytes()
    steps["flown"] = 0
    trainer.race("pilot", 3, "front", whole("pilot"), SMALL, True)
    assert steps["flown"] == 0 and (whole("pilot") / "brain.json").read_bytes() == before


def test_a_run_never_carries_on_with_other_settings(whole):
    with pytest.raises(SystemExit, match="other settings"):
        trainer.race("pilot", 4, "front", whole("pilot"), SMALL, True)


@pytest.mark.parametrize("method", METHODS)
def test_the_settings_the_code_and_the_fingerprint_lie_beside_the_brain(whole, method):
    note, head = told(whole(method)), subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
    assert note["brain_sha256"] == hashlib.sha256((whole(method) / "brain.json").read_bytes()).hexdigest()
    assert note["settings"]["code"].removesuffix("-dirty") == head
    assert (note["settings"]["method"], note["settings"]["seed"], note["settings"]["sensors"]) == (method, 3, "front")
    assert note["settings"]["moves"] == SMALL.moves and note["settings"]["how"] and note["settings"]["tools"]["torch"]
    body = note["settings"]["body"]
    assert body["rooms"] == json.loads(json.dumps(trainer.ROOMS)) and body["numbers"]["thrust_m_s2"] == 0.0053 and body["numbers"]["left_present"] is False
    assert json.loads((whole(method) / "brain.json").read_text(encoding="utf-8"))["settings"] == note["settings"]


def test_the_kept_save_has_the_fewest_hits_and_then_the_most_floor():
    saves = [{"hits": 2, "floor": 9.0}, {"hits": 1, "floor": 5.0}, {"hits": 1, "floor": 6.0}, {"hits": 3, "floor": 12.0}]
    assert min(saves, key=trainer.rank) == saves[2]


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


def test_she_practises_and_is_picked_like_the_chip_with_everything_drawn_fresh_each_trip(tmp_path):
    env = trainer.Practice(trainer.Meter(), homes=[judge.home(10_000, 0)], **trainer.ROOMS["practice"])
    trips = []
    for seed in range(70_000, 70_006):
        env.reset(seed=seed)
        trips.append((env.physics.thrust, env.trouble.sees_m, env.chip.curve, env.chip.late_s, env.air_now[0], env.trouble.left_push * env.trouble.right_push))
    assert env.like_chip and env.trouble.broken == 0.01 and all(len(set(drawn)) == len(trips) for drawn in zip(*trips))
    assert trainer.Practice(trainer.Meter(), homes=env.homes, **trainer.ROOMS["picking"]).like_chip


def test_the_command_starts_the_race_rules_or_a_short_trial(monkeypatch, tmp_path):
    ran = []
    monkeypatch.setattr(trainer, "race", lambda *args: ran.append(args))
    trainer.main(["leash", "2", "both", "--out", str(tmp_path)])
    trainer.main(["leash", "2", "both", "--trial", "2"])
    assert ran[0] == ("leash", 2, "both", tmp_path, trainer.Rules(), False)
    assert ran[1][4:] == (trainer.TRIAL._replace(minutes=2.0), True) and ran[1][3].name == "trial-leash-2-both"


@pytest.mark.parametrize("sensors", trainer.SENSORS)
def test_on_the_old_body_a_picking_trip_is_the_trip_the_scoreboard_would_fly(tmp_path, sensors):
    body, home = judge.bodies((trainer.SENSORS[sensors],), tmp_path)[trainer.SENSORS[sensors]], judge.home(10_001, 9)
    env = trainer.Practice(trainer.Meter(), homes=[home], body_path=body, **{**trainer.ROOMS["picking"], "like_chip": False})
    ours, scored = trainer.fly(trainer.Simple(), env, home["seed"]), judge.fly(trainer.Simple(), home, "as she is", body)
    assert ours[1:] == (scored.floor, scored.hard) and env.meter.moves == trainer.TRIP


@pytest.mark.parametrize("method", METHODS)
def test_the_judge_flies_a_finished_brain(whole, method):
    who = judge.player(f"{HERE / 'trainer.py'}:{os.path.relpath(whole(method), HERE)}")
    body = str(whole(method) / "body_front.json")
    trip = judge.fly(who, judge.home(10_000, 9), "as she is", body, 60)
    assert trip.floor > 0 and trip == judge.fly(who, judge.home(10_000, 9), "as she is", body, 60)


def test_the_saved_memory_brain_moves_like_the_network_that_learned():
    env = trainer.Practice(trainer.Meter(), homes=trainer.houses(SMALL)[0], shake=True)
    learner = trainer.Net(5, {"meter": env.meter, "homes": env.homes, "shake": True}, **trainer.METHODS["memory"][1])
    who, (obs, _), state, moves = trainer.player(json.loads(json.dumps(learner.brain(0)))), env.reset(seed=77_777), None, []
    who.reset()
    for t in range(300):
        want, state = learner.model.predict(obs, state=state, episode_start=np.array([t == 0]), deterministic=True)
        moves.append(who.pick(who.observe(obs[-trainer.SAID - trainer.LOOK:-trainer.SAID])))
        assert moves[-1] == want
        obs, *_ = env.step(int(np.random.default_rng(t).integers(5)))
    assert len(set(moves)) > 1


def test_the_real_command_loads_by_itself():
    said = subprocess.run([sys.executable, str(HERE / "trainer.py"), "--help"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert said.returncode == 0 and "carries on after a crash" in said.stdout
