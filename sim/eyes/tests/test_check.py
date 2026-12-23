import builtins
import gc
import math
import sys
import weakref
from pathlib import Path

import pytest

pytest.importorskip("cv2")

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
def walk(fake_camera, monkeypatch, capsys):
    """Runs check.main and gives back its prompts, how many cameras were open at each one, and what it printed."""

    def go(*flags, eyes=FakeEyes, stop_at_prompt=False):
        prompts, open_now = [], []

        def answer(prompt):
            if stop_at_prompt:
                raise KeyboardInterrupt
            prompts.append(prompt)
            open_now.append(sum(not camera.released for camera in fake_camera.made))
            fake_camera.events.append("input")

        monkeypatch.setattr(builtins, "input", answer)
        monkeypatch.setattr(check, "Eyes", eyes)
        monkeypatch.setattr(check, "sleep", lambda seconds: fake_camera.events.append("sleep"))
        monkeypatch.setattr(sys, "argv", ["check.py", *flags])
        check.main()
        assert all(camera.released for camera in fake_camera.made)
        return prompts, open_now, capsys.readouterr().out

    return go


both_modes = pytest.mark.parametrize("mode", [[], ["--feelings"]], ids=["spots", "feelings"])


def test_main_walks_every_spot_and_prints_one_table(fake_camera, walk):
    prompts, _, out = walk("--frames", "4", "--wait", "2")
    assert len(prompts) == len(check.SPOTS)
    assert len(fake_camera.made) == len(check.SPOTS) + 1
    assert out.count("| Spot | Frames |") == 1
    assert all(spot[0] in out for spot in check.SPOTS)
    assert "55.35" in out
    assert "Read right" not in out
    assert LAST_LINE not in out


@both_modes
def test_the_camera_waits_for_the_countdown_after_each_enter(fake_camera, walk, mode):
    _, open_now, out = walk(*mode, "--frames", "2", "--wait", "3")
    step = ["input", "sleep", "sleep", "sleep", "open", "close"]
    assert fake_camera.events == ["open", "close"] + step * 6
    assert open_now == [0] * 6
    assert "go to your mark" in out


def test_the_countdown_prints_each_second_and_defaults_to_ten(fake_camera, walk):
    lines = walk("--frames", "1")[2].splitlines()
    assert lines.count("10") == len(check.SPOTS)
    assert lines.count("1") == len(check.SPOTS)
    assert fake_camera.events.count("sleep") == 10 * len(check.SPOTS)


@both_modes
def test_main_never_saves_or_touches_the_network(walk, leaves_no_trace, mode):
    with leaves_no_trace():
        out = walk(*mode, "--frames", "3", "--wait", "1")[2]
    assert "| Spot |" in out


@both_modes
def test_no_camera_found_exits_before_the_first_prompt(fake_camera, walk, mode):
    fake_camera.opened = False
    with pytest.raises(SystemExit) as stop:
        walk(*mode)
    assert stop.value.code == "no camera found"
    assert fake_camera.events == ["open", "close"]


def test_ctrl_c_at_a_prompt_ends_quietly(walk):
    assert "| Spot |" not in walk(stop_at_prompt=True)[2]


@both_modes
def test_ctrl_c_while_reading_frees_the_camera(fake_camera, walk, mode):
    out = walk(*mode, "--wait", "1", eyes=StoppingEyes)[2]
    assert len(fake_camera.made) == 2
    assert "| Spot |" not in out


def test_the_words_say_direction_never_bearing(walk):
    out = walk("--frames", "1", "--wait", "1")[2]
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
    words = iter([word for step in per_step for word in step])

    class ScriptedEyes:
        def sense(self, frame):
            return feeling(next(words))

    return ScriptedEyes


def test_feelings_asks_six_prompts_in_order(fake_camera, walk):
    prompts, _, _ = walk("--feelings", "--frames", "3", "--wait", "2")
    assert len(prompts) == 6
    for prompt, asked in zip(prompts, ASKED):
        meters, word = asked.split(" m ")
        assert f"{meters} m" in prompt
        assert word in prompt
    assert len(fake_camera.made) == 7


def test_feelings_table_tells_a_sad_read_as_neutral_from_one_read_as_happy(walk):
    steps = [
        ["happy", "happy", "happy", "sad"],
        ["sad", "neutral", "neutral", "neutral"],
        ["neutral", "happy", "happy", "no_face"],
        ["happy"] * 4,
        ["sad", "sad", "sad", "sad"],
        ["neutral", "neutral", "no_face", "no_face"],
    ]
    lines = walk("--feelings", "--frames", "4", "--wait", "2", eyes=scripted_eyes(steps))[2].splitlines()
    assert "| Spot | Read right | happy | sad | neutral | no_face |" in lines
    assert "| 1 m happy | 3/4 | 3 | 1 | 0 | 0 |" in lines
    assert "| 1 m sad | 1/4 | 0 | 1 | 3 | 0 |" in lines
    assert "| 1 m neutral | 1/4 | 2 | 0 | 1 | 1 |" in lines
    assert "| 2 m happy | 4/4 | 4 | 0 | 0 | 0 |" in lines
    assert "| 2 m sad | 4/4 | 0 | 4 | 0 | 0 |" in lines
    assert "| 2 m neutral | 2/4 | 0 | 0 | 2 | 2 |" in lines
    assert lines[-1] == LAST_LINE
    assert [line.split("|")[1].strip() for line in lines if line.startswith("| ") and " m " in line] == ASKED


def test_readme_faces_steps_are_laptop_only_and_enter_comes_before_the_walk():
    text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    section = text.split("### Check the faces (laptop only)")[1].split("\n#")[0]
    assert "python check.py --feelings" in section
    assert section.index("Press Enter") < section.index("Walk to the mark it names")
    assert section.index("1 meter") < section.index("2 meters")
    assert len(section.splitlines()) < 25


@both_modes
def test_no_frame_outlives_its_step(walk, mode):
    refs = []

    class Spy:
        def sense(self, frame):
            refs.append(weakref.ref(frame))
            return feeling("happy")

    walk(*mode, "--frames", "3", "--wait", "1", eyes=Spy)
    gc.collect()
    assert refs
    assert all(ref() is None for ref in refs)
