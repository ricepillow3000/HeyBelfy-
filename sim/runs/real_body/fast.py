"""RealBodyEnv with every move done by numba. Same flight and same dice, for one balloon only. Without numba the same code runs as plain Python.
real_body.py is the boss: when it changes, change step() here too, and test_fast.py says if the two still fly the same.
It can also break her on purpose, which real_body.py can't. Set env.trouble (and env.weak) after reset:
  frozen: her front number stops changing from freeze_at_s on, for freeze_for_s out of every freeze_every_s.
  broken: this share of readings comes back 0, like her firmware's broken reading. left_push, right_push: how much of each side's push is left.
  weak: which of the 4 walls (left, right, bottom, top) and then her boxes send no echo, so they read as open air.
  sees_m: a reading farther than this comes back as nothing there, for her brain and her reflex. flat_at_s: like the chip, her battery is
  too low from then on and her flaps stop. Like the chip, a frozen front sensor is a silent one: her flaps stop and her brain reads 0.
FastEnv(gaps=GAPS), or any of them, draws these again at every reset. shake can stay on beside them:
  push: her push, from thrust_range_m_s2, and like the chip its curve, the Wi-Fi delay, how wide each sensor sees and how much her flaps fold. sun: sees_m, from 0.76 (strong sun) to sensor_max_m. That's the old nose's sun.
  With true_nose=True the sun is the light in env.eye, drawn every trip, so sun leaves sees_m alone, and a sees_m you set yourself is an error. bad: 1 reading in 100 comes back 0.
  flaps: one side, left or right, pushes up to 20% less. air: room air from 0 to TOP_AIR m/s. The scoreboard's air is MIDDLE_AIR and TOP_AIR too, so change them only here."""
import math
from typing import NamedTuple

import belfy_env as E
import body
import home_air
import numpy as np
from real_body import BLIND_POWER, BUMP_M, CHANGE_M, DT, FLAP_ARM, FLAP_COST, FLAP_SWING, GENTLE, HIT_COST, MAX_M, SEE_M, SOON, SPEED_COST, SUBSTEPS, TICK, TRIP_S, RealBodyEnv, chip, sensor, shaken

try:
    from numba import njit
except ImportError:
    def njit(**_):
        return lambda plain: plain

GAPS = ("push", "sun", "bad", "flaps", "air")
MIDDLE_AIR, TOP_AIR = 0.05, 0.10
KNOBS = ("default_power", "stop_mm", "escape_ms", "escape_power", "escape_turn", "slow_mm", "slow_share", "slow_turn", "ramp_per_s",
         "sensor_dropout", "sensor_noise_m", "sensor_max_m", "body_radius_m", "sensor2_left_deg", "front_present", "left_present", "sensor_far_mm", "quiet_ms")


SENSOR = (*[number.value for number in sensor.NUMBERS.values()][:11], sensor.RAYS)


class Trouble(NamedTuple):
    freeze_at_s: float = math.inf
    freeze_every_s: float = math.inf
    freeze_for_s: float = math.inf
    broken: float = 0.0
    left_push: float = 1.0
    right_push: float = 1.0
    sees_m: float = math.inf
    flat_at_s: float = math.inf


class FastEnv(RealBodyEnv):
    def __init__(self, *args, gaps=(), **kwargs):
        super().__init__(*args, **kwargs)
        if set(gaps) - set(GAPS):
            raise ValueError(f"no gap called {', '.join(set(gaps) - set(GAPS))}, pick from {', '.join(GAPS)}")
        self.drawn = gaps
        if len(self.offsets) != 1 or body.spare_g(self.body) < 0:
            raise ValueError("fast.py only flies one balloon that floats: use RealBodyEnv")
        self.knobs = np.array([self.body[k] for k in KNOBS], float)

    def reset(self, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        rng, on, self.trouble = self.np_random, self.drawn, Trouble()
        if "push" in on:
            self.physics = self.physics._replace(thrust=shaken(rng, self.ranges).thrust)
            self.chip = chip(self.body, rng, self.physics.thrust) if self.like_chip else self.chip
        if "sun" in on and not self.true_nose:
            self.trouble = self.trouble._replace(sees_m=rng.uniform(0.76, self.body["sensor_max_m"]))
            self.read, self.looks[:] = np.where(self.read > self.trouble.sees_m, self.body["sensor_far_mm"] / 1000, self.read), 0
            self.close = np.where(self.close > self.trouble.sees_m, self.body["sensor_far_mm"] / 1000, self.close)
            obs = self._remember(None, None)
        if "bad" in on:
            self.trouble = self.trouble._replace(broken=0.01)
        if "flaps" in on:
            self.trouble = self.trouble._replace(**{("left_push", "right_push")[rng.integers(2)]: rng.uniform(0.8, 1)})
        if "air" in on:
            self.draft = (rng.uniform(0, TOP_AIR), *self.draft[1:])
        speed, start, periods, phases = self.draft
        self.air_now = np.zeros(4) if self.real_air else np.array([speed, start, *periods, *phases], float)
        self.now = np.array([*self.pos, *self.vel, self.heading, self.spin, 0, 0, 0, 0, 0, E.IDLE, 0, self.quiet, *self.close, *self.read], float)
        self.obs = np.array(obs, np.float32)
        self.weak = np.zeros(4 + len(self.boxes), bool)
        return self.obs.copy(), info

    def step(self, action):
        if self.real_air:
            self.air_now[:] = home_air.carry(*self.pos + self.vel * SOON, self.radius, self.now[10] + SOON, self.draft[0], self.waves, self.room, self.boxes)
        cells, hard, rush, contacts = step(self.np_random, int(action), self.now, self.room, self.boxes, self._floor, self._unseen,
                                 np.array((*self.physics, *self.trouble, *self.chip, *((*self.eye, *SENSOR) if self.true_nose else ())), float), self.air_now, self.obs, self.knobs, self.weak, self.like_chip, self.shine)
        self.pos, self.vel, self.heading, self.spin = self.now[:2].copy(), self.now[2:4].copy(), self.now[4], self.now[5]
        self.ticks += 1
        new = cells * E.FLOOR_CELL ** 2
        reward = new - HIT_COST * hard - FLAP_COST * (action != E.IDLE) - SPEED_COST * rush
        return self.obs.copy(), reward, False, self.ticks * TICK >= TRIP_S, {"hard": hard, "new_floor": new, "contacts": contacts}


@njit(cache=True)
def crossing(px, py, dx, dy, box):
    a, b, c, d = (box[0] - px) / dx, (box[2] - px) / dx, (box[1] - py) / dy, (box[3] - py) / dy
    return max(min(a, b), min(c, d)), min(max(a, b), max(c, d))


@njit(cache=True)
def ray(px, py, angle, room, boxes, reach, weak):
    dx, dy = math.cos(angle), math.sin(angle)
    dx, dy = 1e-12 if abs(dx) < 1e-12 else dx, 1e-12 if abs(dy) < 1e-12 else dy
    across, along = max(-px / dx, (room[0] - px) / dx), max(-py / dy, (room[1] - py) / dy)
    best, seen = (across, int(dx > 0)) if across < along else (along, 2 + int(dy > 0))
    for k in range(len(boxes)):
        near, far = crossing(px, py, dx, dy, boxes[k])
        if near <= far and 0 <= near < best:
            best, seen = near, 4 + k
    return reach if weak[seen] else min(best, reach)


@njit(cache=True)
def sight(px, py, way, half, r, room, boxes, weak):
    if not half:
        return ray(px, py, way, room, boxes, MAX_M + r, weak) - r
    best, ahead, aside, narrow = MAX_M + 0.001, math.cos(way), math.sin(way), math.cos(half)
    px, py, reach = px + (r - 0.001) * ahead, py + (r - 0.001) * aside, best
    for k in range(4 + len(boxes)):
        if k < 4:
            dx, dy = ((-px, 0.0), (room[0] - px, 0.0), (0.0, -py), (0.0, room[1] - py))[k]
        else:
            box = boxes[k - 4]
            dx, dy = min(max(px, box[0]), box[2]) - px, min(max(py, box[1]), box[3]) - py
        if abs(dx) < best and abs(dy) < best and not weak[k]:
            far = math.hypot(dx, dy)
            if dx * ahead + dy * aside > far * narrow:
                best = min(best, far)
    return min(best, ray(px, py, way - half, room, boxes, reach, weak), ray(px, py, way + half, room, boxes, reach, weak)) - 0.001


@njit(cache=True)
def nose(px, py, way, r, room, boxes, weak, shine, eye):
    """sensor.look() by hand and all in one go: the metres she hears (9.999 for nothing there, 0 for a broken look) and the wobble.
    A weak wall or box is a black one here: no light comes back from it, but it still hides what's behind it."""
    strength, offset, gain, light, glare, smudge, edge, jitter, least, turned, photons, floor, still_mm, shot, stray, spads, target, gate_m, corner, white, near_m, rays = eye
    px, py, side, slant = px + (r - 0.001) * math.cos(way), py + (r - 0.001) * math.sin(way), 1.0 if turned else math.sqrt(0.5), math.tan(corner)
    view = signal = pull = glow = 0.0
    right, left = way - math.atan(side * slant), way + math.atan(side * slant)
    rx, ry, lx, ly = math.cos(right), math.sin(right), math.cos(left), math.sin(left)
    ahead = [k for k in range(len(boxes)) if max(ry * (px - boxes[k, 0]), ry * (px - boxes[k, 2])) + max(rx * (boxes[k, 1] - py), rx * (boxes[k, 3] - py)) >= 0
             and min(ly * (px - boxes[k, 0]), ly * (px - boxes[k, 2])) + min(lx * (boxes[k, 1] - py), lx * (boxes[k, 3] - py)) <= 0]
    for i in range(int(rays)):
        off = side * ((2 * i + 1) / rays - 1)
        angle = way + math.atan(off * slant)
        dx, dy = math.cos(angle), math.sin(angle)
        dx, dy = 1e-12 if abs(dx) < 1e-12 else dx, 1e-12 if abs(dy) < 1e-12 else dy
        across, along = max(-px / dx, (room[0] - px) / dx), max(-py / dy, (room[1] - py) / dy)
        far, square, seen = (across, abs(dx), int(dx > 0)) if across < along else (along, abs(dy), 2 + int(dy > 0))
        for k in ahead:
            a, b, c, d = (boxes[k, 0] - px) / dx, (boxes[k, 2] - px) / dx, (boxes[k, 1] - py) / dy, (boxes[k, 3] - py) / dy
            x_in, y_in = min(a, b), min(c, d)
            if max(x_in, y_in) <= min(max(a, b), max(c, d)) and 0 <= max(x_in, y_in) < far:
                far, square, seen = max(x_in, y_in), abs(dx) if x_in > y_in else abs(dy), 4 + k
        tall, shiny = 1 - abs(off) if turned else side, 0.0 if weak[seen] else shine[seen]
        share = tall * (1 - edge * (off * off + tall * tall / 3))
        back = photons * strength * shiny * square * share / max(far, near_m) ** 2
        view, signal, pull, glow = view + share, signal + back, pull + back * far, glow + shiny * share
    pull, signal, sun = pull / view, signal / view + smudge, light * glow / view / white
    if signal * min(spads, target / (signal + floor + sun)) < least or signal < least / spads + glare * sun or pull / signal > gate_m:
        return 9.999, 0.0
    metres = pull / signal * (1 + gain) + offset
    return (metres, jitter * math.sqrt(still_mm ** 2 + shot * (signal + stray * (floor + sun)) / signal ** 2) / 1000) if metres > 0 else (0.0, 0.0)


@njit(cache=True)
def see(px, py, cells, unseen, boxes):
    new = 0
    for i in np.flatnonzero(unseen & (np.hypot(cells[:, 0] - px, cells[:, 1] - py) <= SEE_M)):
        dx, dy = cells[i, 0] - px, cells[i, 1] - py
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
def row(still, wind, fold):
    push = 0.0
    for share in (0.35, -0.65):
        tip = math.copysign(math.sqrt(abs(still)), still) * FLAP_SWING / share
        push += abs(share) * (fold if tip < wind else 1.0) * ((abs(tip - wind) ** 3 - abs(wind) ** 3) / (3 * tip) if abs(tip) > 1e-6 else -wind * abs(wind))
    return push * 3 / FLAP_SWING ** 2 / (1 / 0.35 - 1 / 0.65)


@njit(cache=True)
def step(rng, move, now, room, boxes, cells, unseen, drawn, draft, obs, knobs, weak, like_chip, shine):
    power, stop, escape_ms, escape_power, escape_turn, slow, slow_share, slow_turn, ramp, dropout, noise, far, r, aim, front_ok, left_ok, nothing, quiet_ms = knobs
    thrust, drag, spin_top, spin_up, freeze_at, freeze_every, freeze_for, broken, left_push, right_push, old_nose_sees, flat_at, curve, late, missed, fold, half, left_half = drawn[:18]
    eye = drawn[18:]
    if len(eye) and old_nose_sees < math.inf:
        raise ValueError("sees_m is the old nose's sun and light is the true nose's, so this would count the sun twice")
    px, py, vx, vy, heading, spin, left_flap, right_flap, escape, side, clock, on, heard, quiet, close_front, close_left, front, left = now
    was_front, was_left, wind, hard, rush, contacts = front, left, spin_top / spin_up, 0, 0.0, 0
    go, wait, quiet_s = float(move), late % DT, quiet_ms / 1000 - 1e-9
    lands = math.inf if like_chip and rng.random() < missed else late - 1e-9
    for k in range(SUBSTEPS):
        if like_chip and (quiet * DT > quiet_s or clock >= flat_at):
            go = on = E.IDLE
        was = go if k * DT >= lands else on if heard + k * DT < quiet_s else E.IDLE
        new = go if k * DT + wait >= lands else on if heard + k * DT + wait < quiet_s else E.IDLE
        if (new != E.IDLE or wait and was != E.IDLE) and min(close_front, close_left) < stop / 1000 and escape <= 0:
            escape = math.ceil(escape_ms / 1000 / DT - 1e-9) if like_chip else escape_ms / 1000
            side = 1.0 if close_left < close_front else (-1.0, 1.0)[rng.integers(0, 2)]
        for held, spell in ((was, wait), (new, DT - wait)):
            want_l = want_r = 0.0
            if held != E.IDLE:
                fwd = power * (int(held == E.FORWARD) - int(held == E.BACK))
                turn = power * (int(held == E.RIGHT) - int(held == E.LEFT))
                if escape > 0:
                    fwd, turn = -escape_power, escape_turn * side
                elif fwd > 0 and min(front, left) < slow / 1000:
                    fwd, turn = fwd * slow_share, turn + slow_turn
                if not front_ok:
                    fwd = min(fwd, BLIND_POWER)
                turn = min(max(turn, -1.0), 1.0)
                want_l, want_r = min(max(fwd + turn, -1.0), 1.0), min(max(fwd - turn, -1.0), 1.0)
            left_flap += min(max(want_l - left_flap, -ramp * spell), ramp * spell)
            right_flap += min(max(want_r - right_flap, -ramp * spell), ramp * spell)
        escape -= 1 if like_chip else DT
        pull, shove = math.copysign(abs(left_flap) ** curve, left_flap) * left_push, math.copysign(abs(right_flap) ** curve, right_flap) * right_push
        if len(draft) == 6:
            angle = draft[1] + math.sin(2 * math.pi * clock / draft[2] + draft[4]) + math.sin(2 * math.pi * clock / draft[3] + draft[5])
            wind_x, wind_y, carry_x, carry_y = draft[0] * math.cos(angle), draft[0] * math.sin(angle), 0.0, 0.0
        else:
            wind_x, wind_y, carry_x, carry_y = draft
        ax, ay = vx - wind_x, vy - wind_y
        if like_chip:
            ahead, swing = ax * math.cos(heading) + ay * math.sin(heading), spin * FLAP_ARM
            pull, shove = row(pull, ahead + swing, fold), row(shove, ahead - swing, fold)
        push, turn = (pull + shove) / 2, (pull - shove) / 2
        old = px, py
        spin += (wind * turn - wind / spin_top ** 2 * spin * abs(spin)) * DT
        heading -= spin * DT
        speed = math.sqrt(ax * ax + ay * ay)
        vx += (thrust * push * math.cos(heading) - drag * speed * ax + carry_x) * DT
        vy += (thrust * push * math.sin(heading) - drag * speed * ay + carry_y) * DT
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
        near = [(gap(px, py, boxes[at]), at) for at in range(len(boxes)) if gap(px, py, boxes[at]) < r]
        for _, at in sorted(near) if like_chip else near:
            box = boxes[at]
            gx, gy = px - min(max(px, box[0]), box[2]), py - min(max(py, box[1]), box[3])
            away = math.sqrt(gx * gx + gy * gy)
            if away == 0 or like_chip and away >= r:
                continue
            nx, ny = gx / away, gy / away
            px, py = px + nx * (r - away), py + ny * (r - away)
            into = -(vx * nx + vy * ny)
            hit = max(hit, into)
            if into > 0:
                vx, vy = vx + into * nx, vy + into * ny
        if not fits(px, py, room, boxes, r - 1e-9):
            (px, py), vx, vy = old, 0.0, 0.0
        hard += hit > GENTLE
        contacts += hit > 0
        rush += max(math.sqrt(vx * vx + vy * vy) - GENTLE, 0.0) / SUBSTEPS
        was_read, close_front, close_left, answered = front, math.inf, math.inf, False
        if len(eye):
            saw_front = nose(px, py, heading, r, room, boxes, weak, shine, eye) if front_ok else (0.0, 0.0)
            saw_left = nose(px, py, heading + math.radians(aim), r, room, boxes, weak, shine, eye) if left_ok else (0.0, 0.0)
        else:
            true_front = sight(px, py, heading, half, r, room, boxes, weak) if front_ok else MAX_M
            true_left = sight(px, py, heading + math.radians(aim), left_half, r, room, boxes, weak) if left_ok else MAX_M
        for _ in range(3 - round(clock / DT) % 2 if like_chip else 1):
            if len(eye):
                front, left = max(saw_front[0] + saw_front[1] * rng.normal(), 0.0), max(saw_left[0] + saw_left[1] * rng.normal(), 0.0)
            else:
                lost_front, lost_left = rng.random() < dropout, rng.random() < dropout
                front, left = true_front + rng.normal(0.0, noise), true_left + rng.normal(0.0, noise)
                front, left = MAX_M if lost_front or true_front > MAX_M - 1e-9 else front, MAX_M if lost_left or true_left > MAX_M - 1e-9 else left
            if broken:
                front, left = 0.0 if rng.random() < broken else front, 0.0 if rng.random() < broken else left
            front, left = front if front_ok and front <= old_nose_sees else nothing / 1000, left if left_ok and left <= old_nose_sees else nothing / 1000
            close_front, close_left, answered = min(close_front, front), min(close_left, left), answered or front != 0
        if front_ok and clock >= freeze_at and (clock - freeze_at) % freeze_every < freeze_for:
            front, close_front, answered = was_read, was_read, False
        quiet = 0 if answered else quiet + 1
        if like_chip and quiet * DT > quiet_s:
            front = 0.0
    on, heard = (go, TICK - late) if lands < math.inf else (on, heard + TICK)
    obs[:-10] = obs[10:].copy()
    f, was_f = [(MAX_M if m > far else min(max(m, 0.0), MAX_M)) if front_ok else 0.0 for m in (front, was_front)]
    s, was_s = [(MAX_M if m > far else min(max(m, 0.0), MAX_M)) if left_ok else MAX_M for m in (left, was_left)]
    obs[-10:] = 0
    obs[-10], obs[-9] = f / MAX_M, s / MAX_M
    obs[-8], obs[-7] = min(max((f - was_f) / CHANGE_M, -1.0), 1.0), min(max((s - was_s) / CHANGE_M, -1.0), 1.0)
    obs[-6 + move] = 1
    obs[-1] = min(f, s) < BUMP_M
    now[:] = np.array([px, py, vx, vy, heading, spin, left_flap, right_flap, escape, side, clock, on, heard, quiet, close_front, close_left, front, left])
    return see(px, py, cells, unseen, boxes), hard, rush, contacts
