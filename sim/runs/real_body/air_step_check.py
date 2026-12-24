"""Is looking up the air once a look (0.3 s) good enough? python air_step_check.py FIRST LAST   (level 9 homes, never moves, 180 s, 5 and 10 cm/s)
It flies the same trips with smaller and smaller steps. If the step was too big, each cut brings the end closer to the finest one's. The finest trip again
from 1 cm away shows how far two honest trips drift apart anyway. AIR.md has the rule and the results. drift() is fast.py's like_chip Belfy with any step, always idle."""
import math
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python")]
import belfy_env as E
import home_air
import numpy as np
from fast import FastEnv, fits, gap, row, see
from numba import njit
from real_body import FLAP_ARM, GENTLE, SOON, TRIP_S, pool

FINEST = 0.3 / 64
STEPS = {"0.3 s, looked up at the start": (0.1, 3, 0.0), "0.3 s, for the middle (ours)": (0.1, 3, SOON), "0.1 s": (0.1, 1, 0.0), "0.05 s": (0.05, 1, 0.0),
         "0.025 s": (0.025, 1, 0.0), "0.0125 s": (0.0125, 1, 0.0), "finest, from 1 cm away": (FINEST, 1, 0.0)}
SCORES = "new rooms", "floor m2", "way flown m", "from her start m", "share touching", "hard hits"
WIDE = 2.87


@njit
def drift(x, y, heading, dt, hold, soon, r, fold, thrust, drag, spin_top, spin_up, speed, waves, room, boxes, cells, unseen, rooms):
    """dt is the step of her body, hold is how many of them fly in the same air, looked up for soon seconds later. Where she ends, then SCORES."""
    px, py, vx, vy, spin, wind, clock, been = x, y, 0.0, 0.0, 0.0, spin_top / spin_up, 0.0, np.zeros(len(rooms), np.bool_)
    way = touching = hard = floor = 0.0
    for k in range(round(TRIP_S / dt)):
        if k % hold == 0:
            wind_x, wind_y, carry_x, carry_y = home_air.carry(px + vx * soon, py + vy * soon, r, clock + soon, speed, waves, room, boxes)
        old, ax, ay, hit = (px, py), vx - wind_x, vy - wind_y, -1.0
        slow = drag * math.sqrt(ax * ax + ay * ay)
        ahead, swing = ax * math.cos(heading) + ay * math.sin(heading), spin * FLAP_ARM
        left, right = row(0.0, ahead + swing, fold), row(0.0, ahead - swing, fold)
        spin += (wind * (left - right) / 2 - wind / spin_top ** 2 * spin * abs(spin)) * dt
        heading -= spin * dt
        clock += dt
        push = thrust * (left + right) / 2
        vx, vy = vx + (push * math.cos(heading) - slow * ax + carry_x) * dt, vy + (push * math.sin(heading) - slow * ay + carry_y) * dt
        px, py = px + vx * dt, py + vy * dt
        for wall_x, wall_y, nx, ny in ((r, py, 1.0, 0.0), (room[0] - r, py, -1.0, 0.0), (px, r, 0.0, 1.0), (px, room[1] - r, 0.0, -1.0)):
            if (px - wall_x) * nx + (py - wall_y) * ny < 0:
                into = -(vx * nx + vy * ny)
                px, py, hit = wall_x if nx else px, wall_y if ny else py, max(hit, into, 0.0)
                vx, vy = vx + max(into, 0.0) * nx, vy + max(into, 0.0) * ny
        for _, at in sorted([(gap(px, py, boxes[at]), at) for at in range(len(boxes)) if gap(px, py, boxes[at]) < r]):
            box = boxes[at]
            gx, gy = px - min(max(px, box[0]), box[2]), py - min(max(py, box[1]), box[3])
            away = math.sqrt(gx * gx + gy * gy)
            if 0 < away < r:
                nx, ny = gx / away, gy / away
                into = -(vx * nx + vy * ny)
                px, py, hit = px + nx * (r - away), py + ny * (r - away), max(hit, into, 0.0)
                vx, vy = vx + max(into, 0.0) * nx, vy + max(into, 0.0) * ny
        if not fits(px, py, room, boxes, r - 1e-9):
            (px, py), vx, vy = old, 0.0, 0.0
        way, touching, hard = way + math.hypot(px - old[0], py - old[1]), touching + dt * (hit >= 0), hard + (hit > GENTLE)
        if (k + 1) % round(0.3 / dt) == 0:
            floor += see(px, py, cells, unseen, boxes) * E.FLOOR_CELL ** 2
            for j in range(len(rooms)):
                a, b, c, d = rooms[j]
                been[j] |= a + r - 1e-6 <= px <= c - r + 1e-6 and b + r - 1e-6 <= py <= d - r + 1e-6
    return np.array([px, py, max(been.sum() - 1, 0), floor, way, math.hypot(px - x, py - y), touching / TRIP_S, hard])


def flown(env, home, step, spot):
    env._unseen[:] = True
    env._new_floor()
    return drift(*spot, env.heading, *step, env.radius, env.chip.fold, *env.physics, env.draft[0], env.waves, env.room, env.boxes, env._floor, env._unseen, np.array(home["rooms"], float))


def ready(home, air):
    env = FastEnv(homes=[home], air=air, like_chip=True, real_air=True)
    env.reset(seed=home["seed"])
    return env


def cost(home, real_air, moves=50_000):
    env = FastEnv(homes=[home], air=0.05, like_chip=True, real_air=real_air)
    env.reset(seed=1)
    env.step(E.FORWARD)
    began = time.process_time()
    for _ in range(moves):
        env.step(E.FORWARD)
    return (time.process_time() - began) / moves * 1e6


if __name__ == "__main__":
    homes = pool(range(int(sys.argv[1]), int(sys.argv[2]) + 1), [9])
    turns = np.array([[cost(homes[0], real_air) for real_air in (False, True)] for _ in range(5)])
    print("microseconds a move, in turns, middle of 5: old wind {:.1f}, home air {:.1f}".format(*np.median(turns, axis=0)))
    for home in homes[:3]:
        env = ready(home, 0.05)
        mine = flown(env, home, STEPS["0.3 s, for the middle (ours)"], env.pos)
        for _ in range(round(TRIP_S / 0.3)):
            env.step(E.IDLE)
        assert np.abs(mine[:2] - env.pos).max() < 1e-6, "drift() and fast.py fly apart, so nothing below counts"
    for air in (0.05, 0.10):
        best, got = [], {name: [] for name in STEPS}
        for home in homes:
            env, way = ready(home, air), np.random.default_rng([3, home["seed"]]).uniform(-np.pi, np.pi)
            start = env.pos.copy()
            best.append(flown(env, home, (FINEST, 1, 0.0), start))
            for name, step in STEPS.items():
                got[name].append(flown(env, home, step, start + 0.01 * np.array([np.cos(way), np.sin(way)]) if step[0] == FINEST else start))
        best = np.array(best)
        print(f"\n{len(homes)} homes, {100 * air:.0f} cm/s, the finest step ({1000 * FINEST:.1f} ms): " + ", ".join(f"{name} {m:.3f}" for name, m in zip(SCORES, best[:, 2:].mean(0))))
        for name, trips in got.items():
            off = np.array(trips) - best
            apart, more, give = np.hypot(*off[:, :2].T), off[:, 2:].mean(0), WIDE * off[:, 2:].std(0, ddof=1) / len(off) ** 0.5
            print(f"{name}: ends {100 * np.median(apart):.2f} cm away in the middle trip, over 25 cm in {np.mean(apart > 0.25):.0%}. "
                  + ", ".join(f"{score} {m:+.3f} +-{g:.3f}{' OFF' if abs(m) > g else ''}" for score, m, g in zip(SCORES, more, give)), flush=True)
