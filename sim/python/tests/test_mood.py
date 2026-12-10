import belfy_mood as m


def test_pout_rises_12_a_day_and_stops_at_100():
    assert m.pout_after(0, 1) == 12
    assert m.pout_after(0, 365) == 100
    assert m.pout_after(30, -2) == 30


def test_hello_lowers_pout_never_below_zero():
    pout, _ = m.say_hi(5, 15, 0)
    assert pout == 0


def test_forgiveness_grows_only_when_you_came_back():
    forgive = m.FORGIVE_START
    for _ in range(10):
        _, forgive = m.say_hi(50, forgive, 0)
    assert forgive == 15, "spamming hellos should not teach her to forgive faster"
    for _ in range(30):
        _, forgive = m.say_hi(50, forgive, 1)
    assert forgive == 40
    _, once = m.say_hi(50, 15, 365)
    assert once == 17, "one long trip away is one step, not many"


def test_after_a_long_time_one_hello_leaves_her_a_bit_tsundere():
    pout, _ = m.say_hi(100, 40, 30)
    assert pout >= 60


def test_mood_names_cover_every_pout():
    assert m.mood_name(0) == "cheerful"
    assert m.mood_name(19.9) == "cheerful"
    assert m.mood_name(20) == "a little tsundere"
    assert m.mood_name(50) == "very tsundere"
    assert m.mood_name(80) == "max tsundere"
    assert m.mood_name(100) == "max tsundere"


def test_caring_always_wins():
    for vibe in ("tired", "frustrated"):
        assert m.target_for(vibe, 100) == "you"
    assert m.target_for("focused", 0) == "desk"
    assert m.target_for("", 60) == "nest"
    assert m.target_for("", 10) == "you"


def test_no_bad_states():
    names = {m.mood_name(p) for p in range(0, 101)}
    assert not any(bad in n for n in names for bad in ("sick", "sad", "dead", "cry"))


def test_missing_or_broken_save_starts_fresh():
    for text in (None, "", "not json", '{"pout": "lots"}', "[]", '{"pout": null}'):
        state = m.load_state(text, now=1000.0)
        assert state == {"pout": 0.0, "forgive": 15.0, "last_hi": 1000.0}, text


def test_values_out_of_range_are_clamped():
    state = m.load_state('{"pout": 500, "forgive": 3, "last_hi": 900}', now=1000.0)
    assert state == {"pout": 100.0, "forgive": 15.0, "last_hi": 900.0}


def test_a_save_from_the_future_counts_as_now():
    state = m.load_state('{"pout": 10, "forgive": 20, "last_hi": 5000}', now=1000.0)
    assert state["last_hi"] == 1000.0


def test_clock_backwards_counts_as_zero_days():
    assert m.days_between(200.0, 100.0) == 0.0
    assert m.days_between(0.0, 86400.0) == 1.0


def test_huge_or_deeply_nested_save_starts_fresh_not_crash():
    for text in ('{"pout": 1' + "0" * 400 + ', "forgive": 15, "last_hi": 1}', "[" * 100000 + "]" * 100000):
        assert m.load_state(text, now=1000.0)["pout"] == 0.0


def test_max_tsundere_floats_over_anyway():
    assert m.target_for("", 85) == "you", "at 7+ days she says hmph, then floats over anyway"
    assert m.target_for("", 60) == "nest"


def test_each_pout_level_turns_her_face_a_different_amount():
    assert m.turn_away(0) == 0.0
    assert 0.0 < m.turn_away(30) < m.turn_away(60)
    assert m.turn_away(90) == 0.0, "at max tsundere she comes to you, so she faces you"
