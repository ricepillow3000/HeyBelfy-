"""One bad reading must not turn her around. Two in a row must. Run by firmware_check.sh, next to the repo's own firmware tests."""
import pytest
from test_belfy_pico import CLIPPED, HARDWARE, MIN_RANGE, OUT_OF_RANGE, VALID, still

pytest_plugins = ["test_belfy_pico"]
NOTHING = 255
BAD = [HARDWARE, MIN_RANGE, NOTHING]


@pytest.mark.parametrize("eye", [0, 1])
@pytest.mark.parametrize("bad", BAD)
def test_one_bad_reading_is_skipped_and_she_flies_on(belfy, eye, bad):
    during, after = belfy(f"say wander run 2000 sees {eye} 3000 {bad} run 40 status sees {eye} 3000 {VALID} run 300 status")
    for look in during, after:
        assert (look["escaping"], look["mode"], look["power_left"]) == (False, "wander", 0.4)
        assert (look["forward_mm"], look["angled_mm"]) == (3000, 3000)


@pytest.mark.parametrize("good", [f"3000 {VALID}", f"0 {OUT_OF_RANGE}"])
def test_bad_readings_with_a_good_one_between_them_never_turn_her_around(belfy, good):
    looks = belfy("say wander run 2000 " + f"sees 0 3000 {HARDWARE} run 40 sees 0 {good} run 40 status " * 20)
    assert not any(look["escaping"] for look in looks)


@pytest.mark.parametrize("bad", BAD)
def test_two_bad_readings_in_a_row_back_her_away(belfy, bad):
    look = belfy(f"say wander run 2000 sees 0 3000 {bad} run 80 status")
    assert look["escaping"] is True and look["forward_mm"] == 0


@pytest.mark.parametrize("close", [f"300 {VALID}", f"20 {CLIPPED}", f"0 {VALID}"])
def test_one_real_close_reading_backs_her_away_at_once(belfy, close):
    look = belfy(f"say wander run 2000 sees 0 {close} run 40 status")
    assert look["escaping"] is True


@pytest.mark.parametrize("eye", [0, 1])
@pytest.mark.parametrize("bad", BAD)
def test_a_sensor_that_dies_into_bad_readings_stops_her(belfy, eye, bad):
    before, look = belfy(f"say wander run 2000 status sees {eye} 3000 {bad} run 2000 status")
    assert not still(before)
    assert look["mode"] == "idle" and still(look) and look["tof_ok"][eye] == 0
