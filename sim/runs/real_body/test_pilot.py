import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import homes
import house_by_house as H
from fast import FastEnv
from pilot import START, Pilot
from real_body import RealBodyEnv, pool
from rule import Rule
from run import run


def test_with_its_starting_knobs_it_flies_just_like_the_simple_pilot():
    for home in pool(range(10_200, 10_204), (0, 9)):
        env, rule, pilot = FastEnv(homes=[home], air=0.10), Rule(), Pilot()
        obs, late = env.reset(seed=home["seed"])[0], False
        while not late:
            move = rule.pick(obs)
            assert pilot.pick(obs) == move
            obs, _, _, late, _ = env.step(move)


def test_a_knob_file_with_a_hole_says_which_knobs_it_needs(tmp_path):
    (tmp_path / "hole.json").write_text(json.dumps({"knobs": {k: v for k, v in START.items() if k != "air"}}), encoding="utf-8")
    with pytest.raises(ValueError, match="air"):
        Pilot(tmp_path / "hole.json")


def test_the_score_names_the_thing_she_flew_into():
    room = {"seed": 10_000, "size": [6.0, 3.0], "rooms": [[0.0, 0.0, 6.0, 3.0]], "walls": [], "decor": [], "start": [0.5, 1.0], "nest": [0.5, 2.6],
            "furniture": [{"type": "fridge", "rect": [2.0, 0.0, 2.9, 3.0], "height": 1.78, "wall": "S"}]}
    seen = H.fly(H.ready(room), lambda obs, rng: 1, 0.0)
    assert seen["touched"].get("fridge") and seen["touches"] >= 1 and seen["rooms"] == 1


def test_every_box_in_a_household_home_has_a_name():
    home = H.ready(homes.make_home(10_000, homes.HOUSEHOLD))
    assert len(home["names"]) == len(home["boxes"]) and "fridge" in home["names"] and "toilet" not in home["names"]


def test_the_fast_copy_flies_a_household_home_like_the_real_sim():
    home, ends = H.ready(homes.make_home(10_003, homes.HOUSEHOLD)), []
    for Env in (RealBodyEnv, FastEnv):
        env, pilot, hits, late = Env(homes=[home], air=0.15), Pilot(), 0, False
        obs, _ = env.reset(seed=1_010_003)
        while not late:
            obs, _, _, late, info = env.step(pilot.pick(obs))
            hits += info["hard"]
        ends.append((*env.pos.round(6), env.floor_seen(), hits))
    assert ends[0] == ends[1]


def test_the_laptop_loop_flies_it_with_the_same_moves(tmp_path):
    home, sent, straight = H.ready(homes.make_home(10_003, homes.HOUSEHOLD)), [], []
    env, pilot = FastEnv(homes=[home], air=0.05), Pilot()
    obs, _ = env.reset(seed=10_003)
    looks = [obs[-10:]]
    for _ in range(200):
        straight.append(pilot.pick(obs))
        obs, *_ = env.step(straight[-1])
        looks.append(obs[-10:])
    left = iter(looks)
    run(Pilot(), lambda: (next(left), None), sent.append, tmp_path / "log", steps=200)
    assert sent[:-1] == straight and len(set(straight)) > 2
