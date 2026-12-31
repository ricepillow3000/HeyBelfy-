"""Every robot in here is SIMULATED, with body numbers we picked and hid. It shows desk_hour.py finds them. It says nothing about the real Belfy."""
import json
import math
import os
from functools import partial

import numpy as np
import pytest

import desk_hour

WORLDS = int(os.environ.get("WORLDS", "8"))
SKIN = 2 * 1.3 * 0.6 * 3.87 * math.sqrt(1.5e-5) * 0.27124332570556825**4


def hide(rng):
    """A robot that follows fly.cu's own rules, in a room with real weather, up to 2,000 m above the sea."""
    ranges = {"cda": (0.08, 0.37), "crawl": (0, 0.02), "inertia": (0.004, 0.008), "yaw": (1, 8), "wind": (0.005, 0.06), "dragged": (0.35, 0.55),
              "pure": (0.95, 1), "litres": (95, 120), "foil": (50, 66), "celsius": (17, 27), "sea_hpa": (995, 1030), "metres": (0, 2000)}
    robot = {name: rng.uniform(*ends) for name, ends in ranges.items()}
    robot["zeros"] = rng.choice([0.0, 0.0003, 0.002, 0.01])
    robot["hpa"] = robot["sea_hpa"] * (1 - 2.25577e-5 * robot["metres"]) ** 5.25588
    robot["air_kg_m3"] = robot["hpa"] * 100 / (287.05 * (robot["celsius"] + 273.15))
    robot["mass"] = 1.2 * robot["litres"] / 1000 * (1 + robot["dragged"])
    return robot


def film(robot, rng, kind, way, seconds, push, draft=0.003, rule=1.5, hand=0):
    """She's let go at 0 s. Before that a hand holds her and speeds her up for `hand` seconds."""
    step, wind = 0.05, robot["wind"] * np.array([0.8, 0.6]) + rng.normal(0, draft, 2)
    ahead = np.array([math.cos(way), math.sin(way)])
    place, speed, angle, spin = -0.5 * ahead, push * ahead * (kind == "glide"), way, push * math.copysign(1, math.cos(way)) * (kind == "spin")
    slows = robot["yaw"] * SKIN / robot["inertia"] * abs(push) ** (1.5 - rule)
    rows = []
    for k in range(-int(hand / step), int(seconds / step)):
        to_go = push * hand / 2 * (1 - (1 + k * step / hand) ** 2) if k < 0 else 0
        if k % 4 == 0 and rng.random() > 0.2:
            spot, turned = place - to_go * ahead * (kind == "glide"), angle - to_go * math.copysign(1, math.cos(way)) * (kind == "spin")
            rows.append((k * step, *(spot + rng.normal(0, 0.005, 2)), turned + rng.normal(0, 0.02)))
        if k < 0:
            continue
        felt = speed - wind
        size = math.hypot(*felt)
        speed = speed - step * 0.6 * robot["cda"] * 0.045 / (0.045 + robot["crawl"]) * (size + robot["crawl"]) * felt / robot["mass"]
        spin -= step * slows * abs(spin) ** (rule - 1) * spin
        place, angle = place + step * speed, angle + step * spin
    return kind, np.array(rows)


def measure(robot, rng, rule=1.5, draft=0.003, hands=False):
    gas = 28.96 * (1 - robot["pure"]) + 4.0026 * robot["pure"]
    lift = robot["air_kg_m3"] * robot["litres"] * (1 - gas / 28.96) - robot["foil"]
    mug = [300 + rng.integers(50) for _ in range(3)]
    looks = 9000
    notes = {"zeros": {"looks": looks, "zeros": int(rng.binomial(7500, robot["zeros"]) * looks / 7500), "minutes": 5},
             "air": {"celsius": round(robot["celsius"], 1), "sea_hpa": round(robot["sea_hpa"]), "metres_above_sea": round(robot["metres"], -1)},
             "mug_g": [[int(m), round(m - lift + rng.normal(0, 0.5))] for m in mug], "empty_balloons_g": round(robot["foil"])}
    held = partial(rng.uniform, 1, 4) if hands else int
    runs = [film(robot, rng, "glide", i * math.pi, 12, rng.uniform(0.08, 0.14), draft, hand=held()) for i in range(6)]
    runs += [film(robot, rng, "spin", i * math.pi, 60, rng.uniform(0.4, 0.7), rule=rule, hand=held()) for i in range(4)]
    return notes, runs


def one_long_film(runs, monkeypatch):
    """What the phone on the floor would see if every push and twist was in one film, and the notes that go with it. Only the drawing of the dots is skipped."""
    pictures, films, now = [], [], 0
    for kind, rows in runs:
        now += 10
        films.append([kind, "long.mp4", now, now + (12 if kind == "glide" else 60)])
        for t, x, y, angle in rows:
            ahead, up = 0.15 * math.cos(angle), 0.15 * math.sin(angle)
            dots = [480 + 583 * (x + ahead), 270 - 583 * (y + up), 480 + 583 * (x - ahead), 270 - 583 * (y - up)]
            pictures.append((now + t, np.broadcast_to(dots, (540, 960, 4))))
        now = films[-1][3]
    monkeypatch.setattr(desk_hour.fit_flight, "pictures", lambda path: iter(pictures))
    monkeypatch.setattr(desk_hour.fit_flight, "dots", lambda frame: frame[0, 0])
    return {"films": films, "dots_cm": 30}


@pytest.mark.parametrize("hands", [False, True], ids=["let go at once", "1 to 4 s of hand first"])
def test_it_finds_the_hidden_numbers_about_95_times_in_100(hands, monkeypatch):
    inside = dict.fromkeys(("zeros", "mass", "cda", "yaw", "air"), 0)
    for seed in range(WORLDS):
        rng = np.random.default_rng(seed)
        robot = hide(rng)
        notes, runs = measure(robot, rng, hands=hands)
        found = desk_hour.answers(notes, desk_hour.load(one_long_film(runs, monkeypatch)))
        assert found["turning rule"] == desk_hour.OURS
        for name in inside:
            low, high = found[name][:2]
            inside[name] += low - 1e-12 <= robot[{"air": "wind"}.get(name, name)] <= high
    print("SIMULATED:", {name: f"{n} of {WORLDS}" for name, n in inside.items()})
    assert min(inside.values()) >= 0.88 * WORLDS - 1, inside


def test_the_same_lift_in_thin_mountain_air_means_a_bigger_balloon():
    notes = {"air": {"celsius": 20, "sea_hpa": 1013, "metres_above_sea": 0}, "mug_g": [[300, 247]] * 3, "empty_balloons_g": 60}
    low = desk_hour.answers(notes, [])["mass"][0]
    thin = notes | {"air": {"celsius": 20, "sea_hpa": 1013, "metres_above_sea": 1600}}
    assert desk_hour.answers(thin, [])["mass"][0] == pytest.approx(low * 1.213, rel=0.01)


def test_a_lift_we_can_do_by_hand():
    notes = {"air": {"celsius": 20.95, "sea_hpa": 1013.25, "metres_above_sea": 0}, "mug_g": [[300, 247]] * 3, "empty_balloons_g": 60}
    low, high = desk_hour.answers(notes, [])["mass"][:2]
    assert low == pytest.approx(0.180, abs=0.003) and high == pytest.approx(0.208, abs=0.004)


def test_no_zeros_is_a_small_range_and_never_a_plain_0():
    low, high = desk_hour.answers({"zeros": {"looks": 9000, "zeros": 0, "minutes": 5}}, [])["zeros"][:2]
    assert low < 1e-5 and 0.0002 < high < 0.0005


@pytest.mark.parametrize("wrong", [{"celsius": 72}, {"sea_hpa": 29.92}])
def test_fahrenheit_and_inches_are_refused(wrong):
    notes = {"air": {"celsius": 20, "sea_hpa": 1013, "metres_above_sea": 0} | wrong, "mug_g": [[300, 247]] * 3, "empty_balloons_g": 60}
    with pytest.raises(SystemExit):
        desk_hour.answers(notes, [])


def test_swapped_mug_numbers_are_refused():
    notes = {"air": {"celsius": 20, "sea_hpa": 1013, "metres_above_sea": 0}, "mug_g": [[247, 300]] * 3, "empty_balloons_g": 60}
    with pytest.raises(SystemExit):
        desk_hour.answers(notes, [])


def test_blanks_stay_blank():
    assert desk_hour.answers({}, []) == {}


@pytest.mark.parametrize("rule", [1, 2])
def test_it_says_so_when_she_does_not_turn_by_our_rule(rule):
    rng = np.random.default_rng(5)
    robot = hide(rng) | {"yaw": 8.0, "inertia": 0.005}
    found = desk_hour.answers(*measure(robot, rng, rule=rule))
    assert "yaw" not in found and found["turning rule"] == f"speed to the {rule}"


def test_which_quick_push_wins():
    far, near = [92, 118, 105, 99, 110], [60, 71, 49, 66, 58]
    assert desk_hour.quick_push({"0.35": near, "0.25": far}).startswith("0.25")
    assert desk_hour.quick_push({"0.35": far, "0.25": near}).startswith("0.35")
    assert desk_hour.quick_push({"0.35": near, "0.25": near[::-1]}).startswith("Can't tell")


@pytest.mark.parametrize("film", ["glide=1.mp4", ["glide", "1.mp4"], ["glide", "1.mp4", 31], ["glide", "1.mp4", None, 43], ["glide", "1.mp4", 0, 12], ["glide", "1.mp4", 43, 31]])
def test_a_film_without_its_letting_go_and_stop_is_refused(film):
    with pytest.raises(SystemExit, match="let go"):
        desk_hour.load({"films": [["glide", "1.mp4", 5, 17], film], "dots_cm": 30})


def test_a_film_that_runs_into_the_next_letting_go_is_refused():
    with pytest.raises(SystemExit, match="overlap"):
        desk_hour.load({"films": [["spin", "1.mp4", 40, 100], ["glide", "1.mp4", 31, 43]], "dots_cm": 30})


def test_it_reads_a_notes_file_and_leaves_body_json_alone(tmp_path, capsys, monkeypatch):
    rng = np.random.default_rng(3)
    notes, runs = measure(hide(rng), rng, hands=True)
    page = tmp_path / "notes.json"
    page.write_text(json.dumps(notes | one_long_film(runs, monkeypatch)), encoding="utf-8")
    before = desk_hour.BODY.read_bytes()
    desk_hour.main([str(page)])
    said = capsys.readouterr().out
    assert desk_hour.BODY.read_bytes() == before
    assert all(f'"{name}"' in said for name in ("zeros", "mass", "cda", "yaw", "air"))
