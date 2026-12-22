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
