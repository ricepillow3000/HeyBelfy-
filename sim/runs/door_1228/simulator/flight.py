import math

import numpy as np
import sensor
from belfy_env import BACK, DT, FORWARD, IDLE, LEFT, RIGHT
from numba import njit

RADIUS_M = 0.27124332570556825
SUBSTEPS, HOLD = 3, 4
TICK = SUBSTEPS * DT
POWER, ESCAPE_POWER, ESCAPE_TURN, ESCAPE_STEPS = 0.6, 0.6, 0.5, 12
STOP_M, SLOW_M, SLOW_SHARE, SLOW_TURN = 0.45, 0.9, 0.3, 0.4
RAMP_PER_S, QUIET_S = 1.5, 0.5 - 1e-9
FLAP_SWING, FLAP_ARM_M = 0.49, 0.12
FAR_M, SHOWN_M, CHANGE_M, BUMP_M = 3.0, 4.0, 0.1, 0.05
SOFT_HIT_M_S, HIT_COST, CLOSER_PAY = 0.06, 1.0, 0.2
CELL, NO_WAY, PATH_SPOTS = 0.05, 1e6, (6, 16, 32)
LOOKS, STATE, BODY, TOLD = 40, 16, 8, 48
NOTE_M, NOTE = 3.0, 3
LANES = 32
VIEW = math.sqrt(0.5)
OFF_MIDDLE = np.zeros(LANES)
OFF_MIDDLE[:sensor.RAYS] = VIEW * ((2 * np.arange(sensor.RAYS) + 1) / sensor.RAYS - 1)
RAY_ANGLE = np.array([math.atan(off * math.tan(sensor.CORNER)) for off in OFF_MIDDLE])
VIEW_EDGE = math.atan(VIEW * math.tan(sensor.CORNER))


@njit
def gap(px, py, box):
    return math.hypot(max(box[0] - px, px - box[2], 0.0), max(box[1] - py, py - box[3], 0.0))


@njit
def inside(px, py, box):
    return (box[0] <= px) & (px <= box[2]) & (box[1] <= py) & (py <= box[3])


@njit
def not_zero(x):
    return 1e-12 if abs(x) < 1e-12 else x


@njit
def crossing(px, py, dx, dy, box):
    a, b, c, d = (box[0] - px) / dx, (box[2] - px) / dx, (box[1] - py) / dy, (box[3] - py) / dy
    return max(min(a, b), min(c, d)), min(max(a, b), max(c, d))


@njit
def ray(px, py, angle, room, boxes, reach):
    dx, dy = not_zero(math.cos(angle)), not_zero(math.sin(angle))
    best = min(max(-px / dx, (room[0] - px) / dx), max(-py / dy, (room[1] - py) / dy))
    for box in boxes:
        near, far = crossing(px, py, dx, dy, box)
        if near <= far and 0 <= near < best:
            best = near
    return min(best, reach)


@njit(error_model="numpy")
def rays_to_walls(px, py, wide, deep, dx, dy, far, square, seen):
    for i in range(LANES):
        across, along = max(-px / dx[i], (wide - px) / dx[i]), max(-py / dy[i], (deep - py) / dy[i])
        far[i] = min(along, across)
        square[i] = abs(dx[i]) if across < along else abs(dy[i])
        seen[i] = (1.0 if dx[i] > 0 else 0.0) if across < along else (3.0 if dy[i] > 0 else 2.0)


@njit(error_model="numpy")
def rays_to_box(x0, x1, y0, y1, name, dx, dy, far, square, seen):
    for i in range(LANES):
        a, b, c, d = x0 / dx[i], x1 / dx[i], y0 / dy[i], y1 / dy[i]
        x_in, y_in = min(a, b), min(c, d)
        near = max(x_in, y_in)
        hit = (near <= min(max(a, b), max(c, d))) & (0 <= near) & (near < far[i])
        far[i] = near if hit else far[i]
        square[i] = (abs(dx[i]) if x_in > y_in else abs(dy[i])) if hit else square[i]
        seen[i] = name if hit else seen[i]


@njit
def read_sensor(px, py, way, room, boxes, shine, chip):
    strength, offset, gain, light, glare, smudge, edge, jitter, least = chip
    px, py = px + (RADIUS_M - 0.001) * math.cos(way), py + (RADIUS_M - 0.001) * math.sin(way)
    right, left = way - VIEW_EDGE, way + VIEW_EDGE
    rx, ry, lx, ly = math.cos(right), math.sin(right), math.cos(left), math.sin(left)
    dx, dy, far, square, seen = np.ones((5, LANES))
    for i in range(sensor.RAYS):
        dx[i], dy[i] = not_zero(math.cos(way + RAY_ANGLE[i])), not_zero(math.sin(way + RAY_ANGLE[i]))
    rays_to_walls(px, py, room[0], room[1], dx, dy, far, square, seen)
    far[sensor.RAYS:] = -1
    for k in range(len(boxes)):
        x0, y0, x1, y1 = boxes[k]
        if (max(ry * (px - x0), ry * (px - x1)) + max(rx * (y0 - py), rx * (y1 - py)) >= 0
                and min(ly * (px - x0), ly * (px - x1)) + min(lx * (y0 - py), lx * (y1 - py)) <= 0):
            rays_to_box(x0 - px, x1 - px, y0 - py, y1 - py, 4.0 + k, dx, dy, far, square, seen)
    view = signal = pull = glow = 0.0
    for i in range(sensor.RAYS):
        shiny = shine[int(seen[i])]
        share = VIEW * (1 - edge * (OFF_MIDDLE[i] * OFF_MIDDLE[i] + VIEW * VIEW / 3))
        back = sensor.PHOTONS * strength * shiny * square[i] * share / max(far[i], sensor.NEAR_M) ** 2
        view, signal, pull, glow = view + share, signal + back, pull + back * far[i], glow + shiny * share
    pull, signal, sun = pull / view, signal / view + smudge, light * glow / view / sensor.WHITE
    too_dim = signal * min(sensor.SPADS, sensor.TARGET / (signal + sensor.FLOOR + sun)) < least
    if too_dim or signal < least / sensor.SPADS + glare * sun or pull / signal > sensor.GATE_M:
        return sensor.FAR_M, 0.0
    metres = pull / signal * (1 + gain) + offset
    if metres <= 0:
        return 0.0, 0.0
    return metres, jitter * math.sqrt(sensor.STILL_MM ** 2 + sensor.SHOT * (signal + sensor.STRAY * (sensor.FLOOR + sun)) / signal ** 2) / 1000


@njit
def near_a_box(px, py, boxes, reach):
    found = False
    for k in range(len(boxes)):
        found |= (max(boxes[k, 0] - px, px - boxes[k, 2]) < reach) & (max(boxes[k, 1] - py, py - boxes[k, 3]) < reach)
    return found


@njit
def fits(px, py, room, boxes, r):
    if min(px, py) < r or px > room[0] - r or py > room[1] - r:
        return False
    for box in boxes:
        if gap(px, py, box) < r:
            return False
    return True


@njit
def stop_into(vx, vy, nx, ny):
    into = -(vx * nx + vy * ny)
    if into > 0:
        vx, vy = vx + into * nx, vy + into * ny
    return vx, vy, into


@njit
def push_out(px, py, vx, vy, room, boxes):
    r, hit = RADIUS_M, 0.0
    for side in range(4):
        nx, ny = ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0))[side]
        if side == 0 and px < r:
            px = r
        elif side == 1 and px > room[0] - r:
            px = room[0] - r
        elif side == 2 and py < r:
            py = r
        elif side == 3 and py > room[1] - r:
            py = room[1] - r
        else:
            continue
        vx, vy, into = stop_into(vx, vy, nx, ny)
        hit = max(hit, into)
    gaps = np.empty(len(boxes))
    for k in range(len(boxes)):
        gaps[k] = gap(px, py, boxes[k])
    while len(gaps) and gaps.min() < r:
        k = gaps.argmin()
        box, gaps[k] = boxes[k], np.inf
        gx, gy = px - min(max(px, box[0]), box[2]), py - min(max(py, box[1]), box[3])
        away = math.sqrt(gx * gx + gy * gy)
        if away == 0 or away >= r:
            continue
        nx, ny = gx / away, gy / away
        px, py = px + nx * (r - away), py + ny * (r - away)
        vx, vy, into = stop_into(vx, vy, nx, ny)
        hit = max(hit, into)
    return px, py, vx, vy, hit


@njit
def flipper_push(still, wind, fold):
    push = 0.0
    for share in (0.25, -0.75):
        tip = math.copysign(math.sqrt(abs(still)), still) * FLAP_SWING / share
        push += abs(share) * (fold if tip < wind else 1.0) * ((abs(tip - wind) ** 3 - abs(wind) ** 3) / (3 * tip) if abs(tip) > 1e-6 else -wind * abs(wind))
    return push * 3 / FLAP_SWING ** 2 / (1 / 0.25 - 1 / 0.75)


@njit
def shown(metres):
    return SHOWN_M if metres > FAR_M else min(max(metres, 0.0), SHOWN_M)


@njit
def step(rng, move, now, room, boxes, drawn, draft, looks, shine):
    thrust, drag, spin_top, spin_up, curve, late, missed, fold = drawn[:BODY]
    chip = drawn[BODY:]
    px, py, vx, vy, heading, spin, left_flap, right_flap, escape, side, clock, on, heard, quiet, close, front = now
    was_front, twist, hard = front, spin_top / spin_up, 0
    go, wait = float(move), late % DT
    lands = math.inf if rng.random() < missed else late - 1e-9
    for k in range(SUBSTEPS):
        if quiet * DT > QUIET_S:
            go = on = IDLE
        was = go if k * DT >= lands else on if heard + k * DT < QUIET_S else IDLE
        new = go if k * DT + wait >= lands else on if heard + k * DT + wait < QUIET_S else IDLE
        if (new != IDLE or wait and was != IDLE) and close < STOP_M and escape <= 0:
            escape, side = ESCAPE_STEPS, (-1.0, 1.0)[rng.integers(0, 2)]
        for held, spell in ((was, wait), (new, DT - wait)):
            want_left = want_right = 0.0
            if held != IDLE:
                ahead = POWER * ((held == FORWARD) - (held == BACK))
                turn = POWER * ((held == RIGHT) - (held == LEFT))
                if escape > 0:
                    ahead, turn = -ESCAPE_POWER, ESCAPE_TURN * side
                elif ahead > 0 and front < SLOW_M:
                    ahead, turn = ahead * SLOW_SHARE, turn + SLOW_TURN
                want_left, want_right = min(max(ahead + turn, -1.0), 1.0), min(max(ahead - turn, -1.0), 1.0)
            left_flap += min(max(want_left - left_flap, -RAMP_PER_S * spell), RAMP_PER_S * spell)
            right_flap += min(max(want_right - right_flap, -RAMP_PER_S * spell), RAMP_PER_S * spell)
        escape -= 1
        angle = draft[1] + math.sin(2 * math.pi * clock / draft[2] + draft[4]) + math.sin(2 * math.pi * clock / draft[3] + draft[5])
        ax, ay = vx - draft[0] * math.cos(angle), vy - draft[0] * math.sin(angle)
        wind, swing = ax * math.cos(heading) + ay * math.sin(heading), spin * FLAP_ARM_M
        left_push = flipper_push(math.copysign(abs(left_flap) ** curve, left_flap), wind + swing, fold)
        right_push = flipper_push(math.copysign(abs(right_flap) ** curve, right_flap), wind - swing, fold)
        push, turn = (left_push + right_push) / 2, (left_push - right_push) / 2
        was_x, was_y = px, py
        spin += (twist * turn - twist / spin_top ** 2 * spin * abs(spin)) * DT
        heading -= spin * DT
        vx += (thrust * push * math.cos(heading) - drag * ax) * DT
        vy += (thrust * push * math.sin(heading) - drag * ay) * DT
        clock += DT
        px += vx * DT
        py += vy * DT
        if min(px, py) < RADIUS_M or px > room[0] - RADIUS_M or py > room[1] - RADIUS_M or near_a_box(px, py, boxes, RADIUS_M + 1e-9):
            px, py, vx, vy, hit = push_out(px, py, vx, vy, room, boxes)
            hard += hit > SOFT_HIT_M_S
            if not fits(px, py, room, boxes, RADIUS_M - 1e-9):
                px, py, vx, vy = was_x, was_y, 0.0, 0.0
        metres, wobble = read_sensor(px, py, heading, room, boxes, shine, chip)
        close, answered = math.inf, False
        for _ in range(3 - round(clock / DT) % 2):
            front = max(metres + wobble * rng.normal(), 0.0)
            rng.normal()
            close, answered = min(close, front), answered or front != 0
        quiet = 0 if answered else quiet + 1
        if quiet * DT > QUIET_S:
            front = 0.0
    on, heard = (go, TICK - late) if lands < math.inf else (on, heard + TICK)
    for k in range(len(looks) - 10):
        looks[k] = looks[k + 10]
    sees = shown(front)
    looks[-10:] = 0
    looks[-10], looks[-9] = sees / SHOWN_M, 1.0
    looks[-8] = min(max((sees - shown(was_front)) / CHANGE_M, -1.0), 1.0)
    looks[-6 + move] = 1
    looks[-1] = sees < BUMP_M
    for k, number in enumerate((px, py, vx, vy, heading, spin, left_flap, right_flap, escape, side, clock, float(on), heard, float(quiet), close, front)):
        now[k] = number
    return hard


@njit
def space(x, y, size, boxes):
    near = min(x, y, size[0] - x, size[1] - y)
    for box in boxes:
        near = min(near, gap(x, y, box))
    return near


@njit
def squeezes_in(x, y, size, boxes):
    for parts in (2, 4, 8, 16):
        most = -np.inf
        for a in range(parts):
            for b in range(parts):
                most = max(most, space(x + ((a + 0.5) / parts - 0.5) * CELL, y + ((b + 0.5) / parts - 0.5) * CELL, size, boxes))
                if most >= RADIUS_M:
                    return True
        if most < RADIUS_M - CELL * math.sqrt(2) / 2 / parts:
            return False
    return True


@njit
def free_space(nx, ny, size, boxes):
    room, near = np.empty((nx, ny)), np.empty((len(boxes), 4))
    for i in range(nx):
        for j in range(ny):
            x, y, n = (i + 0.5) * CELL, (j + 0.5) * CELL, 0
            most = min(x, y, size[0] - x, size[1] - y)
            for box in boxes:
                far = gap(x, y, box)
                most = min(most, far)
                if far < RADIUS_M + CELL:
                    near[n] = box
                    n += 1
            fine = most >= RADIUS_M or most >= RADIUS_M - CELL * math.sqrt(2) / 2 and squeezes_in(x, y, size, near[:n])
            room[i, j] = most if fine else -np.inf
    return room


@njit
def way_to(room, goal):
    nx, ny = room.shape
    way, moved = np.full((nx, ny), NO_WAY), True
    for i in range(nx):
        for j in range(ny):
            if goal[i, j]:
                way[i, j] = 0.0
    while moved:
        moved = False
        for turn in range(4):
            for a in range(nx):
                i = a if turn < 2 else nx - 1 - a
                for b in range(ny):
                    j = b if turn % 2 else ny - 1 - b
                    if room[i, j] == -np.inf or goal[i, j]:
                        continue
                    pace = CELL * (1 + 2 * min(max((RADIUS_M + 0.15 - room[i, j]) / 0.15, 0.0), 1.2))
                    p = min(way[i - 1, j] if i else NO_WAY, way[i + 1, j] if i < nx - 1 else NO_WAY)
                    q = min(way[i, j - 1] if j else NO_WAY, way[i, j + 1] if j < ny - 1 else NO_WAY)
                    here = min(p, q) + pace if abs(p - q) >= pace else (p + q + math.sqrt(2 * pace * pace - (p - q) ** 2)) / 2
                    if here < way[i, j] - 1e-4:
                        way[i, j], moved = here, True
    return way


@njit
def room_she_is_in(x, y, rects, rect_room, doors):
    for door in doors:
        if door[2] > 0 and gap(x, y, door) < RADIUS_M - 0.001:
            return -1
    for k in range(len(rects)):
        if rect_room[k] >= 0 and gap(x, y, rects[k]) == 0:
            return rect_room[k]
    return -1


@njit
def spots_in_room(room, k, rects, rect_room, doors, size, boxes):
    goal = np.zeros(room.shape, np.bool_)
    for i in range(room.shape[0]):
        for j in range(room.shape[1]):
            x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
            goal[i, j] = room[i, j] >= RADIUS_M and room_she_is_in(x, y, rects, rect_room, doors) == k and fits(x, y, size, boxes, RADIUS_M)
    return goal


@njit
def metres_to(town, h, k, x, y):
    i, j = min(max(int(x / CELL), 0), town.grid[h, 0] - 1), min(max(int(y / CELL), 0), town.grid[h, 1] - 1)
    return town.way[town.first[h, k] + i * town.grid[h, 1] + j] / 1000


@njit
def nearest_new_room(town, h, been, x, y):
    best, pick = np.inf, -1
    for k in range(town.n_rooms[h]):
        if not been >> k & 1:
            far = metres_to(town, h, k, x, y)
            if far < best:
                best, pick = far, k
    return pick, best


@njit
def tell(town, h, k, now, drawn, draft, looks, left, out):
    x, y, heading = now[0], now[1], now[4]
    c, s = math.cos(heading), math.sin(heading)
    thrust, drag, spin_top, spin_up, curve, late, _, fold = drawn[:BODY]
    out[:] = 0
    out[0], out[1], out[2] = (now[2] * c + now[3] * s) / 0.1, (now[3] * c - now[2] * s) / 0.1, now[5] / 0.3
    out[3], out[4], out[5] = now[6], now[7], max(now[8], 0) / 12 * now[9]
    clock = now[10]
    angle = draft[1] + math.sin(2 * math.pi * clock / draft[2] + draft[4]) + math.sin(2 * math.pi * clock / draft[3] + draft[5]) - heading
    out[6], out[7] = draft[0] * math.cos(angle) / 0.05, draft[0] * math.sin(angle) / 0.05
    out[8], out[9], out[10], out[11] = math.log(thrust / 0.0053), (drag - 0.29) * 10, math.log(spin_top / 0.48), spin_up / 20
    out[12], out[13], out[46], out[47] = curve - 1.5, late * 5, (POWER - 0.8) * 5, fold
    if k >= 0:
        ny, base = town.grid[h, 1], town.first[h, k]
        i, j, spot, gate = min(int(x / CELL), town.grid[h, 0] - 1), min(int(y / CELL), ny - 1), 0, -1
        out[14] = min(town.way[base + i * ny + j] / 1000, 8.0) / 4
        for taken in range(600):
            for d in range(len(town.doors[h])):
                if gate < 0 and town.doors[h, d, 2] > 0 and inside((i + 0.5) * CELL, (j + 0.5) * CELL, town.doors[h, d]):
                    gate = d
            if gate >= 0 and spot == len(PATH_SPOTS):
                break
            bi, bj, here, fall = i, j, float(town.way[base + i * ny + j]), 0.0
            for di in range(-1, 2):
                for dj in range(-1, 2):
                    a, b = i + di, j + dj
                    if (di or dj) and 0 <= a < town.grid[h, 0] and 0 <= b < ny:
                        drop = (here - town.way[base + a * ny + b]) / math.sqrt(di * di + dj * dj)
                        if drop > fall:
                            fall, bi, bj = drop, a, b
            i, j = bi, bj
            if spot < len(PATH_SPOTS) and taken + 1 == PATH_SPOTS[spot]:
                dx, dy = (i + 0.5) * CELL - x, (j + 0.5) * CELL - y
                out[15 + 2 * spot], out[16 + 2 * spot] = dx * c + dy * s, dy * c - dx * s
                spot += 1
        if gate >= 0:
            door = town.doors[h, gate]
            dx, dy, flat = (door[0] + door[2]) / 2 - x, (door[1] + door[3]) / 2 - y, door[2] - door[0] > door[3] - door[1]
            ahead, aside = (s, c) if flat else (c, -s)
            sign = 1.0 if ahead * out[19] + aside * out[20] >= 0 else -1.0
            out[41], out[42] = min(max(dx * c + dy * s, -3.0), 3.0), min(max(dy * c - dx * s, -3.0), 3.0)
            out[43], out[44], out[45] = sign * ahead, sign * aside, (max(door[2] - door[0], door[3] - door[1]) - 2 * RADIUS_M) * 5
    for a in range(8):
        out[21 + a] = (ray(x, y, heading + a * math.pi / 4, town.size[h], town.boxes[h, :town.n_boxes[h]], 2.0 + RADIUS_M) - RADIUS_M) / 2
    out[29:39] = looks[-10:]
    out[39], out[40] = left, k >= 0


@njit
def tell_all(town, home, been, now, drawn, draft, looks, ticks, whole, out):
    row = np.zeros(TOLD)
    for e in range(len(home)):
        k, _ = nearest_new_room(town, home[e], been[e], now[e, 0], now[e, 1])
        tell(town, home[e], k, now[e], drawn[e], draft[e], looks[e], 1 - ticks[e] / whole[e], row)
        out[e] = row


@njit
def enter(rng, town, h, near, facing, now, drawn, draft, looks, shine):
    boxes, told = town.boxes[h, :town.n_boxes[h]], np.zeros(TOLD)
    for tries in range(5000):
        x, y = rng.uniform(RADIUS_M, town.size[h, 0] - RADIUS_M), rng.uniform(RADIUS_M, town.size[h, 1] - RADIUS_M)
        here = room_she_is_in(x, y, town.rects[h], town.rect_room[h], town.doors[h])
        if here < 0 or not fits(x, y, town.size[h], boxes, RADIUS_M + 0.02):
            continue
        k, far = nearest_new_room(town, h, 1 << here, x, y)
        if far < 60 and (far <= near or tries >= 3000) or tries >= 4000:
            break
    else:
        raise ValueError("no free spot to start in this home")
    now[:] = 0
    now[0], now[1] = x, y
    tell(town, h, k, now, drawn, draft, looks, 1.0, told)
    now[4] = math.atan2(told[18], told[17]) + rng.uniform(-facing, facing)
    looks[:] = 0
    after = now.copy()
    step(rng, IDLE, after, town.size[h], boxes, drawn, draft, looks, shine)
    looks[-8:-1] = 0
    now[13], now[14], now[15] = after[13] > 0, after[14], after[15]
    return 1 << here


@njit
def fly(rng, town, home, moves, now, drawn, draft, looks, been, ticks, whole, shine, pay, over, news, hits):
    for e in range(len(home)):
        h, boxes = home[e], town.boxes[home[e], :town.n_boxes[home[e]]]
        k, before = nearest_new_room(town, h, been[e], now[e, 0], now[e, 1])
        news[e], hits[e] = 0, 0
        for _ in range(HOLD):
            hits[e] += step(rng, moves[e], now[e], town.size[h], boxes, drawn[e], draft[e], looks[e], shine[e])
            draft[e, 1] += draft[e, 6] * TICK
            ticks[e] += 1
            here = room_she_is_in(now[e, 0], now[e, 1], town.rects[h], town.rect_room[h], town.doors[h])
            if here >= 0 and not been[e] >> here & 1:
                been[e] |= 1 << here
                news[e] += 1
        closer = before - metres_to(town, h, k, now[e, 0], now[e, 1]) if k >= 0 else 0.0
        pay[e] = news[e] + CLOSER_PAY * closer - HIT_COST * hits[e]
        over[e] = ticks[e] >= whole[e] or been[e] == (1 << town.n_rooms[h]) - 1


@njit
def perfect_door_note(town, home, now, out):
    out[:] = 0
    for e in range(len(home)):
        h = home[e]
        x, y, a = now[e, 0], now[e, 1], now[e, 4]
        c, s = math.cos(a), math.sin(a)
        clear = ray(x, y, a, town.size[h], town.boxes[h, :town.n_boxes[h]], NOTE_M + RADIUS_M)
        best = np.inf
        for door in town.doors[h]:
            if door[2] <= 0:
                continue
            near, far = crossing(x, y, not_zero(c), not_zero(s), door)
            if near <= far and far > 0 and clear >= near and near < best:
                best = near
                dx, dy = (door[0] + door[2]) / 2 - x, (door[1] + door[3]) / 2 - y
                out[e, 0], out[e, 1], out[e, 2] = 1, (dx * c + dy * s) / 2, (dy * c - dx * s) / 2
