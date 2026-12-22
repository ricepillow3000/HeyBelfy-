import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
LAPTOP = HERE.parents[2] / "hardware" / "prototype-1" / "laptop"
sys.path[:0] = [str(HERE), str(LAPTOP)]

import belfy_remote
import twin_flight
from twin_flight import SECONDS, TRIP, fly, held, main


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
