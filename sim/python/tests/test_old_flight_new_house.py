import copy

import numpy as np
import pytest

import belfy_env
import homes
import people
from export_replay import replay


def a_flight(seed):
    """A made up log: 40 spots in the open, in a random home with random people."""
    rng = np.random.default_rng(seed)
    home = people.add(homes.make_home(seed, int(rng.integers(1, homes.LEVELS + 1))), int(rng.integers(1, 5)))
    boxes, spots = homes.boxes(home), rng.uniform(0, home["size"], (2000, 1, 2))
    gaps = np.linalg.norm(np.maximum(np.maximum(boxes[:, :2] - spots, spots - boxes[:, 2:]), 0), axis=2)
    steps = [[float(x), float(y), 0.0, False] for x, y in spots[gaps.min(1) >= belfy_env.RADIUS, 0][:40]]
    return rng, home, {"seed": seed, "level": home["level"], "size": home["size"], "landed": False, "steps": steps, "people": home["people"]}


def test_a_flight_is_never_shown_going_through_todays_house(monkeypatch):
    for seed in range(10000, 10030):
        rng, home, log = a_flight(seed)
        house = {key: value for key, value in home.items() if key != "people"}
        for change in range(-1, 10):
            today = copy.deepcopy(house)
            monkeypatch.setattr(homes, "make_home", lambda *_, today=today: today)
            if change < 0:
                assert replay(log)["furniture"] == home["furniture"], f"seed {seed}: the same house must play back"
                continue
            solid = [piece["rect"] for piece, hits in zip(today["furniture"], homes.solid(today), strict=True) if hits] + today["walls"]
            moved, (x, y) = solid[rng.integers(len(solid))], log["steps"][rng.integers(len(log["steps"]))][:2]
            moved[:] = [x + 0.2, y - 0.2, x + 0.7, y + 0.3]
            try:
                replay(log)
            except ValueError as no:
                assert "fly it again" in str(no)
            else:
                pytest.fail(f"seed {seed}, level {home['level']}: today's house has something at {np.round(moved, 2).tolist()}, 0.2 m from her middle, so inside her body, and the film would show it")
        monkeypatch.undo()
