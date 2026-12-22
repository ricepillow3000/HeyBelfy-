import ast
import builtins
import math
import socket
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

import eyes
import fetch
import live

HERE = Path(__file__).resolve().parent
EYES_DIR = HERE.parent


@pytest.fixture(scope="module")
def seeing():
    fetch.main()
    return eyes.Eyes()


@pytest.fixture
def folder(tmp_path):
    gray = np.full((480, 640, 3), 128, np.uint8)
    pictures = (
        [cv2.imread(str(HERE / "happy.jpg"))] * 15
        + [cv2.imread(str(HERE / "neutral.jpg"))]
        + [cv2.imread(str(HERE / "happy.jpg"))] * 5
        + [gray] * 15
    )
    for number, picture in enumerate(pictures):
        cv2.imwrite(str(tmp_path / f"{number:03}.jpg"), picture)
    return tmp_path


@pytest.fixture
def turning_folder(tmp_path):
    pictures = [cv2.imread(str(HERE / "happy.jpg"))] * 15 + [cv2.imread(str(HERE / "away.jpg"))] * 15
    for number, picture in enumerate(pictures):
        cv2.imwrite(str(tmp_path / f"{number:03}.jpg"), picture)
    return tmp_path


def feed(steady, steps):
    return [steady.add(label, now) for label, now in steps]


def test_one_odd_frame_does_not_change_the_answer():
    steps = [("happy", 0.0), ("happy", 0.1), ("happy", 0.2), ("neutral", 0.3), ("happy", 0.4)]
    assert feed(live.Steady(), steps) == ["happy"] * 5


def test_a_change_held_for_over_half_a_second_wins():
    steps = [("happy", 0.0), ("happy", 0.1), ("happy", 0.2)]
    steps += [("neutral", 0.3 + 0.1 * k) for k in range(8)]
    words = feed(live.Steady(), steps)
    assert words[3:6] == ["happy"] * 3
    assert words[-1] == "neutral"


def test_the_window_is_one_second_and_keeps_its_edge():
    steady = live.Steady()
    steps = [("happy", k / 10) for k in range(5)] + [("neutral", k / 10) for k in range(5, 11)]
    words = feed(steady, steps)
    assert words[9] == "happy"
    assert words[10] == "neutral"
    edge = live.Steady()
    edge.add("happy", 0.0)
    assert edge.add("neutral", 1.0) == "happy"


def test_old_answers_fall_out_of_the_window():
    steady = live.Steady()
    assert steady.add("happy", 0.0) == "happy"
    assert steady.add("sad", 5.0) == "sad"


def test_a_tie_keeps_the_last_steady_word():
    steady = live.Steady()
    assert steady.add("happy", 0.0) == "happy"
    assert steady.add("neutral", 0.5) == "happy"


def test_a_tie_without_the_last_steady_word_takes_the_newest():
    steady = live.Steady()
    steady.add("happy", 0.0)
    steady.add("neutral", 0.5)
    assert steady.add("sad", 1.1) == "sad"


def test_a_folder_says_a_line_only_when_a_steady_word_changes(seeing, folder):
    said = []
    live.run(live.folder_frames(folder, 10), seeing, said.append)
    assert said == ["happy facing 0 0.50", "no_face gone 0 0.00"]


def test_a_new_line_comes_when_the_doing_and_the_distance_change(seeing, turning_folder):
    said = []
    live.run(live.folder_frames(turning_folder, 10), seeing, said.append)
    assert said == ["happy facing 0 0.50", "happy looking_away 0 0.25"]


def test_a_folder_never_sets_the_waving_slot(seeing, folder):
    for _, frame in live.folder_frames(folder, 10):
        assert eyes.slots(*seeing.sense(frame)[:2])[6] == 0


def test_folder_frames_skip_files_cv2_cannot_read(folder):
    (folder / "x.jpg").write_text("not a picture")
    assert len(list(live.folder_frames(folder, 10))) == 36


def test_folder_frames_use_a_fake_clock(folder):
    times = [now for now, _ in live.folder_frames(folder, 10)]
    assert times[:3] == [0.0, 0.1, 0.2]
    assert len(times) == 36


class FakeCamera:
    made = []
    opened = True

    def __init__(self, index):
        self.released = False
        FakeCamera.made.append(self)

    def isOpened(self):
        return self.opened

    def read(self):
        return True, np.zeros((2, 2, 3), np.uint8)

    def release(self):
        self.released = True


@pytest.fixture
def fake_camera(monkeypatch):
    FakeCamera.made = []
    FakeCamera.opened = True
    monkeypatch.setattr(live.cv2, "VideoCapture", FakeCamera)
    return FakeCamera


def test_camera_that_does_not_open_says_so_and_stops(fake_camera):
    fake_camera.opened = False
    with pytest.raises(SystemExit) as stop:
        next(live.camera_frames(0))
    assert stop.value.code == "no camera found"
    assert fake_camera.made[0].released is True


def test_camera_is_always_released(fake_camera, capsys):
    frames = live.camera_frames(0)
    next(frames)
    frames.close()
    assert fake_camera.made[0].released is True
    assert "camera on, press Ctrl+C to stop" in capsys.readouterr().err


def test_ctrl_c_ends_quietly_and_frees_the_camera(fake_camera, monkeypatch, capsys):
    class Stopper:
        def sense(self, frame):
            raise KeyboardInterrupt

    monkeypatch.setattr(sys, "argv", ["live.py", "--camera", "0"])
    monkeypatch.setattr(live, "Eyes", Stopper)
    try:
        live.main()
    except KeyboardInterrupt:
        pytest.fail("main must swallow Ctrl+C")
    assert fake_camera.made[0].released is True
    assert capsys.readouterr().out == ""


def test_live_never_saves_or_touches_the_network(seeing, folder, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("live must never save a frame or touch the network")

    said = []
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
        live.run(live.folder_frames(folder, 10), seeing, said.append)
    assert said == ["happy facing 0 0.50", "no_face gone 0 0.00"]


def test_live_only_imports_what_it_needs():
    tree = ast.parse((EYES_DIR / "live.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module.split(".")[0])
    assert imported == {"argparse", "collections", "math", "pathlib", "statistics", "sys", "time", "cv2", "eyes"}


def test_command_line_prints_only_the_words(seeing, folder, monkeypatch, capsys):
    monkeypatch.setattr(live, "Eyes", lambda: seeing)
    live.main(["--folder", str(folder), "--fps", "10"])
    done = capsys.readouterr()
    assert done.err == ""
    assert done.out.splitlines() == ["happy facing 0 0.50", "no_face gone 0 0.00"]


def test_the_real_entry_point_answers_help():
    done = subprocess.run([sys.executable, "live.py", "--help"], cwd=EYES_DIR, capture_output=True, text=True, check=False)
    assert done.returncode == 0
    assert "--folder" in done.stdout


class Scripted:
    """Gives a fixed list of sense() answers, one per frame."""

    def __init__(self, answers):
        self.answers = iter(answers)

    def sense(self, frame):
        return next(self.answers)


def seen(label, doing, degrees, meters):
    radians = math.radians(degrees)
    return label, doing, math.sin(radians), math.cos(radians), meters


def play(answers):
    said = []
    live.run([(i / 10, None) for i in range(len(answers))], Scripted(answers), said.append)
    return said


def test_the_two_words_steady_on_their_own():
    answers = [seen("happy", "facing", 0, 1)] * 2 + [seen("sad", "facing", 0, 1)] * 2
    answers = answers * 5 + [seen("no_face", "gone", 0, 0)] * 12
    said = play(answers)
    first = next(line for line in said if line.startswith("no_face facing"))
    assert said.index(first) < next(i for i, line in enumerate(said) if line.startswith("no_face gone"))


def test_the_line_has_bearing_in_tens_and_meters_in_quarters():
    assert play([seen("happy", "facing", 24, 1.1)] * 12) == ["happy facing 20 1.00"]
    assert play([seen("sad", "facing", -37, 2.4)] * 12) == ["sad facing -40 2.50"]


def test_one_wild_face_does_not_move_the_bearing_or_distance():
    answers = [seen("happy", "facing", 24, 1.1)] * 5 + [seen("happy", "facing", 90, 5)] + [seen("happy", "facing", 24, 1.1)] * 5
    assert play(answers) == ["happy facing 20 1.00"]


def test_when_she_is_gone_the_bearing_and_distance_are_zero():
    answers = [seen("happy", "facing", 24, 1.1)] * 12 + [seen("no_face", "gone", 0, 0)] * 12
    gone = [line for line in play(answers) if line.startswith("no_face gone")]
    assert gone
    assert all(line.endswith(" 0 0.00") for line in gone)
