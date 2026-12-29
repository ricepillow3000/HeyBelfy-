import json

import gymnasium as gym
import numpy as np
import pytest

import belfy_env
import export_replay
import fly_log
import gate
import homes
import make_fixtures


def _solid_rects(home):
    tops = [p["height"] for p in home["furniture"]]
    for i in range(len(tops)):
        tops[i] += max([d["height"] for d in home["decor"] if d.get("on") == i], default=0)
    return [p["rect"] for p, top in zip(home["furniture"], tops) if top > 0.85]


def test_any_home_gives_godot_the_same_solid_pieces_as_python(monkeypatch):
    seeds = range(10000, 10020)
    monkeypatch.setattr(homes, "FIXTURE_SEEDS", seeds)
    made = json.loads(json.dumps(homes.fixtures()))["homes"]
    assert len(made) == len(seeds) * (homes.LEVELS + 1)
    for home in made:
        case = f"home {home['seed']} level {home['level']}"
        want = _solid_rects(home)
        assert [p["rect"] for p in home["furniture"] if p["solid"]] == want, f"{case}: the solid marks differ"
        assert homes.boxes(home).tolist() == home["walls"] + want, f"{case}: Python flies with other boxes"
        trip = export_replay.replay({"seed": home["seed"], "level": home["level"], "size": home["size"], "landed": False, "steps": [[*home["start"], 0.0, False]]})
        assert trip["boxes"] == home["walls"] + want, f"{case}: the trip gives Godot other boxes"


class _Brain:
    def __init__(self, size, rng):
        self.observation_space, self.rng = gym.spaces.Box(-np.inf, np.inf, (size,)), rng

    def predict(self, obs, deterministic=True):
        assert obs.shape == self.observation_space.shape
        return np.array(self.rng.integers(5)), None


def test_any_brain_size_flies_with_its_own_senses_or_is_plainly_refused(monkeypatch):
    rng = np.random.default_rng(10000)
    monkeypatch.setattr(belfy_env, "MAX_STEPS", 5)
    home, seen = homes.make_home(10000, 5), []

    class Env(belfy_env.BlankRoomEnv):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            seen.append(self.senses)

    monkeypatch.setattr(fly_log.E, "BlankRoomEnv", Env)
    sizes = {21 * 31, 1, *(look * n for look in gate.LOOK.values() for n in range(1, 9)), *map(int, rng.integers(1, 1000, 250))}
    for size in sorted(sizes):
        fits = [name for name, look in gate.LOOK.items() if size % look == 0]
        seen.clear()
        if len(fits) == 1:
            assert len(fly_log.fly(_Brain(size, rng), home)["steps"]) > 1, f"a brain with {size} numbers never moved"
            assert seen == fits, f"a brain with {size} numbers flew with {seen}, not {fits}"
        else:
            try:
                fly_log.fly(_Brain(size, rng), home)
            except ValueError as refusal:
                assert str(size) in str(refusal), f"{size} numbers: '{refusal}' does not say what is wrong"
            except StopIteration as crash:
                pytest.fail(f"a brain with {size} numbers crashed with {crash!r} instead of a plain refusal")
            else:
                pytest.fail(f"a brain with {size} numbers fits {fits} but flew as {seen}")


def test_the_random_cases_godot_checks_are_fresh():
    on_disk = json.loads(make_fixtures.RULES_OUT.read_text(encoding="utf-8"))
    assert make_fixtures.rule_cases() == on_disk, "the Godot rule cases are stale: run make_fixtures.py in sim/python and commit the new file"
