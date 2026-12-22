from power import trip


def test_turning_costs_what_forward_does_and_floating_still_lasts_longest():
    assert trip([1] * 600) == trip(["left"] * 600) and trip(["idle"] * 600)[1] > 3 * trip(["forward"] * 600)[1]
