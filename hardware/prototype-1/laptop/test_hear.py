import pytest
from hear import GAP_S, Ears


def quiet_room():
    ears = Ears()
    for t in range(50):
        ears.hear(0.01, t * 0.05)
    return ears


def test_quiet_room_never_calls():
    ears = quiet_room()
    assert not any(ears.hear(0.012, 3 + i * 0.05) for i in range(100))


def test_loud_sound_is_a_call():
    assert quiet_room().hear(0.2, 3.0)


def test_one_call_not_two_in_a_row():
    ears = quiet_room()
    assert ears.hear(0.2, 3.0)
    assert not ears.hear(0.2, 3.0 + GAP_S / 2)
    assert ears.hear(0.2, 3.0 + GAP_S + 0.1)


def test_tiny_sound_in_silent_room_is_not_a_call():
    ears = Ears()
    ears.hear(0.0001, 0)
    assert not ears.hear(0.005, 1)


@pytest.mark.parametrize(("room", "noise", "dip"), [(0.002, 0.025, 0.025), (0.004, 0.025, 0.025), (0.01, 0.06, 0.06),
                                                    (0.002, 0.025, 0.018)])
def test_a_steady_noise_is_one_call_at_most_and_a_real_call_over_it_still_counts(room, noise, dip):
    ears = Ears()
    for i in range(100):
        ears.hear(room, i * 0.05)
    assert sum(ears.hear(dip if i % 50 == 49 else noise, 5 + i * 0.05) for i in range(1200)) == 1
    assert ears.hear(noise * 8, 65)


@pytest.mark.parametrize("pause", [14, 40])
def test_two_real_calls_in_a_row_both_count(pause):
    levels = [0.2] * 16 + [0.01] * pause + [0.2] * 16
    ears = quiet_room()
    assert sum(ears.hear(level, 3 + i * 0.05) for i, level in enumerate(levels)) == 2
