import functools
import json
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "real_body")]

import judge_real as J
import record_nose


def side(first_seed, spots, **changes):
    return [J.pretend(spot, first_seed + k, **changes) for k, spot in enumerate(spots)]


@pytest.fixture(scope="module")
def simulator():
    return side(1000, J.SPOTS)


@pytest.fixture(scope="module")
def luck():
    dice = np.random.default_rng(6)
    return [J.judge(*map(list, dice.normal(size=(2, 10, 10, len(J.CLUES)))), flips=39) for _ in range(60)]


def judged(real, sim):
    return J.judge([J.clues(*r) for r in real], [J.clues(*s) for s in sim])


def edited(recording, change):
    notes, lines = recording
    return notes, [{**line, **change(k, line)} for k, line in enumerate(lines)]


def with_mm(line, mm):
    return {"body": json.dumps({**json.loads(line["body"]), "forward_mm": int(mm)})} if line["status_code"] else {}


def test_the_same_simulator_twice_looks_the_same(simulator):
    found = judged(side(2000, J.SPOTS), simulator)
    low, high = found["range"]
    assert low <= 0.5 <= high and 0.4 < found["right"] < 0.6
    assert found["verdict"] != J.CAN_TELL and found["giveaways"] == []


@pytest.mark.parametrize(("change", "words"), [
    ({"sensor_noise_m": 0.03}, "real readings jump around more"),
    ({"wifi_delay_ms": 100}, "real answers take longer"),
    ({"beam_deg": 27.0}, "real readings land closer than the tape measure says"),
    ({"sensor_dropout": 0.10}, "real readings see nothing more often"),
])
def test_it_finds_each_known_change_and_names_it(simulator, change, words):
    found = judged(side(3000, J.SPOTS, **change), simulator)
    assert found["verdict"] == J.CAN_TELL and found["right"] > 0.6
    assert words in [g["words"] for g in found["giveaways"]]


def test_planted_repeats_and_uneven_timing_are_named(simulator):
    real, dice = side(4000, J.SPOTS), np.random.default_rng(4)
    held = {}

    def repeat(k, line):
        if k % 3 == 0 and line["status_code"]:
            held["mm"] = json.loads(line["body"])["forward_mm"]
        return with_mm(line, held.get("mm", 0))
    assert "real readings repeat" in [g["words"] for g in judged([edited(r, repeat) for r in real], simulator)["giveaways"]]
    uneven = [edited(r, lambda k, line: {"rtt_ms": line["rtt_ms"] + dice.normal(0, 5)}) for r in real]
    assert "the simulator's timing is too even" in [g["words"] for g in judged(uneven, simulator)["giveaways"]]


def test_the_file_the_clock_and_the_length_are_not_clues(simulator):
    real = side(2000, J.SPOTS)
    plain = judged(real, simulator)
    moved = [({**notes, "kind": "real", "started": "another day", "spot": "another room"},
              [{**line, "t": line["t"] + 86400, "body": line["body"].replace('"rssi":-50', '"rssi":-71').replace('"uptime_s":', '"uptime_s":9')} for line in lines + lines[:200]])
             for notes, lines in real]
    assert judged(moved, simulator) == plain


def test_a_mark_only_one_recording_has_does_not_help():
    dice = np.random.default_rng(5)
    scores = []
    for _ in range(40):
        marks = dice.normal(size=(2, 8, 1, 1)) + dice.normal(0, 0.01, (2, 8, 10, 1))
        real, sim = (np.concatenate([m, np.full((8, 10, len(J.CLUES) - 1), np.nan)], axis=2) for m in marks)
        scores.append(J.judge(list(real), list(sim), flips=1)["right"])
    assert np.mean(scores) < 0.55


def test_luck_rarely_fools_it_and_the_range_is_wide_enough(luck):
    assert sum(f["verdict"] == J.CAN_TELL for f in luck) <= 8
    assert sum(f["range"][0] <= 0.5 <= f["range"][1] for f in luck) >= 52


def test_it_says_cant_tell_only_when_the_top_of_the_range_is_60_or_lower(luck):
    tops = {verdict: [f["range"][1] for f in luck if f["verdict"] == verdict] for verdict in (J.CANT_TELL, J.NOT_ENOUGH)}
    assert max(tops[J.CANT_TELL]) <= 0.60 < min(tops[J.NOT_ENOUGH])
    assert max(tops[J.CANT_TELL]) > 0.58 and min(tops[J.NOT_ENOUGH]) < 0.62


def test_too_few_recordings_is_not_enough_data(simulator):
    few = side(6000, J.SPOTS[:4], sensor_noise_m=0.05)
    assert judged(few, simulator[:4])["verdict"] == J.NOT_ENOUGH


def test_pretend_files_are_called_practice(simulator, tmp_path, capsys):
    for k, (notes, lines) in enumerate(side(2000, J.SPOTS)):
        record_nose.save(tmp_path / f"pretend_{k}.jsonl", notes, lines)
    J.main([str(tmp_path / "pretend_*.jsonl")])
    said = capsys.readouterr().out
    assert "PRACTICE" in said and "10 recordings, 100 clips" in said and "50% means it can't tell" in said


@pytest.mark.parametrize("kinds", [("real", "pretend"), ("pretend", "real"), ("real", "real")])
def test_one_pretend_file_is_enough_to_call_it_practice(simulator, tmp_path, capsys, kinds):
    for k, kind in enumerate(kinds):
        notes, lines = simulator[k]
        record_nose.save(tmp_path / f"{k}.jsonl", {**notes, "kind": kind}, lines)
    J.main([str(tmp_path / "*.jsonl")])
    assert ("PRACTICE" in capsys.readouterr().out) == ("pretend" in kinds)


def test_the_simulator_copies_have_the_same_wall_and_box(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(J, "pretend", functools.partial(J.pretend, beam_deg=27.0))
    for k, (notes, lines) in enumerate(side(2000, J.SPOTS)):
        record_nose.save(tmp_path / f"pretend_{k}.jsonl", notes, lines)
    J.main([str(tmp_path / "pretend_*.jsonl")])
    said = capsys.readouterr().out
    assert "10 recordings, 100 clips" in said and "Gave it away" not in said


@pytest.mark.parametrize("odd", ["null", "[]", "{}", "hello", '{"forward_mm":812,"tof_ok":null}', '{"forward_mm":null,"tof_ok":[1,0]}'])
def test_an_odd_answer_counts_as_a_lost_one(simulator, odd):
    strange, lost = (edited(simulator[0], lambda k, line, change=change: change if k % 10 == 0 else {}) for change in ({"body": odd}, {"status_code": 0, "body": ""}))
    np.testing.assert_array_equal(J.clues(*strange), J.clues(*lost))


def test_no_recordings_yet_is_said_in_plain_words(tmp_path):
    with pytest.raises(SystemExit, match="no recordings"):
        J.main([str(tmp_path / "real_*.jsonl")])


def test_a_recording_too_short_for_one_clip_is_refused(simulator, tmp_path):
    notes, lines = simulator[0]
    record_nose.save(tmp_path / "pretend_short.jsonl", notes, lines[:50])
    with pytest.raises(SystemExit, match="pretend_short"):
        J.main([str(tmp_path / "pretend_short.jsonl")])


def test_a_dead_nose_counts_as_broken_like_her_brain_takes_it(simulator):
    notes, lines = edited(simulator[0], lambda k, line: {"body": line["body"].replace('"tof_ok":[1,0]', '"tof_ok":[0,0]')})
    assert (J.clues(notes, lines)[:, list(J.CLUES).index("broken")] == 1).all()
