import json
import pathlib
import re
import subprocess
import sys
import types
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


def wall(size):
    """An empty green wall with one dark dot, because a picture of one flat color is refused."""
    picture = pytest.importorskip("PIL.Image").new("RGB", size, (90, 120, 90))
    picture.putpixel((0, 0), (0, 0, 0))
    return picture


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
    hard = int(rng.integers(0, steps - 15))
    touches = [{"step": nudge, "person": 0, "speed": 0.08, "hard": False}, {"step": hard, "person": 1, "speed": 0.4, "hard": True}]
    near = int(rng.choice([room, look, nudge, fish, dock]))
    touches += [{"step": min(steps - 15, max(0, near + int(k))), "person": 1, "speed": 0.25, "hard": False} for k in rng.integers(-70, 90, 4)]
    return {"seed": seed, "dt": 0.1, "path": [[0, 0, 0, 0]] * (steps + 1), "events": events, "touches": touches, "people": [{"mood": "sad"}, {"mood": "happy"}], "bumps": 0, "bump_top_speed": 0.0}


DAYS = [make_day(seed) for seed in range(10000, 10200)]


def test_every_caption_comes_from_something_saved_at_that_very_moment():
    for day in DAYS:
        saved = {step for step, _ in told(day)}
        film = film_day.plan(day)
        assert len(film["words"]) > 1
        for line in film["words"][1:]:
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


def test_the_film_opens_by_saying_who_she_is_and_that_this_is_a_simulator():
    for day in DAYS:
        film = film_day.plan(day)
        said = [w for w in film["words"] if "Belfy" in w["text"] and "simulator" in w["text"]]
        assert said[0]["from"] == film["shots"][0][0] and sum(w["until"] - w["from"] for w in said) >= 30


def test_the_first_nudge_says_why_a_gap_shows_long_enough_to_read_it():
    for day in DAYS:
        nudge = next(e["step"] for e in day["events"] if e["what"] == "nudge")
        said = [w for w in film_day.plan(day)["words"] if "gap" in w["text"]]
        assert said[0]["from"] == nudge and sum(w["until"] - w["from"] for w in said) >= 30


FILM_DAY = pathlib.Path(__file__).resolve().parents[2] / "runs" / "home_day" / "film_day"
TABLE = (FILM_DAY / "all_20_days.txt").read_text(encoding="utf-8")


def the_day():
    return json.loads((FILM_DAY / "a10018.json").read_text(encoding="utf-8"))


def test_the_end_card_says_the_day_was_picked_and_how_well_she_read_on_all_of_them():
    said = " ".join(film_day.plan(the_day(), TABLE)["card"])
    assert "picked from 20" in said and "4 of 4 faces right that day" in said and "39 of 67 over all 20 days" in said
    assert "She read 11 of 31 sad faces right over those days." in said and "The real Belfy has no camera and hasn't flown yet." in said


def test_the_end_card_tells_how_she_does_on_sad_faces_of_real_people():
    measured = (FILM_DAY.parents[2] / "eyes" / "README.md").read_text(encoding="utf-8").partition("Photos where the true face is sad:")[2]
    counts = [int(n) for n in re.search(r"^\| straight \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", measured, re.MULTILINE).groups()]
    assert f"On straight-on photos of real people she got only {counts[1]} of {sum(counts)} sad faces." in film_day.card(make_day(10000), "")


def test_a_day_nobody_picked_does_not_say_it_was_picked():
    said = " ".join(film_day.plan(make_day(10000))["card"])
    assert "picked" not in said and "over all" not in said and "hasn't flown yet" in said


@pytest.mark.parametrize(("old", "new"), [("10018   4 of 4", "10018   3 of 4"), ("The rule picked day 10018", "The rule picked day 10011"), ("39 faces read right, 28", "59 faces read right, 8"), ("10000   2 of 4", "10000   4 of 4"), ("All 20 days", "All 90 days"), ("Sad faces: 11", "Sad faces: many")])
def test_a_table_that_disagrees_with_the_day_stops_the_film(old, new):
    assert old in TABLE
    with pytest.raises(SystemExit, match="table"):
        film_day.plan(the_day(), TABLE.replace(old, new))


@pytest.mark.parametrize(("bumps", "top", "words"), [(0, 0.0, "bumped into people 0 times."), (1, 0.12, "bumped into people 1 time, at up to 12 cm a second."), (3, 0.258, "bumped into people 3 times, at up to 26 cm a second.")])
def test_the_end_card_counts_her_bumps(bumps, top, words):
    assert any(line.endswith(words) for line in film_day.plan({**the_day(), "bumps": bumps, "bump_top_speed": top}, TABLE)["card"])


def test_the_end_card_counts_a_face_she_read_wrong():
    day = the_day()
    day["events"][0]["data"]["right"] = False
    table = TABLE.replace("10018   4 of 4", "10018   3 of 4").replace("39 faces read right, 28", "38 faces read right, 29")
    assert "She read 3 of 4 faces right that day, and 38 of 67 over all 20 days." in film_day.card(day, table)


def test_the_end_card_says_the_simulator_flatters_her_and_that_is_still_true():
    day, body = the_day(), json.loads((FILM_DAY.parents[1] / "real_body" / "body.json").read_text(encoding="utf-8"))
    card = film_day.plan(day, TABLE)["card"]
    assert "Her simulator senses and speed are better than the real Belfy's today." in card
    fastest = max(np.hypot(b[0] - a[0], b[1] - a[1]) / day["dt"] for a, b in pairwise(day["path"]))
    assert fastest > body["top_speed_m_s"]["value"] and "36 distance rays" in day["senses"]
    parts = [line for line in (FILM_DAY.parents[3] / "hardware" / "prototype-1" / "parts-and-weight.md").read_text(encoding="utf-8").splitlines() if line.startswith("|")]
    assert "| SparkFun VL53L1X distance sensor | 2 |" in " ".join(parts) and "camera" not in " ".join(parts).lower()


def test_the_end_card_is_seven_short_lines_and_a_thank_you_with_time_to_read():
    card = film_day.plan(the_day(), TABLE)["card"]
    assert len(card) == 8 and max(map(len, card[:-1])) <= 72
    assert "simulator" in card[0]


def test_the_end_card_thanks_who_drew_the_floor_plan():
    assert film_day.plan(the_day(), TABLE)["card"][-1] == "Floor plan: Swiss Dwellings v3.0.0 by Matthias Standfest and others, Archilyse AG, CC BY 4.0, doi.org/10.5281/zenodo.7788422, changed by us"


@pytest.mark.parametrize("size", [(960, 540), (1920, 1080)])
def test_every_line_of_the_end_card_fits_in_the_picture(size):
    np_picture = pytest.importorskip("PIL.Image").new("RGB", size, (120, 120, 120))
    card = np.asarray(film_day.end_card(np_picture, film_day.plan(the_day(), TABLE)["card"])).astype(int).max(axis=2) > 200
    rows, columns = np.flatnonzero(card.any(axis=1)), np.flatnonzero(card.any(axis=0))
    assert rows[0] > 0.1 * size[1] and rows[-1] < 0.95 * size[1] and columns[0] > 0.05 * size[0] and columns[-1] < 0.95 * size[0]


def test_the_film_never_skips_less_than_six_seconds():
    for day in [*DAYS, the_day()]:
        assert all(b[0] - a[1] > 60 for a, b in pairwise(film_day.plan(day)["shots"]))


def test_captions_never_overlap_and_can_be_read():
    for day in DAYS:
        film = film_day.plan(day)
        assert all(b["from"] >= a["until"] for a, b in pairwise(film["words"]))
        for step, text in told(day):
            if any(first <= step < last for first, last in film["shots"]):
                shown = sum(w["until"] - w["from"] for w in film["words"] if text in w["text"] and step <= w["from"] < step + 15)
                assert shown >= 15, f"day {day['seed']}, step {step}: '{text}' is up for {shown / 10} s"


def told(day):
    nudge, fish = (next(e["step"] for e in day["events"] if e["what"] == what) for what in ("nudge", "fish"))
    return [(0, film_day.OPENING), (nudge, film_day.GAP)] + [(fish + 30 if e["what"] == "room" and fish <= e["step"] < fish + 30 else e["step"], film_day.tell(e)) for e in day["events"] if film_day.tell(e)] + [(t["step"], film_day.felt(t)) for t in day["touches"] if t["hard"] or t["speed"] > 0.15]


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
    assert sum(b + 1 - a for a, b in asked) / film_day.FPS + 16 == pytest.approx(film_day.seconds(film))
    assert json.loads(json.dumps(film)) == film


def test_no_caption_tells_what_has_not_happened_yet():
    for day in DAYS:
        for w in film_day.plan(day)["words"]:
            past = [text for step, text in told(day) if step <= w["from"]]
            left = w["text"]
            for text in past:
                left = left.replace(text, "")
            assert not left.strip()


def test_a_touch_faster_than_gentle_is_never_left_out():
    seen = 0
    for day in DAYS:
        film = film_day.plan(day)
        for t in day["touches"][2:]:
            if any(first <= t["step"] < last for first, last in film["shots"]):
                seen += 1
                assert any("person 2 touched at 25 cm a second, faster than gentle" in w["text"] and w["from"] == t["step"] for w in film["words"])
    assert seen > 100


def test_a_slow_touch_that_turns_into_a_fast_slide_is_told_when_it_is_fast():
    for day in DAYS:
        nudge = next(e["step"] for e in day["events"] if e["what"] == "nudge")
        day = {**day, "touches": [{"step": nudge, "person": 1, "speed": 0.04, "hard": False, "fastest": 0.3, "fastest_step": nudge + 9}]}
        words = film_day.plan(day)["words"]
        assert any("person 2 touched at 30 cm a second, faster than gentle" in w["text"] and w["from"] == nudge + 9 for w in words)


def test_the_dock_words_say_what_is_a_guess_and_what_is_not_built():
    assert film_day.tell(event(9, "dock", battery=0.18)) == "She's back above her dock. Battery 18%, our guess. No charging dock is built yet."


def test_the_charging_wait_is_only_told_where_the_film_really_skips_it():
    for day in [the_day(), *DAYS]:
        film, full = film_day.plan(day), next(e["step"] for e in day["events"] if e["what"] == "charging" and "battery" in e["data"])
        told = [w for w in film["words"] if "skip" in w["text"]]
        assert bool(told) == any(a <= full < b for a, b in film["shots"]) and all(w["from"] >= full for w in told)
        assert "minutes" not in " ".join(w["text"] for w in film["words"])


def test_a_time_cut_over_ten_seconds_says_how_much_later_it_is():
    for day in [the_day(), *DAYS]:
        film = film_day.plan(day)
        for (_, end), (start, _) in pairwise(film["shots"]):
            if (start - end) * day["dt"] > 10:
                up = [w for w in film["later"] if w["from"] == start]
                assert up and up[0]["until"] - start >= 15, f"day {day['seed']} jumps {(start - end) * day['dt']:.0f} seconds with no words"


@pytest.mark.parametrize(("gap", "words"), [(8, "8 seconds later"), (59.4, "59 seconds later"), (60, "1 minute later"), (89, "1 minute later"), (100, "2 minutes later"), (204.1, "3 minutes later")])
def test_how_much_later_is_said_in_plain_words(gap, words):
    assert film_day.later(gap) == words


def test_the_real_day_says_three_minutes_later_big_and_away_from_her(tmp_path):
    pytest.importorskip("PIL.Image")
    film = film_day.plan(the_day(), TABLE)
    (_, _), (start, _) = film["shots"]
    assert film["later"] == [{"from": start, "until": start + 15, "text": "3 minutes later", "big": True}]
    film["shots"], dock, lamp = [[start, start + 20]], [0.57, 0.8, 0.75, 0.96], [0.46, 0.09, 0.51, 0.5]
    here = {str(f): {"her": [0.22 + k / 600, 0.08, 0.36 + k / 600, 0.28], "faces": [], "bodies": [], "keep": [dock, lamp]} for k, f in enumerate(range(start * 3, start * 3 + 60))}
    (tmp_path / "who.json").write_text(json.dumps({"kept": True, **here}))
    for frame in range(start * 3, start * 3 + 60):
        wall((960, 540)).save(tmp_path / f"{frame:04d}.png")
    white = [np.asarray(p)[:480].min(axis=2) > 200 for p in film_day.pictures(the_day(), film, tmp_path, tmp_path)][:60]
    assert [bool(w.any()) for w in white] == [True] * 45 + [False] * 15
    rows = np.flatnonzero(white[0].any(axis=1))
    assert rows[-1] - rows[0] > 0.06 * 540, "too small to read on a phone"
    box = film_day.place(film["later"][0], here, 3, 960, 540)["words"][1]
    assert box[1] >= 0 and box[3] < 0.3 and box[2] <= 1, "it belongs at the top, on the wall"
    assert not any(covered(box, them) for now in list(here.values())[:45] for them in [now["her"], *now["keep"]])
    clear = {str(f): {"her": None, "faces": [], "bodies": [], "keep": []} for f in range(start * 3, start * 3 + 60)}
    box = film_day.place(film["later"][0], clear, 3, 960, 540)["words"][1]
    assert (box[0] + box[2]) / 2 == pytest.approx(0.5, abs=0.01) and box[3] < 0.3


def test_small_words_make_room_for_the_big_ones():
    pytest.importorskip("PIL")
    who = {str(f): {"her": None, "faces": [], "bodies": []} for f in range(300, 420, 3)}
    big = film_day.place({"from": 100, "until": 115, "text": "3 minutes later", "big": True}, who, 3, 960, 540)["words"][1]
    small = film_day.place({"from": 105, "until": 140, "text": "She bumped person 2 too hard."}, who, 3, 960, 540, [big])["words"][1]
    assert not covered(big, small)


def test_nothing_the_film_says_calls_the_simulator_speed_real():
    for day in [the_day(), *DAYS]:
        film = film_day.plan(day)
        assert "real speed" not in " ".join([*(w["text"] for w in film["words"]), *film["card"]]).lower()


def test_a_reader_that_finds_no_face_says_so():
    look = visit(5, read="no_face")[0]
    assert film_day.tell(look) == "She looks at person 1. Her reader finds no face. Really: sad."


def test_when_she_picks_go_to_them_the_film_stays_until_she_gets_there():
    for day in DAYS:
        look = next(e["step"] for e in day["events"] if e["what"] == "nudge") + 30
        there = event(look + 120, "nudge", person=1, speed=0.05, soft=True)
        day = {**day, "events": sorted([*day["events"], *visit(look, who=1), there], key=lambda e: e["step"])}
        assert any(w["from"] == there["step"] and "A soft nudge, 5 cm a second." in w["text"] for w in film_day.plan(day)["words"])


def test_a_day_that_is_too_short_is_refused():
    day = make_day(10000)
    day["events"] = [{**e, "step": 10 * k} for k, e in enumerate(day["events"])]
    day["touches"], day["path"] = [], day["path"][:400]
    asked = [sys.executable, "-c", "import json, sys, film_day; film_day.plan(json.load(sys.stdin))"]
    done = subprocess.run(asked, input=json.dumps(day), capture_output=True, text=True, timeout=60, cwd=pathlib.Path(film_day.__file__).parent)
    assert done.returncode and "too short" in done.stderr


def test_a_day_that_ends_as_she_docks_is_refused():
    day = make_day(10000)
    dock = next(e["step"] for e in day["events"] if e["what"] == "dock")
    day["events"] = [e for e in day["events"] if e["step"] <= dock]
    day["touches"], day["path"] = [], day["path"][: dock + 1]
    with pytest.raises(SystemExit, match="ends too soon"):
        film_day.plan(day)


@pytest.mark.parametrize("text", [None, "{}"])
def test_a_missing_or_wrong_file_gets_plain_words(tmp_path, monkeypatch, text):
    if text:
        (tmp_path / "day.json").write_text(text)
    monkeypatch.setattr(sys, "argv", ["film_day.py", "plan", str(tmp_path / "day.json")])
    with pytest.raises(SystemExit, match="can't"):
        film_day.main()


def test_every_choice_her_brain_can_make_has_words():
    from visit_q import CHOICES

    assert set(film_day.PICKS) == set(CHOICES)


def bare(folder, frames, size, kept=True):
    pytest.importorskip("PIL.Image")
    (folder / "who.json").write_text(json.dumps({"kept": kept}))
    for frame in frames:
        wall(size).save(folder / f"{frame:04d}.png")


@pytest.mark.parametrize("size", [(960, 540), (1920, 1080)])
def test_the_bottom_line_is_put_on_afterwards_and_is_big_enough_for_a_phone(tmp_path, size):
    day = the_day()
    film = film_day.plan(day, TABLE)
    a = film["shots"][0][1] - 10
    film |= {"shots": [[a, a + 1]], "words": [], "later": []}
    bare(tmp_path, range(a * 3, a * 3 + 3), size)
    first = np.asarray(next(film_day.pictures(day, film, tmp_path, tmp_path))).astype(int)
    white = first.min(axis=2) > 200
    rows, half = np.flatnonzero(white.any(axis=1)), size[0] // 2
    assert rows[0] > 0.9 * size[1] and rows[-1] - rows[0] > 0.028 * size[1]
    assert white[:, : half // 2].any() and white[:, -half // 2:].any() and not white[:, half - 20: half + 20].any()


@pytest.mark.parametrize("kept", [True, False])
def test_the_bottom_line_says_one_saved_day_only_when_git_has_that_very_day(kept):
    import film_words

    assert film_words.title(the_day(), kept) == ("Simulator, one saved day" if kept else "Simulator, not a committed day")
    assert film_words.told(the_day(), 64.0) == "1:04 of 4:55, simulator time"


def test_pictures_that_already_have_words_on_them_are_refused(tmp_path):
    day = make_day(10000)
    bare(tmp_path, [], (320, 180))
    (tmp_path / "who.json").write_text("{}")
    with pytest.raises(SystemExit, match="words"):
        next(film_day.pictures(day, film_day.plan(day), tmp_path, tmp_path))


def test_the_proof_note_says_where_the_film_jumps_and_what_its_numbers_count(tmp_path):
    (tmp_path / "film.proof.txt").write_text("made by: blender\nfrom: a day\nshows: Simulator, one saved day. Brain: pilot.\n", encoding="utf-8")
    file = FILM_DAY / "a10018.json"
    made, source, shows = film_day.note(the_day(), film_day.plan(the_day(), TABLE), tmp_path, file, tmp_path / "film.mp4").splitlines()
    assert made.startswith("made by: ") and made.endswith("film.mp4") and source == f"from: {file.as_posix()}"
    for words in ("Simulator, one saved day. Brain: pilot.", "It jumps from 1:05 to 4:29 on the simulator's clock and ends at 4:41.",
                  "4 of 4 and 39 of 67 count her looks where her reader matched the mood we gave that person.",
                  "The chirp sound was added afterwards.", "Floor plan: Swiss Dwellings v3.0.0 by Matthias Standfest and others, Archilyse AG, CC BY 4.0, doi.org/10.5281/zenodo.7788422, changed by us."):
        assert words in shows
    assert "39 of" not in film_day.note(make_day(10000), film_day.plan(make_day(10000)), tmp_path, file, tmp_path / "film.mp4")


def test_what_she_saw_is_in_the_corner_only_while_the_film_tells_about_it(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    day = make_day(10000)
    look = next(e for e in day["events"] if e["what"] == "look")
    look["data"]["eyes"]["picture"] = "saw.png"
    Image.new("RGB", (480, 640), (200, 0, 0)).save(tmp_path / "saw.png")
    film = film_day.plan(day)
    a, b = next(shot for shot in film["shots"] if shot[0] <= look["step"] < shot[1])
    film["shots"] = [[a, b]]
    (tmp_path / "who.json").write_text('{"kept": true}')
    for frame in range(a * 3, b * 3):
        wall((320, 180)).save(tmp_path / f"{frame:04d}.png")
    red = [(np.asarray(p)[..., 0].astype(int) - np.asarray(p)[..., 1] > 150).sum() for p in film_day.pictures(day, film, tmp_path, tmp_path)][: (b - a) * 3]
    told = [any(film_day.tell(look) in w["text"] and w["from"] * 3 <= f < w["until"] * 3 for w in film["words"]) for f in range(a * 3, b * 3)]
    assert any(told) and [n > 500 for n in red] == told


HER, FACE = [0.3, 0.72, 0.7, 0.95], [0.4, 0.05, 0.6, 0.3]


def covered(box, them):
    across, down = min(box[2], them[2]) - max(box[0], them[0]), min(box[3], them[3]) - max(box[1], them[1])
    return max(across, 0) * max(down, 0)


@pytest.mark.parametrize("who", [{"her": HER, "faces": [], "bodies": []}, {"her": None, "faces": [FACE], "bodies": []}, {"her": HER, "faces": [FACE], "bodies": []}, {"her": None, "faces": [], "bodies": []}])
def test_the_words_and_her_picture_go_where_nobody_is(who):
    pytest.importorskip("PIL")
    word = {"from": 100, "until": 140, "text": "She looks at person 1. Her reader says happy. Her brain picks: go to them.", "sees": "saw.png"}
    places = film_day.place(word, {str(f): who for f in range(300, 420, 3)}, 3, 960, 540)
    for _, box in places.values():
        assert box[0] >= 0 and box[1] >= 0 and box[2] <= 1 and box[3] <= 1
        assert not any(covered(box, them) for them in [who["her"], *who["faces"]] if them)
    assert not covered(places["words"][1], places["picture"][1])
    if not who["her"]:
        assert places["words"][1][1] > 0.7, "with nobody there, the words stay at the bottom"


def test_the_words_about_the_fish_stay_long_enough_to_read():
    for day in [the_day(), *DAYS]:
        assert sum(w["until"] - w["from"] for w in film_day.plan(day)["words"] if "A fish from a friend. We sent this one as a test." in w["text"]) >= 30


def test_the_next_room_is_not_told_as_if_the_fish_came_there():
    said = [(w["from"], w["until"], w["text"]) for w in film_day.plan(the_day())["words"] if w["from"] >= 600][:2]
    assert said == [(600, 630, "A fish from a friend. We sent this one as a test. She chirps."), (630, 657, "She flies into the corridor.")]
    for day in DAYS:
        fish = next(e["step"] for e in day["events"] if e["what"] == "fish")
        day = {**day, "events": sorted([*day["events"], event(fish + 9, "room", room=2, name="bath")], key=lambda e: e["step"])}
        assert not any("fish from" in w["text"] and "bath" in w["text"] for w in film_day.plan(day)["words"])


def test_the_words_never_cover_the_dock_she_lands_on():
    pytest.importorskip("PIL")
    dock, word = [0.6, 0.7, 0.8, 0.88], {"from": 100, "until": 140, "text": film_day.tell(event(9, "dock", battery=0.18))}
    seen = {"her": [0.55, 0.05, 0.75, 0.3], "faces": [], "bodies": [], "dock": dock}
    assert not covered(film_day.place(word, {str(f): seen for f in range(300, 420, 3)}, 3, 960, 540)["words"][1], dock)


def test_pretend_eyes_never_show_a_picture():
    assert all("sees" not in w for w in film_day.plan(make_day(10000))["words"])


def test_the_words_are_on_the_right_pictures_and_the_film_has_sound(tmp_path, monkeypatch):
    pytest.importorskip("PIL.Image")
    day = make_day(10000)
    film = film_day.plan(day)
    a, _ = film["shots"][0]
    film["shots"] = [[a, a + 60]]
    film["words"] = [w for w in film["words"] if w["from"] < a + 60][:1]
    (tmp_path / "who.json").write_text(json.dumps({"kept": True}))
    (tmp_path / "film.proof.txt").write_text("shows: Simulator.")
    for frame in range(a * 3, (a + 60) * 3):
        wall((640, 360)).save(tmp_path / f"{frame:04d}.png")
    shown = [np.asarray(p)[:320].max() > 200 for p in film_day.pictures(day, film, tmp_path, tmp_path)]
    word = film["words"][0]
    assert shown[:180] == [word["from"] * 3 <= f < min(word["until"], a + 60) * 3 for f in range(a * 3, (a + 60) * 3)]
    assert len(shown) == 180 + 16 * film_day.FPS and all(shown[180:])
    for thing, name, stand_in in ((film_day, "load", (day, film)), (film_day, "check_pictures", None), (film_day.film_words, "in_git", True)):
        monkeypatch.setattr(thing, name, lambda *_, said=stand_in: said)
    monkeypatch.setitem(sys.modules, "home_day", types.SimpleNamespace(lies=lambda _: []))
    film_day.make(tmp_path / "day.json", tmp_path, tmp_path / "film.mp4")
    assert (tmp_path / "film.mp4.proof.txt").read_text(encoding="utf-8").startswith("made by: ")
    asked = ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,nb_frames", "-of", "json", str(tmp_path / "film.mp4")]
    streams = {s["codec_type"]: s for s in json.loads(subprocess.run(asked, check=True, capture_output=True, text=True).stdout)["streams"]}
    assert int(streams["video"]["nb_frames"]) == len(shown) and "audio" in streams
