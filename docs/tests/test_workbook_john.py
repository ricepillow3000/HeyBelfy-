import pathlib
import re

MINE = pathlib.Path(__file__).resolve().parents[1] / "workbook-john.md"


def _section(text, n):
    return text.split(f"## {n} ", 1)[1].split("\n## ", 1)[0]


def test_my_answers_for_01_and_18_are_filled_in():
    assert MINE.exists(), "put John's own answers in docs/workbook-john.md, apart from Claude's drafts"
    text = MINE.read_text(encoding="utf-8")
    eighteen = _section(text, "18")
    for q in ("18.1", "18.2", "18.3", "18.4"):
        line = next((l for l in eighteen.splitlines() if q in l), "")
        assert line and "TBD" not in line, f"{q} should hold John's answer"
    assert re.search(r"companion", _section(text, "01"), re.I), "01 should say Belfy is a companion"


def test_my_answers_stay_cozy_not_medical():
    text = MINE.read_text(encoding="utf-8")
    assert not re.search(r"therap|anxiety|depress|diagnos|\btreats?\b|\bcures?\b|clinical", text, re.I), \
        "keep it cozy: no medical claims"


def test_belfys_personality_is_my_four_traits():
    text = MINE.read_text(encoding="utf-8")
    assert "## 02 " in text, "add section 02 (personality) to docs/workbook-john.md"
    two = _section(text, "02")
    for trait in ("curious", "cheerful", "gentle", "tsundere"):
        assert trait in two.lower(), f"02 should name John's trait: {trait}"


def test_belfys_room_is_filled_in():
    text = MINE.read_text(encoding="utf-8")
    assert "## 03 " in text, "add section 03 (Belfy's room) to docs/workbook-john.md"
    three = _section(text, "03")
    for item in ("03.1", "03.2", "03.3", "03.4", "03.5"):
        assert item in three, f"03 is missing {item}"
    for thing in ("bed", "desk", "nest", "lamp", "window", "plant", "ball"):
        assert thing in three.lower(), f"03.2 should list the {thing}"
    assert "TBD" not in three


def test_belfys_voice_is_hums_only():
    text = MINE.read_text(encoding="utf-8")
    assert "## 04 " in text, "add section 04 (Belfy's voice) to docs/workbook-john.md"
    four = _section(text, "04")
    for item in ("04.1", "04.2", "04.3", "04.4", "04.5"):
        assert item in four, f"04 is missing {item}"
    assert "hum" in four.lower(), "John picked hums for Belfy's voice"
    assert not re.search(r"seal noise|chirp|\"Bel", four, re.I), "John said just humming: no seal noises, chirps or Bel/Fy words"
    assert "TBD" not in four


def test_her_hums_are_never_annoying():
    four = _section(MINE.read_text(encoding="utf-8"), "04")
    assert "Nezuko" in four, "John's inspiration for the hums: like Nezuko, only hums"
    assert "never nonstop" in four, "write down the not-annoying rule: short hums, never nonstop"


def test_phone_free_mornings_is_filled_in():
    text = MINE.read_text(encoding="utf-8")
    assert "## 12 " in text, "add section 12 (phone-free mornings) to docs/workbook-john.md"
    twelve = _section(text, "12")
    for item in ("12.1", "12.2", "12.3", "12.4", "12.5"):
        assert item in twelve, f"12 is missing {item}"
    assert "hum" in twelve.lower() and "8-bit" not in twelve, "the win sound is her proud hum tune now"


def test_quests_routines_and_app_are_filled_in():
    text = MINE.read_text(encoding="utf-8")
    assert "## 13 " in text, "add section 13 (quests, routines & app) to docs/workbook-john.md"
    thirteen = _section(text, "13")
    for item in ("13.1", "13.2", "13.3", "13.4", "13.5"):
        assert item in thirteen, f"13 is missing {item}"
    for phrase in ("facial expressions", "Pomodoro", "own hum", "app", "later"):
        assert phrase in thirteen, f"13 should mention: {phrase}"
    assert "stays on" in thirteen, "13.1 should say her camera footage stays on the device"
    assert "TBD" not in thirteen


def test_my_real_morning_is_in_12_1():
    text = MINE.read_text(encoding="utf-8")
    twelve = _section(text, "12")
    assert "15 minutes" in twelve, "12.1 should say I scroll about 15 minutes after waking"
    assert "back to sleep" in twelve, "12.1 should say I often go back to sleep"
    assert "not answered yet" not in text, "replace every 'not answered yet' in docs/workbook-john.md with John's answer"


def test_her_brain_memory_and_limits_keep_the_camera_on_with_no_light():
    text = MINE.read_text(encoding="utf-8")
    assert "## 05 " in text, "add section 05 (Belfy's brain, memory & boundaries) to docs/workbook-john.md"
    five = _section(text, "05")
    for item in ("05.1", "05.2", "05.3", "05.4", "05.5"):
        assert item in five, f"05 is missing {item}"
    assert "camera is on by default" in five, "05.5 should say her camera is on by default"
    assert "no camera light" in five, "05.5 should say there is no camera light"
    for gone in ("off by default", "light on", "light shows"):
        assert gone not in five, f"05 still says '{gone}': John wants her camera on with no light"
    thirteen = _section(text, "13")
    assert "05.5" in thirteen, "13.1 should point to 05.5 so 13 doesn't contradict 05"
    assert "once I turn her camera on" not in thirteen, "13.1 should not say I have to turn her camera on"
    assert "TBD" not in five


def test_13_points_to_05_5_inside_the_sentence():
    thirteen = _section(MINE.read_text(encoding="utf-8"), "13")
    assert ". (see 05.5)" not in thirteen, "put (see 05.5) before the period: 'uploaded (see 05.5).'"


def test_how_belfy_learns_keeps_face_data_private_and_limits_locked():
    text = MINE.read_text(encoding="utf-8")
    assert "## 06 " in text, "add section 06 (learning & model training) to docs/workbook-john.md"
    six = _section(text, "06")
    for item in ("06.1", "06.2", "06.3", "06.4", "06.5"):
        assert item in six, f"06 is missing {item}"
    assert "never shared" in six, "06.4 should say my face data is never shared"
    three = next(l for l in six.splitlines() if "06.3" in l)
    assert re.search(r"\bare locked\b", three) and "unlocked" not in three, "06.3 should say her limits are locked"
    assert "rule-following" in six, "06.5 should compare her against a simple rule-following robot"
    assert "TBD" not in six


def test_06_says_what_is_real_today_and_what_is_planned():
    six = _section(MINE.read_text(encoding="utf-8"), "06")
    assert "trains in my Godot room" not in six, "06.2: today she trains in the Python room (sim/python); Godot comes later"
    assert "Python room" in six, "06.2: say she trains in the Python room today (sim/python)"
    assert "random" in six, "06.5: today evaluate.py compares her against random moves; say so"
    assert "not built yet" in six, "06.5: the rule-following robot is planned (roadmap, 15 Feb 2027); say it's not built yet"
    assert "Old versions are kept" not in six, "06.5: train.py overwrites belfy_ppo each run; say to save a copy first"
    assert "save a copy" in six, "06.5: tell me to save a copy of the old model before training again"


def test_06_marks_seeing_me_humming_and_no_fly_zones_as_planned():
    six = _section(MINE.read_text(encoding="utf-8"), "06")
    two = next(l for l in six.splitlines() if "06.2" in l)
    three = next(l for l in six.splitlines() if "06.3" in l)
    assert "where I am, and where her nest is" not in two, "06.2: the Python room doesn't see me yet (belfy_env.py)"
    assert "push, turn and hum" not in two, "06.2: today she has 5 moves and no hum (belfy_env.py)"
    assert "Seeing where I am and humming are planned" in two, "06.2: say seeing me and humming are planned"
    assert "no-fly zones are locked" not in three, "06.3: the Python room has no no-fly zones yet, only a speed cap and walls"
    assert "No-fly zones are planned" in three, "06.3: say no-fly zones are planned"
    today = three.split("Today: ")[-1].split(". ")[0]
    assert "Today: " in three and not re.search(r"\bme\b|\bhum", today), \
        "06.3: today belfy_env.py rewards only nearing her nest, landing gently, and costs walls and time"
    assert "Reaching me, comforting me and humming too much are planned" in three
