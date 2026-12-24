import math

import height
import pytest


def test_she_stays_put_when_nothing_is_off():
    assert height.fly(0, 600)[-1] == 1.0


def test_first_second_is_plain_falling():
    assert 1.9 - height.fly(-1, 1, z=1.9)[-1] == pytest.approx(0.5 * 0.00981 / 0.267, rel=0.03)


def test_steady_speed_matches_the_sum_by_hand():
    assert height.steady(0.1, "line") == pytest.approx(0.000981 / 0.048)
    assert height.steady(0.1, 1.0) == pytest.approx(math.sqrt(0.000981 / (0.6 * 0.38265)), rel=0.001)
    path = height.fly(-0.1, 300, z=99, top=100)
    assert path[-101] - path[-1] == pytest.approx(height.steady(0.1, 0.5), rel=0.01)


def test_square_drag_agrees_with_the_real_2_gram_drops():
    assert height.steady(2, 0.5) == pytest.approx(height.steady(2, "line"), rel=0.05)


def test_up_is_down_upside_down():
    assert height.fly(0.1, 8)[-1] + height.fly(-0.1, 8)[-1] == pytest.approx(2)


def test_she_rides_air_that_goes_up():
    path = height.fly(0, 300, z=0.1, top=100, how="line", air=lambda t: 0.05)
    assert path[-1] - path[-1001] == pytest.approx(0.5, rel=0.01)


def test_warm_air_up_high_stops_her_where_the_grams_match():
    assert height.fly(-0.1, 3000, layer=1, how="line")[-1] == pytest.approx(1 - 0.1 / 0.4745, abs=0.01)


def test_a_wire_holds_her_where_lift_matches_the_hanging_grams():
    assert height.fly(0.55, 3000, wire=1.1, long=2, how="line")[-1] == pytest.approx(0.5, abs=0.005)
    assert height.fly(1.3, 600, wire=1.1, long=1.1)[-1] == 2.0


def test_gas_sums_match_a_cubic_meter_by_hand():
    assert height.liters(36) == pytest.approx(116, abs=1)
    assert height.per_degree(1000) == pytest.approx(4.07, abs=0.01)
    assert height.per_hpa(1000) == pytest.approx(1.18, abs=0.01)
    assert height.per_gram_of_water(1000) == pytest.approx(0.607, abs=0.001)
    assert height.per_percent_helium(1000, True) == pytest.approx(10.34, abs=0.01)
    assert height.per_percent_helium(1000, False) == pytest.approx(-1.65, abs=0.01)


def test_a_wire_on_the_floor_stops_weak_flaps():
    assert height.glide(0.6, 0.65, "line") == pytest.approx(0, abs=1e-6)
    assert height.glide(0.6, 0, "line") == pytest.approx(0.0235, abs=0.0005)


def test_the_fan_holds_her_when_her_lift_drops_half_a_gram():
    path = height.fly(-1.1, 200, fan=height.small_fan(1))
    assert max(abs(z - 1) for z in path[12000:]) < 0.1
