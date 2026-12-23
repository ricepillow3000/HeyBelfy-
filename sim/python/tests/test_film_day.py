import json
import subprocess
import wave
from itertools import pairwise

import numpy as np
import pytest

import film_day

HZ, MS = [2200, 3100, 2600], [60, 40, 90]


def event(step, what, **data):
    return {"step": step, "what": what, "why": "test", "data": data}


def visit(step, who=0, read="sad", mood="sad", choice="come_over"):
    return [event(step, "look", person=who, read=read, true_mood=mood, right=read == ("neutral" if mood == "plain" else mood), eyes={"from": "sim/eyes on a Blender picture"}),
            event(step, "decide", person=who, choice=choice)]


def make_day(seed):
    rng = np.random.default_rng(seed)
    gap = lambda: int(rng.integers(30, 900))
    room, look = gap(), 0
    look = room + gap()
    nudge = look + int(rng.integers(20, 200))
    fish = nudge + gap()
    dock = fish + gap()
    read = str(rng.choice(["sad", "neutral", "not sure"]))
    events = [event(room, "room", room=1, name="kitchen"), *visit(look, read=read), event(nudge, "nudge", person=0, speed=0.08, soft=True),
              event(fish, "fish"), event(fish, "chirp", hz=HZ, ms=MS), event(dock, "dock", battery=0.19), event(dock, "charging", minutes=96.0, charge_ma=200, status="GUESS"),
              event(dock + 101, "charging", battery=1.0)]
    steps = dock + 202
    hard = int(rng.integers(0, steps))
    touches = [{"step": nudge, "person": 0, "speed": 0.08, "hard": False}, {"step": hard, "person": 1, "speed": 0.4, "hard": True}]
    return {"seed": seed, "dt": 0.1, "path": [[0, 0, 0, 0]] * (steps + 1), "events": events, "touches": touches, "people": [{"mood": "sad"}, {"mood": "happy"}]}


DAYS = [make_day(seed) for seed in range(10000, 10200)]


def test_every_caption_comes_from_something_saved_at_that_very_moment():
    for day in DAYS:
        saved = {e["step"] for e in day["events"]} | {t["step"] for t in day["touches"] if t["hard"]}
        film = film_day.plan(day)
        assert film["words"]
        for line in film["words"]:
            assert line["from"] in saved
            assert any(first <= line["from"] < line["until"] <= last for first, last in film["shots"])


def test_the_film_is_60_to_90_seconds_and_shows_all_six_moments():
    for day in DAYS:
        film = film_day.plan(day)
        assert 60 <= film_day.seconds(film) <= 90
        told = " ".join(line["text"] for line in film["words"])
        for piece in ("Her reader says", "soft nudge", "kitchen", "fish", "chirps", "dock"):
            assert piece in told


def test_shots_are_in_order_and_never_show_a_step_twice():
    for day in DAYS:
        shots = film_day.plan(day)["shots"]
        assert shots[0][0] >= 0 and shots[-1][1] <= len(day["path"]) - 1
        assert all(a < b for a, b in shots) and all(b[0] > a[1] for a, b in pairwise(shots))


def test_captions_never_overlap_and_can_be_read():
    for day in DAYS:
        words = film_day.plan(day)["words"]
        assert all(b["from"] >= a["until"] for a, b in pairwise(words))
        end = len(day["path"]) - 1
        for e in day["events"]:
            shown = [w for w in words if film_day.tell(e) in w["text"] and w["from"] >= e["step"]]
            if shown and shown[0]["from"] == e["step"]:
                assert sum(w["until"] - w["from"] for w in shown if w["from"] < e["step"] + 15) >= min(15, end - e["step"])


def test_a_wrong_read_is_owned_up_to():
    for day in DAYS:
        look = next(e for e in day["events"] if e["what"] == "look")
        line = next(w["text"] for w in film_day.plan(day)["words"] if w["from"] == look["step"])
        assert f"Her reader says {look['data']['read']}" in line
        assert ("Really: sad" in line) == (not look["data"]["right"])


def test_a_hard_bump_inside_a_shot_is_never_left_out():
    seen = 0
    for day in DAYS:
        hard, film = day["touches"][1]["step"], film_day.plan(day)
        if any(first <= hard < last for first, last in film["shots"]):
            seen += 1
            assert any("bumped person 2" in w["text"] and w["from"] == hard for w in film["words"])
    assert seen > 10


@pytest.mark.parametrize("gone", ["look", "nudge", "room", "fish", "chirp", "dock"])
def test_a_day_without_a_moment_is_refused(gone):
    day = make_day(10000)
    day["events"] = [e for e in day["events"] if e["what"] != gone]
    with pytest.raises(SystemExit, match=gone):
        film_day.plan(day)


def test_pretend_eyes_are_called_pretend():
    day = make_day(10000)
    day["events"][1]["data"]["eyes"]["from"] = "NOT REAL: pretend eyes"
    assert "Pretend eyes say" in " ".join(w["text"] for w in film_day.plan(day)["words"])


def test_the_chirp_plays_her_own_notes_when_she_chirps(tmp_path):
    day = make_day(10000)
    film = film_day.plan(day)
    film_day.sound(day, film, tmp_path / "chirp.wav")
    with wave.open(str(tmp_path / "chirp.wav")) as f:
        rate, heard = f.getframerate(), np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(float)
    assert len(heard) / rate == pytest.approx(film_day.seconds(film), abs=0.05)
    starts = film_day.when(film, next(e["step"] for e in day["events"] if e["what"] == "chirp"), day["dt"])
    assert not heard[: int(starts * rate) - 1].any()
    for hz, ms in zip(HZ, MS):
        note = heard[int(starts * rate) + 20: int((starts + ms / 1000) * rate) - 20]
        loudest = np.fft.rfftfreq(len(note) * 8, 1 / rate)[np.abs(np.fft.rfft(note, len(note) * 8)).argmax()]
        assert loudest == pytest.approx(hz, rel=0.02)
        starts += ms / 1000


def test_the_frames_asked_for_match_the_shots():
    day = make_day(10000)
    film = film_day.plan(day)
    asked = [tuple(map(int, part.split("-"))) for part in film_day.frames(film, day["dt"]).split(",")]
    assert [(a // 3, (b + 1) // 3) for a, b in asked] == [tuple(shot) for shot in film["shots"]]
    assert sum(b + 1 - a for a, b in asked) / film_day.FPS + film_day.CARD == pytest.approx(film_day.seconds(film))
    assert json.loads(json.dumps(film)) == film


def test_no_caption_tells_what_has_not_happened_yet():
    for day in DAYS:
        for w in film_day.plan(day)["words"]:
            past = [film_day.tell(e) for e in day["events"] if e["step"] <= w["from"]]
            past += [f"She bumped person {t['person'] + 1} too hard." for t in day["touches"] if t["hard"] and t["step"] <= w["from"]]
            left = w["text"]
            for text in past:
                left = left.replace(text, "")
            assert not left.strip()


def test_every_choice_her_brain_can_make_has_words():
    from visit_q import CHOICES

    assert set(film_day.PICKS) == set(CHOICES)


def test_the_words_are_on_the_right_pictures_and_the_film_has_sound(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    day = make_day(10000)
    film = film_day.plan(day)
    a, _ = film["shots"][0]
    film["shots"] = [[a, a + 60]]
    film["words"] = [w for w in film["words"] if w["from"] < a + 60][:1]
    for frame in range(a * 3, (a + 60) * 3):
        Image.new("RGB", (640, 360), (90, 120, 90)).save(tmp_path / f"{frame:04d}.png")
    shown = [np.asarray(p).max() > 200 for p in film_day.pictures(film, tmp_path)]
    word = film["words"][0]
    assert shown[:180] == [word["from"] * 3 <= f < min(word["until"], a + 60) * 3 for f in range(a * 3, (a + 60) * 3)]
    assert len(shown) == 180 + film_day.CARD * film_day.FPS and all(shown[180:])
    film_day.make(day, film, tmp_path, tmp_path / "film.mp4")
    asked = ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,nb_frames", "-of", "json", str(tmp_path / "film.mp4")]
    streams = {s["codec_type"]: s for s in json.loads(subprocess.run(asked, check=True, capture_output=True, text=True).stdout)["streams"]}
    assert int(streams["video"]["nb_frames"]) == len(shown) and "audio" in streams
