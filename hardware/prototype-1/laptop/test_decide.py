from decide import HOLD_M, LOST_S, FaceLock, turn_for


def test_face_on_the_left_means_turn_left():
    assert turn_for(0.3) < 0
    assert turn_for(-0.3) > 0
    assert turn_for(0.0) == 0


def test_turn_never_goes_past_full():
    assert turn_for(5) == -1.0
    assert turn_for(-5) == 1.0


def test_idle_and_manual_are_left_alone():
    lock = FaceLock()
    assert lock.step("idle", (0.0, 2.0), 0) is None
    assert lock.step("manual", (0.0, 2.0), 0) is None


def test_far_face_dead_ahead_goes_forward_at_top_speed():
    cmd = FaceLock().step("search", (0.0, 2.0), 0)
    assert cmd["go"] == "approach" and cmd["x"] == 0 and cmd["speed"] == 0.6


def test_side_face_goes_slower_while_turning():
    cmd = FaceLock().step("approach", (0.2, 2.0), 0)
    assert cmd["x"] < 0 and cmd["speed"] < 0.6


def test_close_face_holds():
    assert FaceLock().step("approach", (0.0, HOLD_M - 0.1), 0)["go"] == "hold"


def test_short_loss_keeps_turning_toward_last_face():
    lock = FaceLock()
    lock.step("approach", (0.2, 2.0), 0)
    cmd = lock.step("approach", None, LOST_S - 0.5)
    assert cmd["go"] == "hold" and cmd["x"] < 0


def test_long_loss_goes_back_to_search():
    lock = FaceLock()
    lock.step("approach", (0.0, 2.0), 0)
    assert lock.step("approach", None, LOST_S + 0.1) == {"go": "search"}


def test_searching_with_no_face_says_nothing():
    assert FaceLock().step("search", None, 0) is None
