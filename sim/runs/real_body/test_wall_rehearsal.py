import json
import math
import pathlib
import sys

import pytest

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]

import wall_rehearsal
from flight import DISPLACED
from wall_rehearsal import (
    AIRS,
    STARTS_CM,
    Balloon,
    build,
    fly,
    score,
    summary,
    turn_side,
)

SEEDS = range(48600, 48630)
FRONT, REAR = (0, 1), (2, 3)


@pytest.mark.parametrize("front_cm, touched, passed, closest, backed_off", [
    pytest.param([80] * 5, False, False, 80, 0, id="never moved"),
    pytest.param([40] * 5, False, False, 40, 0, id="never moved from 40 cm"),
    pytest.param([120, 70, 80], False, True, 70, 10, id="backed off 10 cm"),
    pytest.param([120, 70, 79], False, False, 70, 9, id="backed off 9 cm"),
    pytest.param([80, 0, 30], True, False, 0, 30, id="touched then backed off"),
    pytest.param([40, 45, 50], False, True, 40, 10, id="started at 40 cm"),
    pytest.param([80, 60, 75, 50, 52], False, True, 50, 15, id="crept closer again after backing off"),
    pytest.param([120, 60], False, False, 60, 0, id="only came closer"),
])
def test_the_score_of_a_try(front_cm, touched, passed, closest, backed_off):
    assert score(front_cm, touched, False) == {
        "passed": passed, "closest_cm": closest, "backed_off_cm": backed_off, "touched": touched, "hard": False}


def test_backing_off_before_she_came_under_90_cm_does_not_count():
    assert not score([150, 95, 110], False, False)["passed"]
    assert not score([150, 95, 110, 85, 90], False, False)["passed"]


def moved_cm(seed, air, way, pair, quick=0.35):
    balloon = Balloon(seed, air, 150)
    for k in range(1000):
        phase = (0.175 + 0.012 * k) % 1
        stroke = 1 - 2 * phase / quick if phase < quick else 2 * (phase - quick) / (1 - quick) - 1
        us = [1500] * 4
        for flap in pair:
            us[flap] += round((-1) ** flap * way * 240 * stroke)
        balloon.move(us, 0.01)
    return 150 - balloon.front_cm


@pytest.mark.parametrize("air", AIRS)
def test_only_the_front_pair_of_flaps_moves_her(air):
    assert moved_cm(SEEDS[0], air, 1, REAR) == pytest.approx(0, abs=1e-6)
    assert moved_cm(SEEDS[0], air, 1, FRONT) > 1


@pytest.mark.parametrize("air", AIRS)
def test_backward_flaps_never_push_harder_than_forward_ones(air):
    for seed in SEEDS:
        ahead, back = moved_cm(seed, air, 1, FRONT), -moved_cm(seed, air, -1, FRONT)
        assert 0 < back <= ahead + 1e-6, seed


@pytest.mark.parametrize("air", AIRS)
def test_a_quicker_push_moves_her_farther(air):
    assert moved_cm(SEEDS[0], air, 1, FRONT, quick=0.25) > 1.3 * moved_cm(SEEDS[0], air, 1, FRONT)


def turning(balloon, seconds):
    """Her spin after every 0.01 s of flapping one side ahead and the other back at full power."""
    spins = []
    for k in range(round(seconds * 100)):
        phase = (0.175 + 0.012 * k) % 1
        stroke = 1 - 2 * phase / 0.35 if phase < 0.35 else 2 * (phase - 0.35) / 0.65 - 1
        balloon.move([1500 + round(400 * stroke)] * 2, 0.01)
        spins.append(balloon.spin)
    return spins


@pytest.mark.parametrize("air", AIRS)
def test_a_weak_belfy_also_turns_weakly(air):
    for seed in SEEDS:
        balloon = Balloon(seed, air, 150)
        turning_push = balloon.push_mn / 1000 / 0.6 ** 2 * (1 + balloon.back_share) / 2
        start = turning(balloon, 1 / 1.2)[-1] * 1.2
        assert 0.6 * turning_push * 0.43 / 0.015 < start < 1.05 * turning_push * 0.51 / 0.0085, seed


@pytest.mark.parametrize("air", AIRS)
def test_a_flap_that_pushes_farther_out_turns_her_faster(air):
    tops = {}
    for seed in SEEDS:
        balloon = Balloon(seed, air, 150)
        tops[balloon.lever] = sum(turning(balloon, 60)[-250:]) / 250
    longest = sorted(tops)
    assert sum(tops[lever] for lever in longest[-10:]) > 1.08 * sum(tops[lever] for lever in longest[:10])


def test_she_drags_only_the_air_of_flying_edge_first():
    assert all(1.3 <= Balloon(seed, "square", 150).mass / DISPLACED <= 1.45 for seed in SEEDS)


@pytest.mark.parametrize("air", AIRS)
def test_the_flaps_slow_her_spin_once_not_twice(air):
    tops = sorted(sum(turning(Balloon(seed, air, 150), 100)[-250:]) / 250 for seed in SEEDS)
    assert 0.08 < tops[0] and tops[-1] < 0.17, tops
    assert 0.11 < tops[len(tops) // 2] < 0.15, tops


@pytest.mark.parametrize("turned_deg, thin_m, wide_m", [(0, 0.901, 0.901), (-45, 1.419, 1.232), (45, 1.419, 1.232), (5, 0.906, 0.902)])
def test_the_wide_beam_sees_the_near_side_of_a_slanted_wall(turned_deg, thin_m, wide_m):
    balloon = Balloon(SEEDS[0], "linear", 90.1)
    balloon.heading = math.radians(turned_deg)
    assert balloon.ahead_m() == pytest.approx(thin_m, abs=0.002)
    assert balloon.ahead_m("wide") == pytest.approx(wide_m, abs=0.002)


@pytest.fixture
def practice(tmp_path, monkeypatch):
    """main() with pretend flights and an empty results folder."""
    flown = []

    def pretend(wasm, seed, start_cm, air, beam=None):
        flown.append((seed, start_cm, air, beam))
        return {"seed": seed, "start_cm": start_cm, "air": air, "beam": beam, **score([80, 60, 75], False, False), "nearest_wall_cm": 60, "first_touch": None}
    monkeypatch.setattr(wall_rehearsal, "HERE", tmp_path)
    monkeypatch.setattr(wall_rehearsal, "build", lambda folder, ino: None)
    monkeypatch.setattr(wall_rehearsal, "fly", pretend)
    return tmp_path, flown


def test_both_beams_fly_the_same_bodies(practice, capsys):
    _, flown = practice
    wall_rehearsal.main([])
    assert {beam for *_, beam in flown} == {"thin", "wide"}
    assert sorted(one[:3] for one in flown if one[3] == "thin") == sorted(one[:3] for one in flown if one[3] == "wide")
    printed = capsys.readouterr().out
    assert "thin beam" in printed and "wide beam" in printed


def test_results_name_the_body_and_never_replace_old_ones(practice):
    folder, _ = practice
    wall_rehearsal.main([])
    made, = folder.iterdir()
    assert "two_side_flaps" in made.name
    assert all(json.loads(line)["body_model"] in made.name for line in made.read_text(encoding="utf-8").splitlines())
    before = made.read_bytes()
    with pytest.raises(FileExistsError):
        wall_rehearsal.main([])
    assert made.read_bytes() == before


def test_both_turning_sides_happen():
    assert {turn_side(seed) for seed in SEEDS} == {-1, 1}


def tries(front_cm, wall=None):
    return [{"air": air, "start_cm": start, **score(front_cm, bool(wall), False), "nearest_wall_cm": min(front_cm),
             "first_touch": wall and {"wall": wall}} for air in AIRS for start in STARTS_CM]


def test_flaps_that_do_nothing_are_not_proven():
    assert "NOT proven" in summary(tries([80] * 5), None)
    assert "NOT proven" not in summary(tries([80, 60, 75]), None)


def test_only_the_wall_she_started_facing_shows_the_old_bug():
    assert "does NOT show" not in summary(tries([80, 0], "front"), "old.ino")
    assert "does NOT show" in summary(tries([80, 60], "left"), "old.ino")


@pytest.mark.parametrize("at, speed, wall", [
    ((3.6, 2.0), (1.0, 0.0), "front"), ((0.4, 2.0), (-1.0, 0.0), "back"),
    ((2.0, 3.6), (0.0, 1.0), "left"), ((2.0, 0.4), (0.0, -1.0), "right"),
])
def test_a_touch_names_its_wall(at, speed, wall):
    balloon = Balloon(SEEDS[0], "linear", 150)
    balloon.at, balloon.speed = list(at), list(speed)
    assert balloon.move([1500, 1500], 0.1)[1] == wall
    assert balloon.nearest_wall_cm == pytest.approx(0, abs=1e-6)


@pytest.fixture(scope="module")
def wasm(tmp_path_factory):
    pytest.importorskip("ziglang", reason="CI has no compiler for her real code")
    return build(tmp_path_factory.mktemp("wall_rehearsal"))


@pytest.mark.parametrize("air", AIRS)
def test_her_real_program_turns_her_to_the_side_the_dice_picked(wasm, air):
    left, right = (next(seed for seed in SEEDS if turn_side(seed) == side) for side in (-1, 1))
    one, other = (fly(wasm, seed, 55, air) for seed in (left, right))
    assert one["turned_deg"] < 0 < other["turned_deg"]
    assert min(one["backed_off_cm"], other["backed_off_cm"]) > 0


def test_a_flight_uses_the_beam_it_was_given(wasm):
    thin, wide = (fly(wasm, SEEDS[0], 80, "square", beam) for beam in ("thin", "wide"))
    assert thin["each_second_cm"] != wide["each_second_cm"]


def test_her_battery_rule_is_awake(wasm, monkeypatch):
    fine = fly(wasm, SEEDS[0], 120, "square")
    assert fine.get("battery_v") == pytest.approx(3.62, abs=0.02)
    assert "battery" not in fine["stopped_because"]
    monkeypatch.setattr(wall_rehearsal, "BATTERY_V", 3.41, raising=False)
    assert "battery is flat" in fly(wasm, SEEDS[0], 120, "square")["stopped_because"]
