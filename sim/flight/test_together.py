"""Many brains in one Newton run must get exactly what a run of their own gets.

python test_together.py 1200 500 mega-still_1 mega-still_2 mega-still_3
runs the check, then times together against apart, taking turns, and measures how far the two drift apart.
"""

import json
import runpy
import sys
import time

import numpy as np
import pytest

pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

import warp as wp

from belfy3d import HERE, Belfys, Brain

PAIR = ["mega-still_1", "mega-still_2"]


def score(names, trips, label):
    """Runs score3d.py the way a person would."""
    sys.argv = ["score3d.py", *names, "--trips", str(trips), "--label", label]
    runpy.run_path(str(HERE / "score3d.py"), run_name="__main__")


def saved(name, label):
    return json.loads((HERE / "scores" / f"{name}_{label}.json").read_text())


def test_one_run_of_two_brains_matches_two_runs_of_one():
    score(PAIR, 60, "test_shared")
    for name in PAIR:
        score([name], 60, "test_alone")
    for name in PAIR:
        alone, shared = saved(name, "test_alone"), saved(name, "test_shared")
        assert shared["trips_rooms"] == alone["trips_rooms"], name
        for field in ("rooms", "reach", "none_found", "level_share", "lost"):
            assert shared[field] == alone[field], f"{name} {field}"
    assert saved(PAIR[0], "test_alone")["trips_rooms"] != saved(PAIR[1], "test_alone")["trips_rooms"], "the two brains fly the same, so this check proves nothing"


def flight(names, trips, moves):
    """One Newton run of these brains: where they end, what they see, rooms found, build seconds, fly seconds."""
    began = time.perf_counter()
    minds = [Brain(HERE / f"p_{name}.json", trips) for name in names]
    crew = Belfys(np.tile(np.arange(trips), len(names)), parts=len(names))
    built = time.perf_counter()
    for _ in range(moves):
        crew.fly(np.concatenate([mind.think(look) for mind, look in zip(minds, np.split(crew.looks, len(names)), strict=True)]))
    wp.synchronize()
    return crew.places().copy(), crew.looks.copy(), crew.rooms.copy(), built - began, time.perf_counter() - built


def main():
    trips, moves, names = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
    gate = pytest.main(["-q", str(HERE / "test_together.py")])
    print(f"check: {'passed' if gate == 0 else 'FAILED'}", flush=True)
    flight(names[:1], 30, 2)
    for turn in range(2):
        order = ("together", "apart") if turn == 0 else ("apart", "together")
        done = {}
        for who in order:
            done[who] = flight(names, trips, moves) if who == "together" else [flight([name], trips, moves) for name in names]
        big, apart = done["together"], done["apart"]
        builds, flies = (sum(one[k] for one in apart) for k in (3, 4))
        gaps = [np.abs(big[k] - np.concatenate([one[k] for one in apart])).max() for k in (0, 1, 2)]
        print(f"round {turn + 1} ({order[0]} first): together build {big[3]:.1f} s fly {big[4]:.1f} s, apart build {builds:.1f} s fly {flies:.1f} s", flush=True)
        print(f"  {(builds + flies) / (big[3] + big[4]):.2f} times quicker over the whole run, {flies / big[4]:.2f} times on the flying alone", flush=True)
        print(f"  after {moves} moves the biggest gap in place {gaps[0]:.2e} m, in looks {gaps[1]:.2e}, in rooms {gaps[2]}", flush=True)
        print(f"  rooms together {big[2].mean():.6f}, apart {np.concatenate([one[2] for one in apart]).mean():.6f}", flush=True)
    print("trips a brain, brains, build s, fly s, belfy-moves a second", flush=True)
    for count in (150, 300, 600, 1200):
        one = flight(names, count, 12)
        print(f"{count}, {len(names)}, {one[3]:.1f}, {one[4]:.1f}, {len(names) * count * 12 / one[4]:,.0f}", flush=True)
    sys.exit(gate)


if __name__ == "__main__":
    main()
