"""Where today's brain hits hard: for each hard hit, the side of her that met the wall or box (the nearest of 8 directions
from her balloon's middle, 0 ahead, 1 to 3 on her left sensor's side, 4 behind, 5 to 7 on the other side), her speed,
her last move and whether her reflex was backing her off. Also how much she stalls: moves where she flies under 0.005 m/s.
FILL=wall, far or front tries what her brain gets from a sensor that isn't ok: a wall, nothing there, or her front reading.
HOUSES=10240-10439 flies those practice houses instead of 10200 to 10239.
Run: BODY=body_36in_one_eye.json python why.py   (score.py's judged condition on practice houses 10200 to 10239, levels 0 and 9)"""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "python"), str(HERE.parents[3] / "robot")]

import numpy as np
import real_body
from brain import Brain
from lidar import lidar
from real_body import GENTLE, MAX_M, RealBodyEnv, pool

SIDES = ("ahead", "left 45", "left 90", "left 135", "behind", "right 135", "right 90", "right 45")
BODY, FILL = os.environ.get("BODY"), os.environ.get("FILL")
FIRST, LAST = (int(n) for n in os.environ.get("HOUSES", "10200-10239").split("-"))
if FILL:
    real_body.sensed = lambda meters, ok: [m if k else {"wall": 0.0, "far": MAX_M, "front": meters[0]}[FILL] for m, k in zip(meters, ok)]
brain = Brain(HERE.parent / "real_body_brain.json")
hits = []
real_collide = RealBodyEnv._collide


def spy(env, prev, facing):
    speed = real_collide(env, prev, facing)
    if speed > GENTLE:
        near = np.min([lidar(b, env.heading, env.room, env.boxes, 8, 2.0) for b in env._balloons(env.pos, env.heading)], axis=0)
        hits.append((env.level, env.seed, env.ticks, SIDES[int(np.argmin(near))], speed, env.move, env.firmware.escape > 0))
    return speed


RealBodyEnv._collide = spy
for level in (0, 9):
    floors, slow = [], []
    for home in pool(range(FIRST, LAST + 1), [level]):
        env = RealBodyEnv(homes=[home], air=0.05, body_path=BODY)
        obs, _ = env.reset(seed=home["seed"])
        env.level, env.seed, late = level, home["seed"], False
        while not late:
            env.move = brain.pick(obs)
            obs, _, _, late, _ = env.step(env.move)
            slow.append(np.linalg.norm(env.vel) < 0.005)
        floors.append(env.floor_seen())
    mine = [h for h in hits if h[0] == level]
    print(f"FILL={FILL or 'sensed'} HOUSES={FIRST}-{LAST} L{level}: {len(floors)} trips, floor {np.mean(floors):.2f} m2 per trip (sd {np.std(floors):.2f}), {len(mine)} hard hits, stalled {np.mean(slow):.0%} of moves", flush=True)
    for side in SIDES:
        n = sum(h[3] == side for h in mine)
        if n:
            print(f"L{level}   {side}: {n}", flush=True)
    for h in mine:
        print(f"L{level}   hit: house {h[1]} move {h[2]} side {h[3]} speed {h[4]:.3f} m/s last move {h[5]} reflex backing off {h[6]}", flush=True)
