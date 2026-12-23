import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from compare import LIMITS, load, main, summarize, twin


def status(t, front, left, power, escaping=False, ok=(1, 1), rtt=10):
    body = {"mode": "manual", "forward_mm": front, "angled_mm": left, "tof_ok": list(ok), "battery_v": 3.9,
            "power_left": power, "power_right": power, "escaping": escaping, "rssi": -60, "uptime_s": 1}
    return {"t": t, "path": "/status", "query": {}, "status_code": 200, "body": json.dumps(body), "rtt_ms": rtt}


def cmd(t, go, code=200, rtt=10):
    return {"t": t, "path": "/cmd", "query": {"go": go}, "status_code": code, "body": "ok" if code else "", "rtt_ms": rtt}


REAL = [
    status(0.0, 2000, 1500, 0.5, rtt=10),
    cmd(0.1, "forward", rtt=20),
    status(0.3, 800, 1500, 0.5, rtt=30),
    cmd(0.4, "stop", rtt=40),
    status(0.6, 400, 1400, 0.3, escaping=True, rtt=50),
    cmd(0.7, "forward", code=0, rtt=1000),
    status(0.9, 1000, 1000, -0.2, rtt=60),
]

SIM = [
    status(0.0, 9999, 0, 0.0, ok=(1, 0), rtt=5),
    cmd(0.3, "left", rtt=5),
    cmd(0.6, "stop", rtt=5),
    status(0.9, 3000, 0, 0.0, ok=(1, 0), rtt=5),
]


def test_the_real_log_gives_the_numbers_worked_out_by_hand():
    s = summarize(REAL)
    assert s["requests"] == 7
    assert s["lost"] == 1
    assert s["lost_share"] == pytest.approx(1 / 7)
    assert s["rtt_median_ms"] == pytest.approx(35)
    assert s["rtt_max_ms"] == pytest.approx(60)
    assert s["front_mean_m"] == pytest.approx(1.05)
    assert s["front_spread_m"] == pytest.approx(0.34750 ** 0.5)
    assert s["left_mean_m"] == pytest.approx(1.35)
    assert s["left_spread_m"] == pytest.approx(0.0425 ** 0.5)
    assert s["reflex_share"] == pytest.approx(0.25)
    assert s["reflex_starts"] == 1
    assert s["commands"] == {"forward": 2, "stop": 1}
    assert s["coasting_share"] == pytest.approx(1 / 3)
    assert s["walls_close"] == 1
    assert s["slow_after_wall_s"] == pytest.approx(0.3)


def test_the_sim_log_skips_open_air_and_dead_sensors_and_has_no_wall_to_slow_for():
    s = summarize(SIM)
    assert (s["requests"], s["lost"], s["lost_share"]) == (4, 0, 0)
    assert s["rtt_median_ms"] == pytest.approx(5)
    assert (s["front_mean_m"], s["front_spread_m"]) == (pytest.approx(3.0), pytest.approx(0))
    assert s["left_mean_m"] is None and s["left_spread_m"] is None
    assert (s["reflex_share"], s["reflex_starts"]) == (0, 0)
    assert s["commands"] == {"left": 1, "stop": 1}
    assert s["coasting_share"] == pytest.approx(0.5)
    assert s["walls_close"] == 0 and s["slow_after_wall_s"] is None


def test_main_prints_both_flights_side_by_side_and_saves_a_picture(tmp_path, capsys):
    pytest.importorskip("matplotlib")
    paths = []
    for name, records in (("real", REAL), ("sim", SIM)):
        p = tmp_path / f"{name}.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
        paths.append(str(p))
    png = tmp_path / "compare.png"

    main([*paths, "--png", str(png)])

    out = capsys.readouterr().out
    assert "real" in out and "sim" in out
    lost_row = next(line for line in out.splitlines() if line.startswith("lost requests"))
    assert lost_row.split()[-2:] == ["1", "0"]
    stop_row = next(line for line in out.splitlines() if line.startswith("sent stop"))
    assert stop_row.split()[-2:] == ["1", "1"]
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_a_half_written_line_and_a_garbled_status_are_counted_as_bad_lines(tmp_path, capsys):
    pytest.importorskip("matplotlib")
    garbled = {**status(1.0, 500, 500, 0.5), "body": "<html>oops"}
    real = tmp_path / "real.jsonl"
    real.write_text("".join(json.dumps(r) + "\n" for r in [*REAL, garbled]) + json.dumps(REAL[0])[:20], encoding="utf-8")
    sim = tmp_path / "sim.jsonl"
    sim.write_text("".join(json.dumps(r) + "\n" for r in SIM), encoding="utf-8")

    main([str(real), str(sim), "--png", str(tmp_path / "compare.png")])

    rows = {line[:26].strip(): line[26:].split() for line in capsys.readouterr().out.splitlines()}
    assert rows["bad lines"] == ["2", "0"]
    assert rows["requests"] == ["8", "4"]
    assert rows["front distance mean m"] == ["1.05", "3.00"]


def written(tmp_path, name, lines):
    p = tmp_path / f"{name}.jsonl"
    p.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    return summarize(*load(p))


def test_a_slow_status_written_after_later_requests_gives_the_same_numbers(tmp_path):
    in_order = written(tmp_path, "in_order", [json.dumps(r) for r in REAL])
    late = written(tmp_path, "late", [json.dumps(r) for r in [*REAL[:2], *REAL[3:], REAL[2]]])
    assert late == in_order


def test_json_lines_missing_the_fields_we_read_are_bad_lines_not_a_crash(tmp_path):
    clean = written(tmp_path, "clean", [json.dumps(r) for r in REAL])
    junk = ["[1, 2]", '"hi"', "5", json.dumps({"t": 1.0}), json.dumps({k: v for k, v in REAL[0].items() if k != "t"})]
    messy = written(tmp_path, "messy", [*junk, *(json.dumps(r) for r in REAL)])
    assert messy == {**clean, "bad_lines": 5}


def look(t, mode, rtt=10, **extra):
    body = {"mode": mode, "forward_mm": 1500, "angled_mm": 9999, "tof_ok": [1, 0], "battery_v": 0.0, "power_left": 0.0,
            "power_right": 0.0, "escaping": False, "rssi": -50, "uptime_s": 1, **extra}
    return {"t": t, "path": "/status", "query": {}, "status_code": 200, "body": json.dumps(body), "rtt_ms": rtt}


def said(t, go, code=200, body="ok", rtt=10):
    return {"t": t, "path": "/cmd", "query": {"go": go}, "status_code": code, "body": body if code else "", "rtt_ms": rtt}


def flight(start=10.0, hello_at=1.0, hello_code=200, fly_answer=(400, "unknown go"), rtt=10, **extra):
    hello = hello_at if hello_code else None
    records = [look(start + k / 10, "hello" if hello is not None and hello <= k / 10 < hello + 2 else "idle", rtt, **extra)
               for k in range(50)]
    return [*records, said(start + hello_at - 0.05, "hello", hello_code, rtt=rtt), said(start + 4.0, "fly", *fly_answer, rtt=rtt)]


def passes(result):
    return {key: check(result[key]) for _, key, _, _, check in LIMITS}


def test_two_flights_with_the_same_answers_modes_and_timing_pass_every_limit():
    result = twin(flight(), flight(start=3.0, rtt=60))
    assert (result["same_sent"], result["same_answers"], result["same_fields"], result["same_mode"]) == (1, 1, 1, 1)
    assert result["changes_matched"] == 1 and result["rtt_gap_ms"] == 50 and result["worst_lost_share"] == 0
    assert all(passes(result).values())


def test_a_mode_change_half_a_second_late_fails_the_timing_limit():
    result = twin(flight(), flight(hello_at=1.5))
    assert result["changes_matched"] == 0 and not passes(result)["changes_matched"]


def test_a_different_answer_or_status_field_fails_its_limit():
    result = twin(flight(), flight(fly_answer=(200, "ok")))
    assert result["same_answers"] == 0.5 and not passes(result)["same_answers"]
    result = twin(flight(), flight(wings=2))
    assert result["same_fields"] == 0 and not passes(result)["same_fields"]


def test_a_command_lost_on_the_way_leaves_out_everything_until_0_3_s_after_the_next_one_both_got():
    lost = flight(hello_code=0)
    result = twin(flight(), lost)
    assert result["same_answers"] == 1 and result["same_mode"] == 1 and result["changes_matched"] == 1
    assert result["worst_lost_share"] == pytest.approx(1 / 52)
    assert result["paired_looks"] == 17


def test_a_lost_command_sent_again_moves_her_mode_change_but_still_passes():
    got = sorted([*flight(), said(11.15, "hello")], key=lambda r: r["t"])
    lost = [r for r in flight(hello_at=1.2) if r["path"] == "/status"]
    lost += [said(10.95, "hello", 0), said(11.15, "hello"), said(14.0, "fly", 400, "unknown go")]
    result = twin(got, sorted(lost, key=lambda r: r["t"]))
    assert result["changes_matched"] == 1 and all(passes(result).values())


def test_twins_that_see_different_rooms_fail_the_room_limits():
    near = flight(forward_mm=300, escaping=True)
    result = twin(flight(), near)
    assert result["front_gap_m"] == pytest.approx(1.2)
    assert (result["reflex_share_gap"], result["reflex_starts_gap"]) == (1, 1)
    room = ("front_gap_m", "reflex_share_gap", "reflex_starts_gap")
    assert [passes(result)[key] for key in room] == [False] * 3


def test_twins_a_little_apart_in_the_same_room_pass_the_room_limits():
    result = twin(flight(), flight(forward_mm=1540))
    assert result["front_gap_m"] == pytest.approx(0.04) and passes(result)["front_gap_m"]
    assert (result["reflex_share_gap"], result["reflex_starts_gap"]) == (0, 0)


def test_a_slow_round_trip_fails_the_timing_limit():
    result = twin(flight(), flight(rtt=200))
    assert result["rtt_gap_ms"] == 190 and not passes(result)["rtt_gap_ms"]


def test_main_prints_the_twin_check_against_the_limits(tmp_path, capsys):
    pytest.importorskip("matplotlib")
    paths = []
    for name, records in (("pretend", flight()), ("firmware", flight(hello_at=1.5))):
        p = tmp_path / f"{name}.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
        paths.append(str(p))
    main([*paths, "--png", str(tmp_path / "compare.png")])
    out = capsys.readouterr().out
    labels = [label for label, *_ in LIMITS]
    verdicts = {label: line.split()[-1] for line in out.splitlines() for label in labels if line.startswith(label + " ")}
    assert (verdicts.pop("mode changes in both within 0.3 s"), verdicts.pop("same mode")) == ("NO", "NO")
    assert len(verdicts) == len(labels) - 2 and set(verdicts.values()) == {"yes"}


def test_no_status_pairs_to_compare_is_a_fail_not_a_pass():
    only_commands = [r for r in flight() if r["path"] != "/status"]
    result = twin(flight(), only_commands)
    assert (result["same_fields"], result["same_mode"], result["paired_looks"]) == (None, None, 0)
