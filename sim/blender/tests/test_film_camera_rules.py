import json
import math

import homes
import numpy as np
import pytest
from export_replay import replay
from film_check import run

RADIUS, STEPS, CLEAR = 0.30, 40, 0.9


def a_trip(seed):
    """A short made up float through a random home. Every other seed starts her right behind the tallest piece, as the camera sees it."""
    rng = np.random.default_rng(seed)
    home = homes.make_home(seed, int(rng.integers(4, homes.LEVELS + 1)))
    room, boxes = np.array(home["size"]), homes.boxes(home)
    x0, _, x1, y1 = max(home["furniture"], key=lambda piece: piece["height"])["rect"]

    def free(at):
        gaps = np.linalg.norm(np.maximum(np.maximum(boxes[:, :2] - at, at - boxes[:, 2:]), 0), axis=1)
        return (at >= RADIUS).all() and (at <= room - RADIUS).all() and gaps.min() >= RADIUS

    spots = rng.uniform(0, room, (4000, 2)) if seed % 2 else np.column_stack([rng.uniform(x0, x1, 4000), y1 + rng.uniform(RADIUS, 0.6, 4000)])
    at = next((spot for spot in spots if free(spot)), None)
    if at is None:
        return None
    path, turn = [at], rng.uniform(-math.pi, math.pi)
    for _ in range(STEPS - 1):
        turn += rng.normal(0, 0.3)
        step = path[-1] + 0.02 * np.array([math.cos(turn), math.sin(turn)])
        path.append(step if free(step) else path[-1])
    log = {"seed": seed, "level": home["level"], "size": home["size"], "landed": False, "steps": [[float(x), float(y), turn, False] for x, y in path]}
    return {**replay(log), "radius": RADIUS, "brain": "made up", "senses": "made up"}


def test_the_film_sees_her_or_refuses_to_be_made(tmp_path):
    made = refused = 0
    for seed in range(10000, 10012):
        trip = a_trip(seed)
        if trip is None:
            continue
        file = tmp_path / f"{seed}.json"
        file.write_text(json.dumps(trip), encoding="utf-8")
        done = run(file, "--check", ",".join(str(3 * k) for k in range(STEPS)))
        if done.returncode:
            assert "the camera only sees her" in done.stdout + done.stderr, done.stdout[-2000:] + done.stderr[-2000:]
            refused += 1
            continue
        made += 1
        frames = json.loads(next(line for line in done.stdout.splitlines() if line.startswith("SCENE "))[6:])["frames"].values()
        near = [math.dist(now["objects"]["Belfy"]["at"][:2], trip["nest"]) < 1 for now in frames]
        seen = sum(now["sees_her"] and (now["sees_nest"] or not close) for now, close in zip(frames, near, strict=True))
        if seen < CLEAR * STEPS:
            pytest.fail(f"seed {seed}, level {trip['level']}: from ({trip['path'][0][0]:.2f}, {trip['path'][0][1]:.2f}) the film shows her in only {seen} of {STEPS} steps")
    assert made and refused, f"{made} films made and {refused} refused, so this didn't try both"
