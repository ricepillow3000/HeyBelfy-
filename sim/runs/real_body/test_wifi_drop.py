import itertools
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]

import pretend_pico
from wasm_pico import Firmware, build
from wifi_drop import Link, flight, tick_gos

BODY = HERE / "proof" / "wifi" / "body_36in.json"
MESS = pretend_pico.settings(BODY)
SENT = range(0, 30_000, 50)


@pytest.fixture(scope="module")
def wasm(tmp_path_factory):
    return build(tmp_path_factory.mktemp("wifi_drop"))


def flown(trouble, start=10_000, seed=5000):
    link = Link(seed, trouble, MESS)
    waits = []
    for ms in SENT:
        if ms == start:
            link.begin(ms)
        waits.append(link.send(ms))
    return link, waits


def test_a_silence_loses_every_message_inside_it_and_changes_nothing_outside_it():
    _, calm = flown("none")
    _, silent = flown("silent 3 s")
    inside = [k for k, ms in enumerate(SENT) if 10_000 <= ms < 13_000]
    assert all(silent[k] is None for k in inside)
    assert [w for k, w in enumerate(silent) if k not in inside] == [w for k, w in enumerate(calm) if k not in inside]
    assert calm.count(None) and set(calm) == {None, round(MESS["wifi_delay_ms"] / 2)}


def test_delay_holds_back_by_half_a_second_and_jitter_by_50_to_500_ms_only_while_troubled():
    link, held = flown("delay 500 ms")
    assert {w for ms, w in zip(SENT, held) if link.troubled(ms)} <= {500, None}
    link, shaky = flown("jitter 50-500 ms")
    inside = [w for ms, w in zip(SENT, shaky) if link.troubled(ms) and w is not None]
    assert min(inside) >= 50 and max(inside) <= 500 and len(set(inside)) > 50


def test_loss_bursts_start_when_trouble_starts_and_last_0_3_to_1_s_with_0_5_to_2_s_between():
    link, waits = flown("loss bursts")
    assert link.bursts[0][0] == 10_000 and all(300 <= b - a <= 1000 for a, b in link.bursts)
    assert all(500 <= c - b <= 2000 for (_, b), (c, _) in itertools.pairwise(link.bursts))
    assert all(w is None for ms, w in zip(SENT, waits) if any(a <= ms < b for a, b in link.bursts) and link.troubled(ms))


def test_her_board_going_off_the_network_lands_her_real_code_within_half_a_second_even_while_she_wanders(wasm):
    real = Firmware(wasm, (1,))
    try:
        real.ask("/cmd", {"go": "wander"})
        real.until(real.woke + 1000)
        assert json.loads(real.ask("/status", {})["body"])["mode"] == "wander"
        real.wifi(False)
        real.until(real.woke + 1520)
        assert json.loads(real.ask("/status", {})["body"])["mode"] == "idle"
        real.wifi(True)
        real.ask("/cmd", {"go": "wander"})
        real.until(real.woke + 2000)
        assert json.loads(real.ask("/status", {})["body"])["mode"] == "wander"
    finally:
        real.close()


def test_every_flight_of_one_seed_is_the_same_until_trouble_starts_so_seeds_compare_fairly(wasm):
    calm, calm_before, _ = flight(wasm, BODY, "one sensor", "held forward", "none", 5000)
    silent, silent_before, log = flight(wasm, BODY, "one sensor", "held forward", "silent 10 s", 5000)
    assert calm["start_s"] == silent["start_s"] < 40 and calm_before == silent_before and len(calm_before) > 100
    quiet = [r for r in log if silent["start_s"] <= r["t"] < silent["start_s"] + 10]
    assert quiet and all(r["status_code"] == 0 for r in quiet)


def test_a_stop_lost_in_a_stall_still_lands_her_once_the_link_comes_back(wasm):
    row, _, log = flight(wasm, BODY, "one sensor", "wander then stop", "silent 3 s", 5000)
    assert row["back"] == "idle"
    stops = [r for r in log if r["query"].get("go") == "stop"]
    assert stops[0]["status_code"] == 0 and any(r["status_code"] == 200 for r in stops)


def test_held_keys_still_go_every_tick_and_stop_repeats_only_until_another_command():
    assert tick_gos({"w", "a"}, "stop") == ["left", "forward"]
    assert tick_gos(set(), "stop") == ["stop"]
    assert tick_gos(set(), "wander") == tick_gos(set(), "hello") == tick_gos(set(), "forward") == tick_gos(set(), None) == []
