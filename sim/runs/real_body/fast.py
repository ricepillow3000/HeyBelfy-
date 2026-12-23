"""RealBodyEnv with every move done by numba. Same flight and same dice, for one balloon only.
real_body.py is the boss: when it changes, change step() here too, and test_fast.py says if the two still fly the same."""
import math

import belfy_env as E
import body
import numpy as np
from numba import njit
from real_body import BUMP_M, CHANGE_M, DT, FLAP_COST, GENTLE, HIT_COST, MAX_M, SEE_M, SPEED_COST, SUBSTEPS, TICK, TRIP_S, RealBodyEnv

KNOBS = ("default_power", "stop_mm", "escape_ms", "escape_power", "escape_turn", "slow_mm", "slow_share", "slow_turn", "ramp_per_s",
         "sensor_dropout", "sensor_noise_m", "sensor_max_m", "body_radius_m")


class FastEnv(RealBodyEnv):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if len(self.offsets) != 1 or body.spare_g(self.body) < 0:
            raise ValueError("fast.py only flies one balloon that floats: use RealBodyEnv")
        self.knobs = np.array([self.body[k] for k in KNOBS], float)

    def reset(self, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        speed, start, periods, phases = self.draft
        self.air_now = np.array([speed, start, *periods, *phases], float)
        self.now = np.array([*self.pos, *self.vel, self.heading, self.spin, 0, 0, 0, 0, 0, *self.read], float)
        self.obs = np.array(obs, np.float32)
        return self.obs.copy(), info

    def step(self, action):
        cells, hard, rush = step(self.np_random, int(action), self.now, self.room, self.boxes, self._floor, self._unseen,
                                 np.array(self.physics, float), self.air_now, self.obs, self.knobs)
        self.pos, self.vel, self.heading, self.spin = self.now[:2].copy(), self.now[2:4].copy(), self.now[4], self.now[5]
        self.ticks += 1
        new = cells * E.FLOOR_CELL ** 2
        reward = new - HIT_COST * hard - FLAP_COST * (action != E.IDLE) - SPEED_COST * rush
        return self.obs.copy(), reward, False, self.ticks * TICK >= TRIP_S, {"hard": hard, "new_floor": new}


@njit(cache=True)
def crossing(px, py, dx, dy, box):
    a, b, c, d = (box[0] - px) / dx, (box[2] - px) / dx, (box[1] - py) / dy, (box[3] - py) / dy
    return max(min(a, b), min(c, d)), min(max(a, b), max(c, d))


@njit(cache=True)
def ray(px, py, angle, room, boxes, reach):
    dx, dy = math.cos(angle), math.sin(angle)
    dx, dy = 1e-12 if abs(dx) < 1e-12 else dx, 1e-12 if abs(dy) < 1e-12 else dy
    best = min(reach, max(-px / dx, (room[0] - px) / dx), max(-py / dy, (room[1] - py) / dy))
    for box in boxes:
        near, far = crossing(px, py, dx, dy, box)
        if near <= far and 0 <= near < best:
            best = near
    return best


@njit(cache=True)
def see(px, py, cells, unseen, boxes):
    new = 0
    for i in np.flatnonzero(unseen):
        dx, dy = cells[i, 0] - px, cells[i, 1] - py
        if math.hypot(dx, dy) > SEE_M:
            continue
        dx, dy = 1e-12 if abs(dx) < 1e-12 else dx, 1e-12 if abs(dy) < 1e-12 else dy
        for box in boxes:
            near, far = crossing(px, py, dx, dy, box)
            if near <= far and far >= 0 and near <= 1:
                break
        else:
            unseen[i] = False
            new += 1
    return new


@njit(cache=True)
def gap(px, py, box):
    return math.hypot(max(box[0] - px, px - box[2], 0.0), max(box[1] - py, py - box[3], 0.0))


@njit(cache=True)
def fits(px, py, room, boxes, r):
    if min(px, py) < r or px > room[0] - r or py > room[1] - r:
        return False
    for box in boxes:
        if gap(px, py, box) < r:
            return False
    return True


@njit(cache=True)
def step(rng, move, now, room, boxes, cells, unseen, physics, draft, obs, knobs):
    power, stop, escape_ms, escape_power, escape_turn, slow, slow_share, slow_turn, ramp, dropout, noise, far, r = knobs
    thrust, drag, spin_top, spin_up = physics
    px, py, vx, vy, heading, spin, left_flap, right_flap, escape, side, clock, front, left = now
    before, wind, hard, rush = (front, left), spin_top / spin_up, 0, 0.0
    for _ in range(SUBSTEPS):
        want_l = want_r = 0.0
        if move != E.IDLE:
            fwd = power * ((move == E.FORWARD) - (move == E.BACK))
            turn = power * ((move == E.RIGHT) - (move == E.LEFT))
            near = min(front, left)
            if near < stop / 1000 and escape <= 0:
                escape = escape_ms / 1000
                side = 1.0 if left < front else (-1.0, 1.0)[rng.integers(0, 2)]
            if escape > 0:
                fwd, turn = -escape_power, escape_turn * side
            elif fwd > 0 and near < slow / 1000:
                fwd, turn = fwd * slow_share, turn + slow_turn
            turn = min(max(turn, -1.0), 1.0)
            want_l, want_r = min(max(fwd + turn, -1.0), 1.0), min(max(fwd - turn, -1.0), 1.0)
        escape -= DT
        left_flap += min(max(want_l - left_flap, -ramp * DT), ramp * DT)
        right_flap += min(max(want_r - right_flap, -ramp * DT), ramp * DT)
        push, turn = (left_flap + right_flap) / 2, (left_flap - right_flap) / 2
        old, facing = (px, py), heading
        spin += (wind * turn - wind / spin_top ** 2 * spin * abs(spin)) * DT
        heading -= spin * DT
        angle = draft[1] + math.sin(2 * math.pi * clock / draft[2] + draft[4]) + math.sin(2 * math.pi * clock / draft[3] + draft[5])
        ax, ay = vx - draft[0] * math.cos(angle), vy - draft[0] * math.sin(angle)
        speed = math.sqrt(ax * ax + ay * ay)
        vx += (thrust * push * math.cos(heading) - drag * speed * ax) * DT
        vy += (thrust * push * math.sin(heading) - drag * speed * ay) * DT
        clock += DT
        px += vx * DT
        py += vy * DT
        hit = 0.0
        if px < r:
            hit, px, vx = max(hit, -vx), r, max(vx, 0.0)
        if px > room[0] - r:
            hit, px, vx = max(hit, vx), room[0] - r, min(vx, 0.0)
        if py < r:
            hit, py, vy = max(hit, -vy), r, max(vy, 0.0)
        if py > room[1] - r:
            hit, py, vy = max(hit, vy), room[1] - r, min(vy, 0.0)
        mx, my = px, py
        for box in boxes:
            if gap(mx, my, box) < r:
                gx, gy = px - min(max(px, box[0]), box[2]), py - min(max(py, box[1]), box[3])
                away = math.sqrt(gx * gx + gy * gy)
                if away == 0:
                    continue
                nx, ny = gx / away, gy / away
                px, py = px + nx * (r - away), py + ny * (r - away)
                into = -(vx * nx + vy * ny)
                hit = max(hit, into)
                if into > 0:
                    vx, vy = vx + into * nx, vy + into * ny
        if not fits(px, py, room, boxes, r - 1e-9):
            (px, py), heading, vx, vy, spin = old, facing, 0.0, 0.0, 0.0
        hard += hit > GENTLE
        rush += max(math.sqrt(vx * vx + vy * vy) - GENTLE, 0.0) / SUBSTEPS
        reach = MAX_M + r
        lost_front, lost_left = rng.random() < dropout, rng.random() < dropout
        front = ray(px, py, heading, room, boxes, reach) - r + rng.normal(0.0, noise)
        left = ray(px, py, heading + math.pi / 4, room, boxes, reach) - r + rng.normal(0.0, noise)
        front, left = MAX_M if lost_front else front, MAX_M if lost_left else left
    obs[:-10] = obs[10:].copy()
    f, s, was_f, was_s = [MAX_M if m > far else min(max(m, 0.0), MAX_M) for m in (front, left, *before)]
    obs[-10:] = 0
    obs[-10], obs[-9] = f / MAX_M, s / MAX_M
    obs[-8], obs[-7] = min(max((f - was_f) / CHANGE_M, -1.0), 1.0), min(max((s - was_s) / CHANGE_M, -1.0), 1.0)
    obs[-6 + move] = 1
    obs[-1] = min(f, s) < BUMP_M
    now[:] = np.array([px, py, vx, vy, heading, spin, left_flap, right_flap, escape, side, clock, front, left])
    return see(px, py, cells, unseen, boxes), hard, rush
