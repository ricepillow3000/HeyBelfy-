import json
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]

import body

PROTOTYPE = HERE.parents[2] / "hardware" / "prototype-1"
FIRMWARE = PROTOTYPE / "firmware" / "belfy_pico" / "belfy_pico.ino"
PARTS = ("buzzer_present", "front_present", "left_present", "flap_motors_present", "balloons_present", "battery_v")


def test_body_json_loads_with_the_keys_the_brain_and_twin_need():
    values = body.load()
    for key in ("balloon_diameter_in", "body_radius_m", "thrust_m_s2", "drag_per_m", "top_speed_m_s", "turn_rate_rad_s",
                "spin_up_s", "front_present", "left_present", "sensor_max_m", "sensor_noise_m", "sensor_dropout",
                "wifi_delay_ms", "wifi_loss_rate", "draft_m_s", "stop_mm", "slow_mm", "escape_ms", "quiet_ms",
                "ramp_per_s", "default_power"):
        assert key in values
    assert values["balloon_diameter_in"] == 36
    assert values["balloon_count"] == 1 and values["body_offsets_m"] == [0.0]


def test_every_entry_says_how_sure_it_is_and_where_it_came_from():
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    for key, entry in raw.items():
        assert set(entry) == {"value", "unit", "status", "source"}, key
        assert entry["status"] in ("GUESS", "MEASURED"), key
        assert entry["source"].strip(), key
        assert body.status(key) == entry["status"]


def test_each_part_she_has_or_lacks_is_one_measured_entry_from_her_real_bench_test():
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    for key in PARTS:
        assert raw[key]["status"] == "MEASURED", key
        note = re.search(r"progress/[\w-]+", raw[key]["source"])
        assert note and (PROTOTYPE / note[0] / "README.md").is_file(), key


def test_only_the_firmware_and_her_real_bench_tests_are_measured():
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    measured = {k for k, e in raw.items() if e["status"] == "MEASURED"}
    bench = {k for k in measured if (note := re.search(r"progress/[\w-]+", raw[k]["source"]))
             and (PROTOTYPE / note[0] / "README.md").is_file()}
    assert set(PARTS) <= bench
    assert measured - bench and all(raw[k]["source"] == "belfy_pico.ino" for k in measured - bench)


def test_adding_a_part_is_one_entry_and_too_many_grams_mean_she_cannot_float(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    before = body.spare_g(body.load())
    path = tmp_path / "body.json"
    spares = []
    for grams in ([3.0, 5.0], [before + 1, before + 1]):
        raw["part_camera_g"] = {"value": grams, "unit": "g", "status": "GUESS", "source": "a made-up camera"}
        path.write_text(json.dumps(raw), encoding="utf-8")
        spares.append(body.spare_g(body.load(path)))
    assert spares[0] == pytest.approx(before - 4.0)
    assert spares[1] == pytest.approx(-1.0)


def test_the_fitted_foil_makes_two_28_inch_balloons_lift_what_was_measured():
    import balloon
    assert balloon.numbers(28, 2, "side_by_side")["lift_g"] == pytest.approx(52.3, abs=0.5)
    assert balloon.numbers(36, 1, "side_by_side")["lift_range_g"][0] == pytest.approx(66, abs=0.5)


def test_firmware_numbers_match_the_firmware():
    code = FIRMWARE.read_text(encoding="utf-8")
    values = body.load()
    for key in ("STOP_MM", "SLOW_MM", "ESCAPE_MS", "QUIET_MS", "RAMP_PER_S"):
        assert float(re.search(rf"\b{key} = ([\d.]+)", code).group(1)) == values[key.lower()]
    assert f': {values["default_power"]}f;' in code


def test_changing_the_balloon_size_changes_her_radius(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    radii = {}
    for inches in (28, 36):
        raw["balloon_diameter_in"]["value"] = inches
        path = tmp_path / f"body_{inches}.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        radii[inches] = body.load(path)["body_radius_m"]
    assert radii[36] == pytest.approx(0.349, abs=0.001)
    assert radii[28] == pytest.approx(0.271, abs=0.001)
    assert body.status("body_radius_m") == body.status("balloon_diameter_in")


def test_a_body_file_missing_a_key_fails_at_load_and_names_it(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    del raw["thrust_m_s2"]
    raw["drag_per_m"] = 0.4
    path = tmp_path / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="thrust_m_s2, drag_per_m"):
        body.load(path)


def test_her_size_based_guesses_are_the_balloon_math_for_her_size():
    import balloon
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    worked = balloon.numbers(*(raw[k]["value"] for k in ("balloon_diameter_in", "balloon_count", "balloon_layout")))
    assert len(worked) == 13
    for key, value in worked.items():
        if raw[key]["status"] == "GUESS":
            assert raw[key]["value"] == value, key


def test_two_balloons_lift_and_weigh_twice_one_and_side_by_side_turns_slowest():
    import balloon
    one, side, stacked = (balloon.numbers(28, n, layout) for n, layout in ((1, "side_by_side"), (2, "side_by_side"), (2, "stacked")))
    for pair in (side, stacked):
        assert pair["lift_g"] == pytest.approx(2 * one["lift_g"], rel=0.05)
        assert pair["moving_mass_kg"] == pytest.approx(2 * one["moving_mass_kg"], rel=0.05)
        assert pair["thrust_m_s2"] == pytest.approx(one["thrust_m_s2"] / 2, rel=0.05)
    assert side["top_speed_m_s"] == pytest.approx(one["top_speed_m_s"], rel=0.05)
    assert stacked["top_speed_m_s"] == pytest.approx(one["top_speed_m_s"] / 2 ** 0.5, rel=0.05)
    assert side["turn_rate_rad_s"] < stacked["turn_rate_rad_s"] < one["turn_rate_rad_s"]
    assert side["spin_up_s"] > stacked["spin_up_s"] > one["spin_up_s"]
    assert balloon.numbers(28, 1, "stacked") == one


def test_the_layout_says_where_her_balloons_sit(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw["balloon_diameter_in"]["value"] = 28
    spots = {}
    for count, layout in ((1, "side_by_side"), (2, "side_by_side"), (2, "stacked"), (2, "in_a_ring")):
        raw["balloon_count"]["value"], raw["balloon_layout"]["value"] = count, layout
        path = tmp_path / f"body_{count}_{layout}.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        if layout == "in_a_ring":
            with pytest.raises(ValueError, match="balloon_layout"):
                body.load(path)
        else:
            spots[count, layout] = body.load(path)["body_offsets_m"]
    assert spots[1, "side_by_side"] == [0.0]
    assert spots[2, "side_by_side"] == pytest.approx([0.271, -0.271], abs=0.001)
    assert spots[2, "stacked"] == [0.0]


@pytest.mark.parametrize("count", [0, -1, 2.5, "2"])
def test_a_body_file_with_a_bad_balloon_count_fails_at_load_and_names_it(tmp_path, count):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw["balloon_count"]["value"] = count
    path = tmp_path / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="balloon_count"):
        body.load(path)


def test_where_her_balloons_sit_is_only_as_sure_as_everything_it_comes_from(tmp_path):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    path = tmp_path / "body.json"
    for key in ("balloon_layout", "balloon_count", "balloon_diameter_in"):
        assert body.status("body_offsets_m", path if path.exists() else None) == "GUESS", key
        raw[key]["status"] = "MEASURED"
        path.write_text(json.dumps(raw), encoding="utf-8")
    assert body.status("body_offsets_m", path) == "MEASURED"
    assert body.status("body_radius_m", path) == "MEASURED"


def test_the_balloon_math_gives_physics_facts_numbers_for_a_36_inch_balloon():
    import balloon
    worked = balloon.numbers(36, 1, "side_by_side")
    facts = {"moving_mass_kg": 0.189, "thrust_m_s2": 0.0053, "thrust_range_m_s2": [0.002, 0.016], "drag_per_m": 0.29,
             "drag_range_per_m": [0.19, 0.34], "top_speed_m_s": 0.136, "top_speed_range_m_s": [0.075, 0.29],
             "turn_rate_rad_s": 0.48, "turn_rate_range_rad_s": [0.22, 1.03], "spin_up_s": 11, "spin_up_range_s": [7, 16]}
    for key, value in facts.items():
        assert worked[key] == pytest.approx(value, rel=0.06), key
    assert 70 <= worked["lift_g"] <= 95


@pytest.mark.parametrize("key, value", [("flap_motors_present", "false"), ("left_present", 1), ("battery_v", "3.9"), ("battery_v", True),
                                        ("part_battery_g", 8.2), ("part_battery_g", [9.0, 8.0]), ("part_battery_g", ["8", "9"])])
def test_a_part_written_the_wrong_way_fails_at_load_and_names_it(tmp_path, key, value):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw[key]["value"] = value
    path = tmp_path / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match=key):
        body.load(path)


@pytest.mark.parametrize("key, value", [("lift_g", "70"), ("lift_g", float("nan")), ("part_battery_g", [8.2, float("inf")]), ("balloon_diameter_in", "36"),
                                        ("thrust_range_m_s2", [0.1]), ("drag_per_m", True)])
def test_a_number_that_isnt_one_fails_at_load_and_names_it(tmp_path, key, value):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw[key]["value"] = value
    copy = tmp_path / "body.json"
    copy.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match=key):
        body.load(copy)


@pytest.mark.parametrize("key, value", [("balloons_present", "false"), ("flap_motors_present", 1), ("battery_v", "3.9"), ("lift_g", "70"),
                                        ("lift_g", float("nan")), ("part_wire_g", [4.0, 3.0]), ("drag_range_per_m", [0.34, 0.19]), ("draft_m_s", [0.05])])
def test_a_typo_in_her_own_body_json_fails_at_load_and_names_the_key_and_the_file(tmp_path, monkeypatch, key, value):
    raw = json.loads((HERE / "body.json").read_text(encoding="utf-8"))
    raw[key]["value"] = value
    (tmp_path / "body.json").write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setattr(body, "HERE", tmp_path)
    with pytest.raises(ValueError, match=key) as err:
        body.load()
    assert "body.json" in str(err.value)
