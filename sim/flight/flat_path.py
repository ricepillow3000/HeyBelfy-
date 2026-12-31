"""Flies 60 planned seconds in our flat simulator, in 0.1 s steps and in 0.01 s steps, and saves the fine path for test_match.py, in still air, in air that carries her and with her chip's own stroke. Run it with sim/.venv."""

import numpy as np

from bodies import FORWARD, HERE, LEFT, RIGHT, Crew

PLAN = [FORWARD] * 40 + [LEFT] * 20 + [FORWARD] * 40 + [RIGHT] * 30 + [FORWARD] * 70


def path(steps, **world):
    crew = Crew("score_0.71", 1200, 0, looks_a_move=1, jitter=0.0, missed=0.0, sub=steps, **world)
    crew.sit_exam()
    seen = []
    for move in PLAN:
        crew.fly(crew.moves.new_full((1200,), move))
        now = crew.now
        parts = (now.x, now.y, now.heading, now.front, now.left, now.right, now.escape, crew.out.touches)
        seen.append(np.stack([part.cpu().numpy().copy() for part in parts]))
    x, y, heading, front, left, right, escape, touches = np.stack(seen).transpose(1, 0, 2)
    free = np.cumsum((escape > 0) | (touches > 0), 0) == 0
    return {"x": x, "y": y, "heading": heading, "front": front, "left": left, "right": right, "free": free}


if __name__ == "__main__":
    for name, world in (("flat_path", {"air": 0.0}), ("flat_air", {"air": 0.05, "carry": 1}), ("flat_stroke", {"air": 0.0, "share": 0.35})):
        coarse, fine = path(1, **world), path(10, **world)
        both = coarse["free"] & fine["free"]
        gap = np.where(both, np.hypot(coarse["x"] - fine["x"], coarse["y"] - fine["y"]), 0).max(0)
        print(name, "0.1 s steps against 0.01 s steps, worst gap in cm at 50, 99, 100%:", np.percentile(gap * 100, [50, 99, 100]).round(2))
        np.savez_compressed(HERE / f"{name}.npz", plan=PLAN, **fine)
