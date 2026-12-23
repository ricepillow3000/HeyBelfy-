import json
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import trip
from lidar import lidar
from real_body import BODY, BODY_R, DT, MAX_M, TRIP_S, pool

SEED = 10_200
PER_STEP = ("path", "speed", "powers", "reads", "hits", "modes")


@pytest.fixture(scope="module")
def flown():
    return json.loads(json.dumps(trip.fly(SEED)))


def test_every_tenth_of_a_second_has_one_entry_of_everything(flown):
    assert {len(flown[key]) for key in PER_STEP} == {round(TRIP_S / DT) + 1}


def test_the_house_and_its_people_are_the_ones_she_flew_in(flown):
    home = pool([SEED], [trip.LEVEL], trip.PEOPLE)[0]
    assert flown["boxes"] == home["boxes"] and flown["furniture"] == home["furniture"]
    assert flown["people"] == json.loads(json.dumps(home["people"])) and len(flown["people"]) > 1


def test_she_starts_clear_of_every_wall_and_never_goes_through_one(flown):
    path, boxes = np.array(flown["path"])[:, :2], np.array(flown["boxes"])
    assert min(E._gaps(boxes, path[0]).min(), *path[0], *(flown["room"] - path[0])) >= BODY_R - 1e-3
    assert min(E._gaps(boxes, p).min() for p in path) >= BODY_R - 1e-3


def test_flap_power_stays_in_range_and_ramps_like_her_firmware(flown):
    powers = np.array(flown["powers"])
    assert np.abs(powers).max() <= 1 and list(powers[0]) == [0, 0]
    assert 0 < np.abs(np.diff(powers, axis=0)).max() <= BODY["ramp_per_s"] * DT + 1e-3


def test_each_reading_is_the_distance_from_her_skin_at_that_step(flown):
    aims, reach = np.radians([0.0, BODY["sensor2_left_deg"]]), MAX_M + BODY_R
    true = np.array([[lidar(np.array([x, y]), h + aim, np.array(flown["room"]), np.array(flown["boxes"]), 1, reach)[0] * reach - BODY_R for aim in aims]
                     for x, y, h in flown["path"]])
    fitted = [BODY["front_present"], BODY["left_present"]]
    reads, true = np.array(flown["reads"])[:, fitted], true[:, fitted]
    seen = reads <= flown["sees_m"]
    assert 0.5 < seen.mean() and (np.abs(reads - true)[seen] > 6 * BODY["sensor_noise_m"]).mean() < 0.002


def test_the_trip_file_kept_for_godot_has_everything_a_fresh_trip_has(flown):
    kept = json.loads(trip.KEPT.read_text(encoding="utf-8"))
    assert set(kept) == set(flown) and {len(kept[key]) for key in PER_STEP} == {len(flown["path"])}


def test_a_judging_house_is_refused():
    with pytest.raises(ValueError):
        trip.fly(2000)
