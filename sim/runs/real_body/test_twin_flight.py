import itertools
import json
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
LAPTOP = HERE.parents[2] / "hardware" / "prototype-1" / "laptop"
sys.path[:0] = [str(HERE), str(LAPTOP)]

import belfy_remote

import twin_flight
from twin_flight import HOLD_EVERY, SECONDS, TRIP, fly, held, main
from twin_room import FRONT_MM, SIGNAL_FAIL, VALID, Room

INO = (HERE.parents[2] / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino").read_text(encoding="utf-8")
KEYS = ("forward", "back", "left", "right")


def ino(name):
    return int(re.search(rf"const \w+ {name} = (\d+);", INO)[1])


def test_the_gaps_between_held_keys_are_0_2_s_or_1_5_s_or_more_far_from_her_half_second_timeout():
    keys = sorted(at for at, go in TRIP if go in KEYS)
    gaps = [later - at for at, later in itertools.pairwise(keys)]
    between = [round(gap, 2) for gap in gaps if gap > HOLD_EVERY + 1e-6]
    assert between == [0.2, 1.5, 0.2, 10.4]
    assert all(abs(gap - ino("QUIET_MS") / 1000) >= 0.3 - 1e-6 for gap in gaps)


def test_the_room_drops_her_front_reading_under_the_ino_reflex_line_three_times():
    front = [mm for _, mm in FRONT_MM]
    assert front[0] > ino("SLOW_MM") and sum(mm < ino("STOP_MM") for mm in front) == 3
    assert all(0 < at < SECONDS for at, _ in FRONT_MM[1:])


def test_the_room_stands_still_until_she_hears_her_first_request_then_follows_its_script():
    now = [7000]
    room = Room(lambda: now[0])
    now[0] += 13_100
    assert room.reading(0) == (FRONT_MM[0][1], VALID)
    room.heard()
    now[0] += 13_100
    room.heard()
    assert room.reading(0) == (300, VALID) and room.reading(1) == (0, SIGNAL_FAIL)


def test_a_held_key_is_sent_every_0_15_s_like_belfy_remote():
    sends = held("left", 7.5, 8.0)
    assert [go for _, go in sends] == ["left"] * 4
    assert [at for at, _ in sends] == pytest.approx([7.5, 7.65, 7.8, 7.95])


def test_the_trip_uses_every_command_her_laptop_code_sends_and_ends_in_time():
    gos = {go for _, go in TRIP}
    assert {"hello", "wander", "stop", "forward", "back", "left", "right"} <= gos
    assert all(0 < at < SECONDS for at, _ in TRIP)


def test_it_flies_through_the_laptops_own_belfy_class(monkeypatch):
    sent, asked = [], []

    class Recorder(belfy_remote.Belfy):
        def send(self, **cmd):
            sent.append(cmd)

        def status(self):
            asked.append(self.base)

    assert twin_flight.Belfy is belfy_remote.Belfy
    monkeypatch.setattr(twin_flight, "Belfy", Recorder)
    fly("127.0.0.1:9", [(0.05, "hello"), (0.15, "stop")], 0.2, 0.1)
    assert sent == [{"go": "hello"}, {"go": "stop"}]
    assert asked == ["http://127.0.0.1:9"] * 3


def test_it_wont_fly_a_body_whose_flap_motors_are_fitted(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw["flap_motors_present"]["value"] = True
    path = tmp_path / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(SystemExit, match="flap motors"):
        main(["--ip", "127.0.0.1:9", "--body", str(path)])
