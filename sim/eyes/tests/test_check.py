import builtins
import gc
import math
import os
import socket
import sys
import weakref
from pathlib import Path
from typing import ClassVar

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import check

PERSON, RIGHT, LEFT, EMPTY = check.SPOTS[1], check.SPOTS[3], check.SPOTS[4], check.SPOTS[5]


def seen(degrees, meters):
    radians = math.radians(degrees)
    return ("happy", "facing", math.sin(radians), math.cos(radians), meters)


GONE = ("no_face", "gone", 0.0, 0.0, 0.0)


def test_the_spots_match_the_tape_marks():
    assert [spot[1] for spot in check.SPOTS[:3]] == [1.0, 2.0, 3.0]
    assert [spot[2] for spot in check.SPOTS[:3]] == [0.0, 0.0, 0.0]
    assert RIGHT[2] == pytest.approx(14.0, abs=0.05)
    assert LEFT[2] == -RIGHT[2]
    assert EMPTY[2] is None
    assert "your right" in RIGHT[0] and "your left" in LEFT[0]


def test_a_person_spot_gives_the_middle_miss_and_counts_gone_frames():
    readings = [seen(17, 2.5), seen(0, 2.0), seen(-4, 2.2), GONE]
    got = check.score(PERSON, readings)
    assert got["frames"] == 4
    assert got["gone"] == 1
    assert got["distance_error"] == pytest.approx(0.2)
    assert got["bearing_error"] == pytest.approx(4.0)
    assert got["false_faces"] is None


def test_too_close_gives_a_negative_distance_miss():
    assert check.score(PERSON, [seen(0, 1.5)])["distance_error"] == pytest.approx(-0.5)


def test_the_bearing_miss_is_the_middle_of_the_absolute_misses():
    readings = [seen(3, 2.0), seen(0, 2.0), seen(-4, 2.0)]
    assert check.score(PERSON, readings)["bearing_error"] == pytest.approx(3.0)


def test_belfys_left_is_positive_so_a_reading_on_the_right_spot_misses_by_zero():
    assert check.score(RIGHT, [seen(RIGHT[2], 2.0)])["bearing_error"] == pytest.approx(0.0)
    assert check.score(LEFT, [seen(LEFT[2], 2.0)])["bearing_error"] == pytest.approx(0.0)
    assert check.score(LEFT, [seen(RIGHT[2], 2.0)])["bearing_error"] == pytest.approx(2 * RIGHT[2])


def test_all_gone_gives_no_errors():
    got = check.score(PERSON, [GONE, GONE, GONE])
    assert got["frames"] == 3
    assert got["gone"] == 3
    assert got["distance_error"] is None
    assert got["bearing_error"] is None


def test_the_empty_room_counts_frames_that_saw_a_face():
    got = check.score(EMPTY, [GONE, seen(0, 1.0), GONE, seen(5, 3.0), GONE])
    assert got["false_faces"] == 2
    assert got["frames"] == 5
    assert got["distance_error"] is None
    assert got["bearing_error"] is None


class FakeCamera:
    made: ClassVar[list] = []
    events: ClassVar[list] = []
    opened = True

    def __init__(self, index):
        self.released = False
        FakeCamera.made.append(self)
        FakeCamera.events.append("open")

    def isOpened(self):
        return self.opened

    def read(self):
        return True, np.zeros((2, 2, 3), np.uint8)

    def release(self):
        self.released = True
        FakeCamera.events.append("close")


class FakeEyes:
    def __init__(self):
        self.calls = 0

    def sense(self, frame):
        self.calls += 1
        return seen(0, 1.0) if self.calls % 2 else GONE


class StoppingEyes:
    def sense(self, frame):
        raise KeyboardInterrupt


@pytest.fixture
def fake_camera(monkeypatch):
    FakeCamera.made = []
    FakeCamera.events = []
    FakeCamera.opened = True
    monkeypatch.setattr(check.cv2, "VideoCapture", FakeCamera)
    monkeypatch.setattr(check, "Eyes", FakeEyes)
    monkeypatch.setattr(check, "sleep", lambda seconds: FakeCamera.events.append("sleep"))
    return FakeCamera


def answer(monkeypatch, prompts, open_at_prompt=None):
    def fake_input(prompt=""):
        prompts.append(prompt)
        if open_at_prompt is not None:
            open_at_prompt.append(sum(not camera.released for camera in FakeCamera.made))
        FakeCamera.events.append("input")
        return ""

    monkeypatch.setattr(builtins, "input", fake_input)


def test_main_walks_every_spot_and_prints_one_table(fake_camera, monkeypatch, capsys):
    prompts = []
    monkeypatch.setattr(sys, "argv", ["check.py", "--frames", "4", "--wait", "2"])
    answer(monkeypatch, prompts)
    check.main()
    out = capsys.readouterr().out
    assert len(prompts) == len(check.SPOTS)
    assert len(fake_camera.made) == len(check.SPOTS) + 1
    assert all(camera.released for camera in fake_camera.made)
    assert out.count("| Spot |") == 1
    assert all(spot[0] in out for spot in check.SPOTS)
    assert "55.35" in out


def test_the_camera_waits_for_the_countdown_after_each_enter(fake_camera, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["check.py", "--frames", "2", "--wait", "3"])
    answer(monkeypatch, [])
    check.main()
    step = ["input", "sleep", "sleep", "sleep", "open", "close"]
    assert fake_camera.events == ["open", "close"] + step * len(check.SPOTS)
    assert "go to your mark" in capsys.readouterr().out


def test_the_countdown_prints_each_second_and_defaults_to_ten(fake_camera, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["check.py", "--frames", "1"])
    answer(monkeypatch, [])
    check.main()
    lines = capsys.readouterr().out.splitlines()
    assert lines.count("10") == len(check.SPOTS)
    assert lines.count("1") == len(check.SPOTS)
    assert fake_camera.events.count("sleep") == 10 * len(check.SPOTS)


def test_no_camera_is_open_at_any_prompt(fake_camera, monkeypatch):
    open_now = []
    monkeypatch.setattr(sys, "argv", ["check.py", "--frames", "2", "--wait", "1"])
    answer(monkeypatch, [], open_now)
    check.main()
    assert open_now == [0] * len(check.SPOTS)


def test_main_never_saves_or_touches_the_network(fake_camera, monkeypatch, capsys):
    def refuse(*args, **kwargs):
        raise AssertionError("check must never save a frame or touch the network")

    monkeypatch.setattr(sys, "argv", ["check.py", "--frames", "3", "--wait", "1"])
    answer(monkeypatch, [])
    with monkeypatch.context() as patch:
        for owner, name in (
            (socket.socket, "connect"),
            (builtins, "open"),
            (cv2, "imwrite"),
            (cv2, "FileStorage"),
            (cv2, "VideoWriter"),
            (np, "save"),
            (Path, "write_bytes"),
            (Path, "write_text"),
        ):
            patch.setattr(owner, name, refuse)
        check.main()
    assert "| Spot |" in capsys.readouterr().out


def test_no_camera_found_exits_before_the_first_prompt(fake_camera, monkeypatch):
    fake_camera.opened = False
    prompts = []
    monkeypatch.setattr(sys, "argv", ["check.py"])
    answer(monkeypatch, prompts)
    with pytest.raises(SystemExit) as stop:
        check.main()
    assert stop.value.code == "no camera found"
    assert prompts == []
    assert fake_camera.made[0].released is True
    assert len(fake_camera.made) == 1


def test_ctrl_c_at_a_prompt_ends_quietly(fake_camera, monkeypatch, capsys):
    def stop(prompt=""):
        raise KeyboardInterrupt

    monkeypatch.setattr(sys, "argv", ["check.py"])
    monkeypatch.setattr(builtins, "input", stop)
    check.main()
    assert capsys.readouterr().out.count("| Spot |") == 0
    assert all(camera.released for camera in fake_camera.made)


def test_ctrl_c_while_reading_frees_the_camera(fake_camera, monkeypatch, capsys):
    monkeypatch.setattr(check, "Eyes", StoppingEyes)
    monkeypatch.setattr(sys, "argv", ["check.py", "--wait", "1"])
    answer(monkeypatch, [])
    check.main()
    assert len(fake_camera.made) == 2
    assert all(camera.released for camera in fake_camera.made)
    assert "| Spot |" not in capsys.readouterr().out


def test_the_words_say_direction_never_bearing(fake_camera, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["check.py", "--frames", "1", "--wait", "1"])
    answer(monkeypatch, [])
    check.main()
    out = capsys.readouterr().out
    assert "Direction off (deg)" in out
    assert "Direction off also includes" in out
    assert "bearing" not in out.lower()


def test_readme_step_one_says_to_use_the_laptop():
    text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    section = text.split("## Check with a real camera (John)")[1].split("\n## ")[0]
    step_one = next(line for line in section.splitlines() if line.startswith("1. "))
    assert "laptop" in step_one


ASKED = ["1 m happy", "1 m sad", "1 m neutral", "2 m happy", "2 m sad", "2 m neutral"]
LAST_LINE = "One person, acted faces, nothing tuned: this is a check, not a score."


def feeling(word):
    return (word, "facing", 0.0, 1.0, 1.0)


def scripted_eyes(per_step):
    words = [word for step in per_step for word in step]

    class ScriptedEyes:
        def __init__(self):
            self.calls = 0

        def sense(self, frame):
            word = words[self.calls]
            self.calls += 1
            return feeling(word)

    return ScriptedEyes


def run_feelings(monkeypatch, per_step, extra=()):
    monkeypatch.setattr(check, "Eyes", scripted_eyes(per_step))
    monkeypatch.setattr(sys, "argv", ["check.py", "--feelings", "--frames", str(len(per_step[0])), "--wait", "2", *extra])


def test_feelings_asks_six_prompts_in_order(fake_camera, monkeypatch):
    prompts = []
    run_feelings(monkeypatch, [["happy"] * 3] * 6)
    answer(monkeypatch, prompts)
    check.main()
    assert len(prompts) == 6
    for prompt, asked in zip(prompts, ASKED):
        meters, word = asked.split(" m ")
        assert f"{meters} m" in prompt
        assert word in prompt
    assert len(fake_camera.made) == 7
    assert all(camera.released for camera in fake_camera.made)


def test_feelings_table_tells_a_sad_read_as_neutral_from_one_read_as_happy(fake_camera, monkeypatch, capsys):
    steps = [
        ["happy", "happy", "happy", "sad"],
        ["sad", "neutral", "neutral", "neutral"],
        ["neutral", "happy", "happy", "no_face"],
        ["happy"] * 4,
        ["sad", "sad", "sad", "sad"],
        ["neutral", "neutral", "no_face", "no_face"],
    ]
    run_feelings(monkeypatch, steps)
    answer(monkeypatch, [])
    check.main()
    lines = capsys.readouterr().out.splitlines()
    assert "| Spot | Read right | happy | sad | neutral | no_face |" in lines
    assert "| 1 m happy | 3/4 | 3 | 1 | 0 | 0 |" in lines
    assert "| 1 m sad | 1/4 | 0 | 1 | 3 | 0 |" in lines
    assert "| 1 m neutral | 1/4 | 2 | 0 | 1 | 1 |" in lines
    assert "| 2 m happy | 4/4 | 4 | 0 | 0 | 0 |" in lines
    assert "| 2 m sad | 4/4 | 0 | 4 | 0 | 0 |" in lines
    assert "| 2 m neutral | 2/4 | 0 | 0 | 2 | 2 |" in lines
    assert lines[-1] == LAST_LINE
    assert [line.split("|")[1].strip() for line in lines if line.startswith("| ") and " m " in line] == ASKED


def test_feelings_countdown_comes_before_the_camera_opens(fake_camera, monkeypatch, capsys):
    run_feelings(monkeypatch, [["happy"] * 2] * 6)
    answer(monkeypatch, [])
    check.main()
    step = ["input", "sleep", "sleep", "open", "close"]
    assert fake_camera.events == ["open", "close"] + step * 6
    assert "go to your mark" in capsys.readouterr().out


def test_feelings_has_no_camera_open_at_any_prompt(fake_camera, monkeypatch):
    open_now = []
    run_feelings(monkeypatch, [["happy"] * 2] * 6)
    answer(monkeypatch, [], open_now)
    check.main()
    assert open_now == [0] * 6


def test_feelings_ctrl_c_while_reading_frees_the_camera(fake_camera, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["check.py", "--feelings", "--wait", "1"])
    answer(monkeypatch, [])
    monkeypatch.setattr(check, "Eyes", StoppingEyes)
    check.main()
    assert len(fake_camera.made) == 2
    assert all(camera.released for camera in fake_camera.made)
    assert "| Spot |" not in capsys.readouterr().out


def test_feelings_no_camera_found_exits_before_the_first_prompt(fake_camera, monkeypatch):
    fake_camera.opened = False
    prompts = []
    monkeypatch.setattr(sys, "argv", ["check.py", "--feelings"])
    answer(monkeypatch, prompts)
    with pytest.raises(SystemExit) as stop:
        check.main()
    assert stop.value.code == "no camera found"
    assert prompts == []


def test_default_run_does_not_ask_for_feelings(fake_camera, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["check.py", "--frames", "2", "--wait", "1"])
    answer(monkeypatch, [])
    check.main()
    out = capsys.readouterr().out
    assert "| Spot | Frames |" in out
    assert "Read right" not in out
    assert LAST_LINE not in out


def test_feelings_never_saves_or_touches_the_network(fake_camera, monkeypatch, capsys):
    def refuse(*args, **kwargs):
        raise AssertionError("feelings must never save a frame or touch the network")

    run_feelings(monkeypatch, [["happy"] * 3] * 6)
    answer(monkeypatch, [])
    with monkeypatch.context() as patch:
        for owner, name in (
            (socket.socket, "connect"),
            (builtins, "open"),
            (os, "open"),
            (cv2, "imwrite"),
            (cv2, "FileStorage"),
            (cv2, "VideoWriter"),
            (np, "save"),
            (Path, "write_bytes"),
            (Path, "write_text"),
        ):
            patch.setattr(owner, name, refuse)
        check.main()
    assert LAST_LINE in capsys.readouterr().out


def faces_section():
    text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    return text.split("### Check the faces")[1].split("\n#")[0]


def test_readme_faces_steps_are_laptop_only_and_enter_comes_before_the_walk():
    text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    assert "### Check the faces (laptop only)" in text
    section = faces_section()
    assert "python check.py --feelings" in section
    assert section.index("Press Enter") < section.index("Walk to the mark it names")
    assert section.index("1 meter") < section.index("2 meters")
    assert len(section.splitlines()) < 25


@pytest.mark.parametrize("flags", [["--feelings"], []])
def test_no_frame_outlives_its_step(fake_camera, monkeypatch, flags):
    refs = []

    class Spy:
        def sense(self, frame):
            refs.append(weakref.ref(frame))
            return feeling("happy")

    monkeypatch.setattr(check, "Eyes", Spy)
    monkeypatch.setattr(sys, "argv", ["check.py", *flags, "--frames", "3", "--wait", "1"])
    answer(monkeypatch, [])
    check.main()
    gc.collect()
    assert refs
    assert all(ref() is None for ref in refs)
