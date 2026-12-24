"""Does sensor.py say what the real VL53L1X says? The published numbers here are typed in from the papers, not from sensor.py. SENSOR.md has the links."""
import json
import math
import pathlib
import re
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sensor

FIRMWARE = HERE.parents[2] / "hardware" / "prototype-1" / "firmware" / "belfy_pico" / "belfy_pico.ino"
BODY = HERE.parent / "real_body" / "body.json"
STATUS = {"RangeValid": 0, "SigmaFail": 1, "SignalFail": 2, "RangeValidMinRangeClipped": 3, "OutOfBoundsFail": 4, "HardwareFail": 5,
          "RangeValidNoWrapCheckFail": 6, "WrapTargetFail": 7, "XtalkSignalFail": 9, "MinRangeFail": 13, "None": 255}
ST_LIMIT = 1000.0
ST_REACH = {(0.88, 0): 3.60, (0.54, 0): 3.40, (0.17, 0): 1.70, (0.88, 50): 1.66, (0.54, 50): 1.54, (0.17, 50): 1.14, (0.88, 200): 0.73, (0.54, 200): 0.69, (0.17, 200): 0.68}
JANS_NOISE_MM = {(0.73, 0.5): 1.56, (0.73, 1.0): 1.62, (0.73, 1.6): 2.48, (0.73, 2.0): 3.41, (0.73, 2.4): 4.53, (0.73, 2.6): 5.15,
                 (0.23, 0.5): 1.5, (0.23, 0.8): 2.14, (0.23, 1.0): 2.59, (0.23, 1.2): 3.25, (0.23, 1.4): 3.94}
JANS_DARK_SQUARE_MM = {1250: 251, 1500: 1131, 1750: 1654, 2000: 1933, 2250: 2178, 2500: 2438}
JANS_DARK_BOARD = 1.94 / 25 * 0.73
LAB_LIGHT = 1.44


def typical(**changes):
    return sensor.TYPICAL._replace(**changes)


def wall(metres, shine=0.8, chip=None, square=1.0):
    return sensor.mix(np.array([metres]), np.array([square]), np.array([shine]), np.ones(1), chip or typical())


def two(near, share, far, chip=None, near_shine=0.5, far_shine=0.8):
    return sensor.mix(np.array([near, far]), np.ones(2), np.array([near_shine, far_shine]), np.array([share, 1 - share]), chip or typical())


def nose(at=(2.5, 2.0), way=math.pi, r=0.0, room=(5.0, 4.0), boxes=(), shine=0.8, chip=None):
    boxes = np.array(boxes, float).reshape(-1, 4)
    return sensor.look(*at, way, r, np.array(room), boxes, np.broadcast_to(np.asarray(shine, float), 4 + len(boxes)).copy(), chip or typical())


def reach(shine, chip):
    return max((m for m in np.arange(0.05, 6, 0.01) if wall(m, shine, chip)[0] in (0, 4)), default=0.0)


def test_every_status_reaches_her_the_way_the_firmware_passes_it_on():
    switch = re.search(r"switch \(tof\[i\]\.ranging_data\.range_status\) \{(.*?)\n    \}", FIRMWARE.read_text(encoding="utf-8"), re.DOTALL).group(1)
    stored, waiting = {}, []
    for name, what in re.findall(r"case VL53L1X::(\w+):(?:\s*distMm\[i\] = (\w+); break;)?", switch):
        waiting.append(name)
        if what:
            stored.update(dict.fromkeys(waiting, what))
            waiting = []
    assert stored["RangeValid"] == "mm" and stored["SignalFail"] == "9999"
    for name, number in STATUS.items():
        expected = {"mm": 1.234, "9999": 9.999, None: 0.0}[stored.get(name)]
        assert sensor.passed_on(number, 1.234) == expected, name


@pytest.mark.parametrize(("setup", "published"), ST_REACH.items())
def test_reach_matches_st_table_18_within_15_percent(setup, published):
    shine, light = setup
    assert reach(shine, typical(light=light, least=ST_LIMIT)) == pytest.approx(published, rel=0.15)


def test_medium_mode_stops_at_st_table_5():
    far = [m for m in np.arange(2.0, 4, 0.01) if wall(m, 0.88, typical(least=ST_LIMIT))[0] == 0]
    assert max(far) == pytest.approx(2.90, abs=0.03)
    assert wall(3.1, 0.88, typical(least=ST_LIMIT))[0] == STATUS["OutOfBoundsFail"]


@pytest.mark.parametrize(("setup", "published"), JANS_NOISE_MM.items())
def test_wobble_matches_the_500_reading_lab_test_within_a_third(setup, published):
    shine, metres = setup
    status, _, wobble = wall(metres, shine, typical(light=LAB_LIGHT, least=ST_LIMIT))
    assert status == 0
    assert 1000 * wobble == pytest.approx(published, rel=1 / 3)


def test_wobble_at_3_1_m_matches_sts_own_figure_it_was_never_fitted_to():
    signal = sensor.PHOTONS * 0.54 / 3.1 ** 2
    assert 1000 * sensor.wobble_m(signal, sensor.FLOOR) == pytest.approx(5.0, rel=1 / 3)


@pytest.mark.parametrize(("background_mm", "published_mm"), JANS_DARK_SQUARE_MM.items())
def test_a_dark_square_a_metre_before_a_wall_reads_what_the_lab_read(background_mm, published_mm):
    """At 1500 mm the square fills about half her view, so a small slip in its size moves the reading most."""
    far = background_mm / 1000
    near = far - 1
    side = math.sqrt(2) * near * math.tan(math.radians(13.5))
    share = min(1, 0.13 / side) * min(1, 0.135 / side)
    status, metres, _ = two(near, share, far, typical(light=LAB_LIGHT, least=ST_LIMIT, gain=-0.01), near_shine=JANS_DARK_BOARD, far_shine=0.73)
    assert status == 0
    assert 1000 * metres == pytest.approx(published_mm, rel=0.15 if background_mm == 1500 else 0.04)


def test_sun_on_a_wall_blinds_her_near_the_13_cm_a_hobby_test_saw():
    full_sun = 79 * 56.7 / 0.58 * 0.88 / 0.73
    assert reach(0.88, typical(light=full_sun, least=ST_LIMIT)) == pytest.approx(0.13, abs=0.03)


def test_a_thin_arm_before_a_wall_is_mostly_lost_in_the_wall():
    assert wall(0.33, 0.5)[1] == pytest.approx(0.33)
    assert two(0.33, 0.02, 2.0)[1] > 0.9
    readings = [two(0.33, share, 2.0)[1] for share in (0.001, 0.01, 0.05, 0.2, 0.5, 1.0)]
    assert readings == sorted(readings, reverse=True)
    assert two(0.33, 0.05, 2.0, near_shine=0.05)[1] > two(0.33, 0.05, 2.0, near_shine=0.9)[1]


def test_a_reading_is_never_outside_what_is_in_her_view():
    rng = np.random.default_rng(7)
    for _ in range(3000):
        far, share = rng.uniform(0.05, 6, 9), rng.dirichlet(np.ones(9))
        status, metres, wobble = sensor.mix(far, rng.uniform(0.1, 1, 9), rng.uniform(0.02, 0.95, 9), share, typical(light=rng.uniform(0, 200)))
        if status == 0:
            assert far.min() - 1e-9 <= metres <= min(far.max(), sensor.GATE_M) + 1e-9
            assert wobble > 0


def test_darker_farther_and_sunnier_never_help():
    for chip in (typical(), typical(light=50.0), typical(strength=0.5)):
        assert reach(0.1, chip) < reach(0.3, chip) < reach(0.9, chip)
        assert reach(0.5, chip._replace(light=chip.light + 100)) < reach(0.5, chip)
        assert reach(0.5, chip._replace(strength=chip.strength / 2)) < reach(0.5, chip)
    assert wall(1.5, 0.3)[2] < wall(1.6, 0.3)[2]
    assert wall(1.4, 0.23, square=0.3)[0] == STATUS["SignalFail"]


def test_sunlight_makes_her_readings_shakier():
    wobbles = [wall(1.0, 0.8, typical(light=light))[2] for light in (0.0, 5.0, 20.0, 50.0)]
    assert wobbles == sorted(wobbles) and wobbles[-1] > 1.5 * wobbles[0]


def test_something_against_her_nose_still_gives_a_number():
    status, metres, wobble = wall(0.0, chip=typical(offset=0.01))
    assert status == 0 and metres == pytest.approx(0.01) and 0 < wobble < 0.01


def test_nothing_in_view_is_open_air_and_dirt_on_the_glass_pulls_her_short():
    assert wall(sensor.NOTHING_M)[0] == STATUS["SignalFail"]
    assert sensor.passed_on(*wall(sensor.NOTHING_M)[:2]) == 9.999
    assert wall(2.0, chip=typical(smudge=0.2))[1] < wall(2.0)[1]


def test_her_own_error_shifts_every_reading_and_a_shaky_chip_wobbles_more():
    _, plain, wobble = wall(2.0)
    assert wall(2.0, chip=typical(offset=0.02))[1] == pytest.approx(plain + 0.02)
    assert wall(2.0, chip=typical(gain=-0.02))[1] == pytest.approx(0.98 * plain)
    assert wall(2.0, chip=typical(jitter=3.0))[2] == pytest.approx(3 * wobble)
    assert sensor.passed_on(*wall(0.05, chip=typical(offset=-0.06))[:2]) == 0


def test_her_view_is_a_square_that_reaches_farther_sideways_when_turned():
    room, nothing = np.array([5.0, 4.0]), np.zeros((0, 4))
    level, turned = typical(), typical(turned=True)
    for degrees, seen_level, seen_turned in ((2, True, True), (8, True, True), (10.5, False, True), (13, False, True), (14.5, False, False)):
        at = 1.5 * math.tan(math.radians(degrees))
        arm = np.array([[0.99, 2.0 + at, 1.0, 2.0 + at + 0.02]])
        for chip, seen in ((level, seen_level), (turned, seen_turned)):
            bare, armed = (sensor.look(2.5, 2.0, math.pi, 0.0, room, boxes, np.full(5, 0.8), chip)[1] for boxes in (nothing, arm))
            assert (armed < bare - 1e-6) == seen, (degrees, chip.turned)


def test_an_arm_8_degrees_aside_counts_for_less_when_turned():
    room, shine = np.array([5.0, 4.0]), np.full(5, 0.8)
    side = np.array([[1.49, 2.14, 1.5, 2.16]])
    level, turned = (sensor.look(2.5, 2.0, math.pi, 0.0, room, side, shine, typical(turned=way))[1] for way in (False, True))
    assert level < turned < 2.4


def test_a_turned_view_narrows_to_a_point_at_its_side_corners():
    def pull(at):
        arm = np.array([[0.99, 2.0 + at, 1.0, 2.0 + at + 0.053]])
        bare, armed = (sensor.look(2.5, 2.0, math.pi, 0.0, np.array([5.0, 4.0]), boxes, np.full(5, 0.8), typical(turned=True))[1] for boxes in (np.zeros((0, 4)), arm))
        return bare - armed
    assert 0 < pull(0.30) < 0.3 * pull(0.03)


def test_a_weak_rim_hides_an_arm_at_the_edge_better():
    room, shine, arm = np.array([5.0, 4.0]), np.full(5, 0.8), np.array([[2.0, 2.06, 2.1, 2.4]])
    even, fading = (sensor.look(2.5, 2.0, math.pi, 0.0, room, arm, shine, typical(edge=edge))[1] for edge in (0.0, 0.6))
    assert even + 0.05 < fading < 2.5


def test_she_measures_from_her_skin_not_from_her_middle():
    for way in (math.pi, 0.7, -2.0):
        skin = 2.5 + 0.35 * math.cos(way), 2.0 + 0.35 * math.sin(way)
        assert nose(way=way, r=0.351)[1] == pytest.approx(nose(at=skin, way=way, r=0.001)[1])
    assert nose(r=0.35)[1] == pytest.approx(nose()[1] - 0.35, abs=0.02)


@pytest.mark.parametrize("way", [math.pi, math.pi - 0.7, math.pi + 1.0])
def test_a_box_reads_like_a_wall_in_the_same_place_from_any_angle(way):
    at_wall, at_box = nose(at=(1.0, 2.0), way=way), nose(at=(2.0, 2.0), way=way, room=(6.0, 4.0), boxes=[(0, 0, 1, 4)])
    np.testing.assert_allclose(at_box, at_wall)
    quarter = way - math.pi / 2
    np.testing.assert_allclose(nose(at=(2.0, 4.0), way=quarter + math.pi, room=(4.0, 5.0)), nose(at=(2.0, 4.0), way=quarter + math.pi, room=(4.0, 6.0), boxes=[(0, 5, 4, 6)]))


def test_each_wall_and_each_box_has_its_own_shine():
    for way, facing in ((math.pi, 0), (0.0, 1), (-math.pi / 2, 2), (math.pi / 2, 3)):
        middle = {"at": (1.0, 1.0), "way": way, "room": (2.0, 2.0)}
        np.testing.assert_allclose(nose(**middle, shine=np.where(np.arange(4) == facing, 0.9, 0.2)), nose(**middle, shine=0.9))
    near_left_far_right = [(0.0, 0.0, 1.5, 2.0), (0.0, 2.0, 0.5, 4.0)]
    even, near_dark, far_dark = (nose(boxes=near_left_far_right, shine=[0.8] * 4 + pair)[1] for pair in ([0.8, 0.8], [0.2, 0.8], [0.8, 0.2]))
    assert far_dark + 0.05 < even < near_dark - 0.05


def test_a_near_thing_hides_what_is_behind_it_and_nothing_behind_her_counts():
    shelf, sofa, behind = (1.4, 0, 1.5, 4), (0.5, 0, 0.8, 4), (3.0, 0, 3.2, 4)
    alone = nose(boxes=[shelf])
    assert alone[1] == pytest.approx(1.0, abs=0.03)
    for boxes in ([shelf, sofa], [sofa, shelf], [shelf, behind], [behind, shelf]):
        np.testing.assert_allclose(nose(boxes=boxes), alone)


@pytest.mark.parametrize(("way", "on_her_left"), [(0.0, (3.2, 2.3, 3.5, 2.6)), (math.pi / 2, (1.9, 2.7, 2.2, 3.0))])
def test_the_second_sensor_will_look_to_her_left_when_it_is_wired(way, on_her_left):
    assert "TOF_ANGLED_SIDE = -1;" in FIRMWARE.read_text(encoding="utf-8")
    aim = math.radians(json.loads(BODY.read_text(encoding="utf-8"))["sensor2_left_deg"]["value"])
    second, nose_only, wrong_side = (nose(way=way + turn, boxes=[on_her_left])[1] - nose(way=way + turn)[1] for turn in (aim, 0.0, -aim))
    assert second < -0.3
    assert nose_only == wrong_side == 0


def test_her_chip_still_looks_as_long_and_as_far_as_the_lab_chip_did():
    code = FIRMWARE.read_text(encoding="utf-8")
    assert re.findall(r"setDistanceMode\(VL53L1X::(\w+)\)", code) == ["Medium"]
    assert re.findall(r"setMeasurementTimingBudget\((\d+)\)", code) == ["33000"]
    assert re.findall(r"startContinuous\((\d+)\)", code) == ["40"]


def test_the_walls_are_one_paint_and_everything_else_has_its_own():
    shine = sensor.shines(np.random.default_rng(2), 3, 200)
    assert len(shine) == 4 + 3 + 200 and len(set(shine[:7])) == 1 and len(set(shine[7:])) == 200
    walls = [sensor.shines(np.random.default_rng(k), 0, 0)[0] for k in range(300)]
    for name, got in (("paint", walls), ("things", shine[7:])):
        low, high = sensor.NUMBERS[name].value
        assert low <= min(got) < low + 0.1 and high - 0.1 < max(got) <= high


def test_a_flat_look_down_a_room_sees_the_wall_and_misses_a_chair_leg():
    room, shine = np.array([5.0, 4.0]), np.full(5, 0.8)
    nothing, leg = np.zeros((0, 4)), np.array([[1.98, 1.9, 2.0, 1.92]])
    status, clear, _ = sensor.look(3.0, 2.0, math.pi, 0.0, room, nothing, shine, typical())
    assert status == STATUS["OutOfBoundsFail"]
    status, clear, _ = sensor.look(2.5, 2.0, math.pi, 0.0, room, nothing, shine, typical())
    assert status == 0 and clear == pytest.approx(2.5, abs=0.06)
    status, with_leg, _ = sensor.look(2.5, 2.0, math.pi, 0.0, room, leg, shine, typical())
    assert status == 0 and 0.6 < with_leg < clear


def test_each_trip_draws_a_new_chip_inside_its_ranges():
    rng = np.random.default_rng(1)
    chips = [sensor.draw(rng) for _ in range(500)]
    assert len(set(chips)) == 500
    for name, (low, high) in sensor.RANGES.items():
        got = [getattr(c, name) for c in chips]
        assert low <= min(got) < low + 0.2 * (high - low) and high - 0.2 * (high - low) < max(got) <= high, name
    assert np.median([c.light for c in chips]) == pytest.approx(math.sqrt(math.prod(sensor.RANGES["light"])), rel=0.3)
    assert sensor.draw(np.random.default_rng(3)) == sensor.draw(np.random.default_rng(3))


def test_every_number_says_where_it_came_from():
    for name, number in sensor.NUMBERS.items():
        assert number.kind in ("measured by others", "worked out", "guess"), name
        assert len(number.source) > 20, name
    assert set(sensor.RANGES) | {"least", "turned"} == set(sensor.Chip._fields)
    rows = [[cell.strip() for cell in line.split("|")] for line in (HERE / "SENSOR.md").read_text(encoding="utf-8").splitlines()]
    assert {row[1]: row[3] for row in rows if len(row) == 6 and row[1] in sensor.NUMBERS} == {name: number.kind for name, number in sensor.NUMBERS.items()}
