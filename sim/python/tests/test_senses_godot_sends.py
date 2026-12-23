import json
import pathlib
import re

import numpy as np

import belfy_env as E

GODOT = pathlib.Path(__file__).resolve().parents[2] / "godot"
BUMP, STUCK = E.V2_SLOTS.index("bump"), E.V2_SLOTS.index("stuck")


def test_a_v2_brain_feels_bumps_and_being_stuck_so_godot_may_not_fly_one_until_it_sends_them():
    felt = np.zeros(2)
    for seed in range(10000, 10030):
        rng, env = np.random.default_rng(seed), E.BlankRoomEnv(senses="v2")
        env.reset(seed=seed)
        for _ in range(150):
            look = env.step(int(rng.choice([E.FORWARD] * 9 + [E.LEFT])))[0]
            felt += look[[BUMP, STUCK]] > 0
    assert (felt > 0).all(), f"bump and stuck slots lit up {felt} times, so the sim no longer fills them"
    main = (GODOT / "main.gd").read_text(encoding="utf-8")
    sent = re.search(r"BelfyObs\.compute\((.*)\)", main)[1]
    flown = json.loads((GODOT / re.search(r'BRAIN_PATH := "res://(.*?)"', main)[1]).read_text(encoding="utf-8")).get("senses", "v1")
    trips = json.loads((GODOT / "fixtures" / "rule_cases.json").read_text(encoding="utf-8")).get("feels", [])
    for sense in ("bump", "stuck"):
        assert sum(value > 0 for trip in trips for value in trip.get(sense, [])) > 100, f"rule_cases.json has no trips that feel {sense}, so nothing checks what Godot sends"
    assert flown == "v1" or ("bump" in sent and "stuck" in sent), f"Godot flies a {flown} brain but only sends it {sent}"
