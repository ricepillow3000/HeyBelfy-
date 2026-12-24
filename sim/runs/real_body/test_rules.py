import io
import itertools
import json
import math
import os
import pathlib
import re
import runpy
import socket
import string
import sys
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace
from urllib.parse import unquote

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import balance
import balloon
import body
import compare
import flight_log
import real_body
import score
import trip
import wasm_pico
from pretend_pico import INO, READ_EVERY_MS, Pico, World
from real_body import (
    BODY,
    MAX_M,
    SLOTS,
    STACK,
    TICK,
    Firmware,
    RealBodyEnv,
    pool,
    status_look,
)
from twin_flight import HOLD_EVERY, SECONDS, TRIP, held

RAW = json.loads(pathlib.Path(os.environ.get("BODY", HERE / "body.json")).read_text(encoding="utf-8"))
CALM = {"sensor_noise_m": 0.0, "sensor_dropout": 0.0, "draft_m_s": 0.0, "front_present": True, "left_present": True,
        "balloons_present": True, "flap_motors_present": True, "buzzer_present": False}
STILL = {"sensor_broken_rate": 0.0, "sensor_wobble_deg": 0.0}


def cases(count):
    return ((seed, np.random.default_rng(seed)) for seed in range(10_000, 10_000 + count))


def saved(folder, raw):
    path = folder / "body.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def a_body(rng, folder, **fixed):
    inches, count, layout = float(rng.uniform(24, 40)), int(rng.integers(1, 4)), str(rng.choice(body.LAYOUTS))
    values = {"balloon_diameter_in": inches, "balloon_count": count, "balloon_layout": layout, **balloon.numbers(inches, count, layout),
              "lift_g": 500.0, "sensor2_left_deg": float(rng.uniform(5, 60)), **CALM, **fixed}
    return saved(folder, {**RAW, **{key: {**RAW[key], "value": value} for key, value in values.items()}})


def a_room(rng):
    size = rng.integers(60, 121, 2) / 20
    corners, sides = rng.uniform(0, size, (int(rng.integers(0, 7)), 2)), rng.uniform(0.1, 1.2, (6, 2))
    boxes = [[*corner, *np.minimum(corner + side, size)] for corner, side in zip(corners, sides)]
    return {"seed": int(rng.integers(10_000, 2 ** 31)), "size": size.tolist(), "boxes": np.array(boxes, float).reshape(-1, 4)}


def room_left(env):
    middles = env.pos + np.outer(env.offsets, [math.cos(env.heading), math.sin(env.heading)])
    gaps = [min(*m, *(env.room - m)) for m in middles]
    gaps += [math.hypot(*(m - np.clip(m, box[:2], box[2:]))) for m in middles for box in env.boxes]
    return min(gaps) - env.radius


def a_pose(rng, env):
    while True:
        room = a_room(rng)
        env.room, env.boxes = np.array(room["size"]), room["boxes"]
        for _ in range(20):
            env.pos, env.heading = rng.uniform(0, env.room), float(rng.uniform(-np.pi, np.pi))
            if room_left(env) >= 0:
                env.vel, env.spin = rng.uniform(-0.3, 0.3, 2), float(rng.uniform(-1, 1))
                return {"room": env.room.tolist(), "boxes": env.boxes.tolist(), "pos": env.pos.tolist(), "heading": env.heading}


class Coin:
    def __init__(self, side):
        self.side = side

    def choice(self, sides):
        return self.side

    def integers(self, n):
        return int(self.side > 0)

    def random(self):
        return 1.0


class Clock:
    def __init__(self):
        self.ms = 0

    def __call__(self):
        return self.ms


def test_she_is_never_inside_a_wall_a_box_or_a_person_at_the_start_or_after_any_step(tmp_path):
    houses = {}
    for seed, rng in cases(150):
        house = int(rng.integers(10_000, 10_002)), int(rng.choice([0, 5, 6, 7])), int(rng.choice([0, 4]))
        if house not in houses:
            houses[house] = pool([house[0]], [house[1]], house[2])[0]
        count = int(rng.integers(1, 3))
        path = a_body(rng, tmp_path, balloon_count=count, balloon_diameter_in=float(rng.uniform(24, 38 if count == 1 else 29)))
        env = RealBodyEnv(homes=[houses[house]], shake=True, body_path=path)
        env.reset(seed=seed)
        assert room_left(env) > -1e-6, (seed, house, env.radius, env.offsets, "start")
        for step in range(12):
            env.vel, env.spin, seen, unseen = rng.uniform(-0.3, 0.3, 2), float(rng.uniform(-1, 1)), env.floor_seen(), env._unseen.copy()
            new_floor = env.step(int(rng.integers(5)))[-1]["new_floor"]
            assert room_left(env) > -1e-6, (seed, house, env.radius, env.offsets, step)
            assert not (env._unseen & ~unseen).any() and env.floor_seen() == pytest.approx(seen + new_floor), (seed, house, step)
            for spot in env._floor[unseen & ~env._unseen]:
                line = env.pos + np.linspace(0, 1, 200)[:, None] * (spot - env.pos)
                assert np.linalg.norm(spot - env.pos) <= real_body.SEE_M + 1e-9, (seed, house, step, spot)
                assert not any(((line > box[:2]) & (line < box[2:])).all(1).any() for box in env.boxes), (seed, house, step, spot)


def nose(env):
    return env.pos + max(env.offsets) * np.array([math.cos(env.heading), math.sin(env.heading)])


def clear(env, spots):
    return ((spots > 0) & (spots < env.room)).all() and not any(((spots > box[:2]) & (spots < box[2:])).all(1).any() for box in env.boxes)


def flown(env, room, boxes, pos, heading, vel, spin, draft, power):
    env.room, env.boxes, env.pos, env.heading, env.vel, env.spin, env.draft, env.clock = np.array(room), boxes, np.array(pos), heading, np.array(vel), spin, draft, 0.0
    before, hit, after = nose(env), env._fly(np.array(power)), nose(env)
    at = room, boxes, pos, heading, vel, spin
    assert room_left(env) > -1e-6 and clear(env, before + np.linspace(0, 1, 20)[:, None] * (after - before)), at
    for gap, aim in zip(env.gaps(), env.aims):
        way = np.array([math.cos(env.heading + aim), math.sin(env.heading + aim)])
        assert room_left(env) - 1e-6 <= gap <= MAX_M + 1e-9 and clear(env, after + np.linspace(0, env.radius + gap - 0.002, 60)[:, None] * way), (at, aim, gap)
    return [*env.pos, env.heading, *env.vel, env.spin, hit, env.gaps()[0]]


def test_any_body_stays_out_of_things_sees_through_none_never_speeds_up_by_itself_and_goes_the_same_way_turned_or_mirrored(tmp_path):
    for seed, rng in cases(150):
        env = RealBodyEnv(body_path=a_body(rng, tmp_path))
        env.reset(seed=seed)
        body_now = env.physics = real_body.shaken(rng, env.ranges)
        for _ in range(4):
            at, flap = a_pose(rng, env), int(rng.integers(2))
            air, start, periods, phases = float(rng.integers(2) * rng.uniform(0, 0.25)), float(rng.uniform(-3, 3)), rng.uniform(30, 120, 2), rng.uniform(-3, 3, 2)
            for step in range(12):
                (w, d), (x0, y0, x1, y1), boxes, (x, y), h = env.room, env.boxes.T, env.boxes, env.pos, env.heading
                (vx, vy), spin, (left, right) = rng.uniform(-1, 1, 2), float(rng.uniform(-3, 3)), flap * rng.uniform(-1, 1, 2)
                turned = flown(env, (d, w), np.stack([d - y1, x0, d - y0, x1], 1), (d - y, x), h + np.pi / 2, (-vy, vx), spin, (air, start + np.pi / 2, periods, phases), (left, right))
                mirrored = flown(env, (w, d), np.stack([x0, d - y1, x1, d - y0], 1), (x, d - y), -h, (vx, -vy), -spin, (air, -start, periods, phases + np.pi), (right, left))
                fastest = max(math.hypot(vx, vy), air + flap * math.sqrt(body_now.thrust / body_now.drag)), max(abs(spin), flap * body_now.spin_top)
                x, y, h, vx, vy, spin, hit, ahead = flown(env, (w, d), boxes, (x, y), h, (vx, vy), spin, (air, start, periods, phases), (left, right))
                assert turned == pytest.approx([d - y, x, h + np.pi / 2, -vy, vx, spin, hit, ahead], abs=1e-9), (seed, at, step)
                assert mirrored == pytest.approx([x, d - y, -h, vx, -vy, -spin, hit, ahead], abs=1e-9), (seed, at, step)
                assert math.hypot(vx, vy) <= fastest[0] + 1e-12 and abs(spin) <= fastest[1] + 1e-12, (seed, at, step)


def test_any_body_flies_the_same_trip_from_the_same_seed_whatever_it_flew_before_and_never_reads_past_its_reach(tmp_path):
    houses = pool([10_000, 10_001], [0, 5])
    for seed, rng in cases(40):
        far, moves = float(rng.uniform(1, 3)), rng.integers(0, 5, 40)
        path = a_body(rng, tmp_path, balloon_count=1, sensor_max_m=far, sensor_noise_m=0.2, sensor_dropout=0.1, draft_m_s=0.1, left_present=bool(rng.integers(2)))
        fresh, used = (RealBodyEnv(homes=houses, shake=True, body_path=path) for _ in range(2))
        used.reset(seed=seed + 1)
        used.step(1)
        trips = []
        for env in (fresh, used):
            looks, rewards = [env.reset(seed=seed)[0]], []
            for move in moves:
                look, reward, *_ = env.step(int(move))
                looks.append(look)
                rewards.append(reward)
            trips.append((np.array(looks), np.array(rewards), env.pos, env.vel, env.floor_seen()))
        assert all(map(np.array_equal, *trips)), (seed, far)
        readings = trips[0][0].reshape(-1, len(SLOTS))[:, :2]
        assert all(map(env.observation_space.contains, trips[0][0])) and ((readings >= 0) & (readings <= far / MAX_M + 1e-6) | (readings == 1)).all(), (seed, far)


BOTH_SIMS = "real_body.py and fast.py share this bug, so fix both together: "


@pytest.mark.xfail(strict=True, reason=BOTH_SIMS + "pushed clear of one piece, she is pulled back to the next one and stops dead")
def test_a_wall_made_of_two_flush_pieces_flies_like_one_wall():
    env, ways = RealBodyEnv(), []
    env.reset(seed=10_000)
    for pieces in ([[0, 0, 4, 1]], [[0, 0, 2, 1], [2, 0, 4, 1]], [[2, 0, 4, 1], [0, 0, 2, 1]]):
        ways.append(flown(env, (4.0, 4.0), np.array(pieces, float), (1.99, 1 + env.radius), 0.0, (0.1, -0.01), 0.0, env.draft, (0.0, 0.0)))
    assert ways[1] == pytest.approx(ways[0]) and ways[2] == pytest.approx(ways[0])


def test_a_house_with_no_free_start_spot_is_refused_and_never_starts_her_stuck(tmp_path):
    refused = 0
    for seed, rng in cases(40):
        lane = float(rng.uniform(0.61, 0.95))
        walls = np.array([[0, 0, 6, 1], [0, 1 + lane, 6, 3]]).round(2)
        house = {"seed": 10_000 + seed, "size": [6.0, 3.0], "boxes": walls, "nest": [0.5, 1 + lane / 2]}
        env = RealBodyEnv(homes=[house], body_path=a_body(rng, tmp_path, balloon_diameter_in=float(rng.uniform(30, 50))))
        try:
            env.reset(seed=seed)
        except ValueError as why:
            assert "no free spot" in str(why), (seed, why)
            assert len(env.offsets) > 1 or 2 * env.radius > lane - 0.1, (seed, lane, env.radius)
            refused += 1
        else:
            assert room_left(env) > -1e-6, (seed, lane, env.radius, env.offsets)
    assert 0 < refused < 40


def test_parts_heavier_than_her_lift_never_leave_the_floor_in_either_sim(tmp_path):
    parts = [key for key in RAW if key.startswith("part_")]
    flew = set()
    for seed, rng in cases(60):
        grams = {key: sorted(rng.uniform(0, 12, 2).tolist()) for key in parts}
        lift = sum(map(sum, grams.values())) / 2 + float(rng.choice([-1, 1])) * float(rng.uniform(0.1, 30))
        env = RealBodyEnv(body_path=a_body(rng, tmp_path, **grams, lift_g=lift))
        twin = RealBodyEnv(body_path=a_body(rng, tmp_path))
        floats = lift > sum(map(sum, grams.values())) / 2
        for one in (env, twin):
            one.reset(seed=seed)
            one.room, one.boxes, one.pos = np.array([30.0, 30.0]), np.zeros((0, 4)), np.array([15.0, 15.0])
        world = World(twin, {**STILL, **env.body}, rng)
        for _ in range(10):
            env.step(1)
            world.fly(300, (0.6, 0.6))
        moved = [bool(np.linalg.norm(one.pos - 15.0) > 1e-6) for one in (env, twin)]
        assert moved == [floats, floats], (seed, lift, grams)
        flew.add(floats)
    assert flew == {True, False}


WRONG = {"flag": ["false", "true", 0, 1, None, []], "layout": ["in_a_ring", "", None, 1, ["stacked"]],
         "count": [0, -1, 2.5, "2", True, None, math.nan], "pair": [8.2, [9.0, 8.0], ["8", "9"], [8.2, math.inf], [math.nan, 9.0], [0.1], [1.0, 2.0, 3.0], [-2.0, 9.0], None, "8"],
         "number": ["70", "", True, None, math.nan, math.inf, -math.inf, [0.05], {}]}


def kind(key):
    named = {"balloon_layout": "layout", "balloon_count": "count"}
    return named.get(key) or ("flag" if key.endswith("_present") else "pair" if key.startswith("part_") or "_range_" in key else "number")


def refused(folder, raw):
    with pytest.raises(ValueError) as why:
        body.load(saved(folder, raw))
    return str(why.value)


def test_breaking_any_one_body_number_any_way_is_refused_by_name(tmp_path):
    raw = {**RAW, "part_camera_g": {**RAW["part_battery_g"]}}
    body.load(saved(tmp_path, raw))
    for key, right in raw.items():
        for value in WRONG[kind(key)]:
            assert key in refused(tmp_path, {**raw, key: {**right, "value": value}}), (key, value)
        for entry in (0.4, None, [], {}, {"unit": "g"}):
            assert key in refused(tmp_path, {**raw, key: entry}), (key, entry)
    for key in RAW:
        assert key in refused(tmp_path, {k: v for k, v in raw.items() if k != key}), key
    for seed, rng in cases(50):
        gone = [str(key) for key in rng.choice(list(RAW), 3, replace=False)]
        said = refused(tmp_path, {k: v for k, v in raw.items() if k not in gone})
        assert all(key in said for key in gone), (seed, gone, said)


SHARES = ("sensor_dropout", "wifi_loss_rate", "default_power", "escape_power", "escape_turn", "slow_share", "slow_turn")
FROM_0 = ("battery_v", "sensor_noise_m", "wifi_delay_ms", "draft_m_s")
SIZES = [key for key in RAW if kind(key) == "number" and key not in (*SHARES, *FROM_0, "lift_g")]
RANGES = [key for key in RAW if "_range_" in key and key != "lift_range_g"]
ORDER = (("stop_mm", "slow_mm"), ("sensor_min_m", "sensor_max_m"))


def test_body_numbers_that_cannot_be_true_together_are_refused_by_name(tmp_path):
    def with_values(**values):
        return {**RAW, **{key: {**RAW[key], "value": value} for key, value in values.items()}}

    for seed, rng in cases(12):
        off = float(rng.uniform(0.001, 5))
        for key in SIZES:
            for value in (0, -off):
                assert key in refused(tmp_path, with_values(**{key: value})), (seed, key, value)
        for key in RANGES:
            assert key in refused(tmp_path, with_values(**{key: [0, off]})), (seed, key, off)
        for key in SHARES + FROM_0:
            assert key in refused(tmp_path, with_values(**{key: -off})), (seed, key, -off)
        for key in SHARES:
            assert key in refused(tmp_path, with_values(**{key: 1 + off})), (seed, key, 1 + off)
        for low, high in ORDER:
            top = float(rng.uniform(0.1, 1000))
            said = refused(tmp_path, with_values(**{low: top + off * int(rng.integers(2)), high: top}))
            assert low in said and high in said, (seed, low, high, top)
        body.load(saved(tmp_path, with_values(**{key: 0 for key in SHARES + FROM_0}, lift_g=-off, stop_mm=off, slow_mm=off + 0.01)))


def nearest_deg(points, out, around_deg):
    way = np.array([math.cos(math.radians(around_deg)), math.sin(math.radians(around_deg))])
    seen = points - out * way
    return float(np.degrees(np.arccos(np.clip(seen @ way / np.linalg.norm(seen, axis=1), -1, 1))).min())


def test_her_flap_enters_sensor_2s_view_only_past_the_widest_spot_balance_py_gives(tmp_path):
    flap, ring_m = balance.LAYOUT["flap"], balance.LAYOUT["ring_below_seam_m"]
    motor = math.radians(next(p["around_deg"] for p in balance.LAYOUT["parts"] if p["name"] == "motor_front_left"))
    for seed, rng in cases(15):
        values = body.load(a_body(rng, tmp_path, balloon_count=1, sensor_fov_deg=float(rng.uniform(15, 40))))
        half, widest = values["sensor_fov_deg"] / 2, balance.widest_sensor_spot(values)
        out = balance.skin(values["body_radius_m"], ring_m)[0]
        swings = np.concatenate([rng.uniform(-flap["swing_deg"], flap["swing_deg"], 2000), rng.choice([-1, 1], 2000) * flap["swing_deg"]])
        swing, reach = motor + np.radians(swings), flap["starts_m"] + flap["long_m"] * rng.uniform(0, 1, 4000)
        points = out * np.array([[math.cos(motor), math.sin(motor)]]) + reach[:, None] * np.stack([np.cos(swing), np.sin(swing)], 1)
        assert nearest_deg(points, out, rng.uniform(0, widest)) > half - 0.3, (seed, values["body_radius_m"], half, widest)
        assert nearest_deg(points, out, widest + 1) < half + 0.3, (seed, values["body_radius_m"], half, widest)


def test_the_pretend_picos_sensors_read_from_her_front_skin_to_the_first_thing_in_the_way(tmp_path):
    seen, clock = 0, Clock()
    for seed, rng in cases(150):
        env = RealBodyEnv(body_path=a_body(rng, tmp_path))
        env.reset(seed=seed)
        at = a_pose(rng, env)
        pico = Pico(clock, World(env, {**STILL, **env.body}, rng), rng, {**env.body, "battery_v": 0})
        clock.ms += READ_EVERY_MS
        pico.tof_read(clock.ms)
        ahead = np.array([math.cos(env.heading), math.sin(env.heading)])
        nose = env.pos + max(env.offsets) * ahead
        for mm, aim, gap in zip(pico.dist, (0.0, math.radians(env.body["sensor2_left_deg"])), env.gaps()):
            way = np.array([math.cos(env.heading + aim), math.sin(env.heading + aim)])
            along = nose + np.linspace(0, env.radius + min(gap, MAX_M) - 0.002, 400)[:, None] * way
            assert ((along > 0) & (along < env.room)).all(), (seed, at, aim, gap)
            assert not any(((along > box[:2]) & (along < box[2:])).all(1).any() for box in env.boxes), (seed, at, aim, gap)
            if gap < MAX_M - 1e-6:
                past = nose + (env.radius + gap + 0.0005) * way
                solid = any((past >= box[:2] - 1e-3).all() and (past <= box[2:] + 1e-3).all() for box in env.boxes)
                assert solid or (past <= 1e-3).any() or (past >= env.room - 1e-3).any(), (seed, at, aim, gap)
            if gap < env.body["sensor_max_m"] - 0.001:
                assert abs(mm - gap * 1000) <= 0.51, (seed, at, aim, gap, mm)
                seen += 1
            elif gap > env.body["sensor_max_m"] + 0.001:
                assert mm == 9999, (seed, at, aim, gap, mm)
    assert seen > 100


MANUAL = {0: ("idle",), 1: ("manual", 0.6, 0.0), 2: ("manual", -0.6, 0.0), 3: ("manual", 0.0, -0.6), 4: ("manual", 0.0, 0.6)}


@pytest.mark.parametrize("escape_ms", (1150, pytest.param(1200, marks=pytest.mark.xfail(strict=True, reason=BOTH_SIMS + "1.2 s of backing off takes 13 ticks, not 12"))))
def test_the_sims_reflex_and_the_pretend_picos_want_the_same_power_all_through_any_run_of_moves_and_readings(escape_ms, monkeypatch):
    monkeypatch.setattr("pretend_pico.ESCAPE_MS", escape_ms)
    for seed, rng in cases(1000):
        side, eyes, log = float(rng.choice([-1, 1])), [bool(v) for v in rng.random(2) < 0.7], []
        values = {**BODY, "front_present": eyes[0], "left_present": eyes[1], "ramp_per_s": 1e6, "escape_ms": escape_ms}
        sim, pico = Firmware(values), Pico(lambda: 5000, None, Coin(side), values)
        for tick in range(40):
            if tick == 0 or rng.random() < 0.2:
                log.append((tick, int(rng.integers(5)), [int(rng.integers(0, 1500)) if fitted and rng.random() < 0.8 else 9999 for fitted in eyes]))
            _, move, mm = log[-1]
            pico.set_mode(*MANUAL[move])
            pico.dist = mm
            assert np.allclose(sim.tick(move, mm[0] / 1000, mm[1] / 1000, Coin(side)), pico.decide(5000 + 100 * tick), atol=1e-6), (seed, tick, log, eyes, side)


def firmware_number(pattern):
    found = set(re.findall(pattern, INO))
    assert len(found) == 1, (pattern, found)
    return float(found.pop())


def test_every_firmware_number_in_body_json_is_the_number_in_the_firmware():
    ino = {name.lower(): firmware_number(rf"const \w+ {name} = ([\d.]+)f?;")
           for name in ("STOP_MM", "SLOW_MM", "ESCAPE_MS", "QUIET_MS", "RAMP_PER_S", "FLAP_HZ")}
    ino |= {"default_power": firmware_number(r'arg\("speed"\)\.toFloat\(\) : ([\d.]+)f'), "escape_power": firmware_number(r"fwd = -([\d.]+)f;"),
            "escape_turn": firmware_number(r"turn = ([\d.]+)f \* escapeTurn"), "slow_share": firmware_number(r"fwd \*= ([\d.]+)f"),
            "slow_turn": firmware_number(r"-([\d.]+)f \* TOF_ANGLED_SIDE"), "sensor_far_mm": firmware_number(r"distMm\[i\] = (\d{2,});")}
    assert {key: entry["value"] for key, entry in RAW.items() if entry["source"] == "belfy_pico.ino"} == ino
    assert compare.SLOW_MM == ino["slow_mm"]
    assert real_body.BLIND_POWER == firmware_number(r"min\(fwd, ([\d.]+)f\)")


def test_sensor_2_points_to_the_same_spot_on_her_left_everywhere():
    side = float(re.search(r"TOF_ANGLED_SIDE = (-?\d)", INO)[1])
    drawn = next(p["around_deg"] for p in balance.LAYOUT["parts"] if p["name"] == "sensor2")
    told = re.findall(r"one points (-?[\d.]+) degrees to her left", (HERE / "LAPTOP.md").read_text(encoding="utf-8"), re.IGNORECASE)
    assert BODY["sensor2_left_deg"] * side < 0
    assert {float(deg) for deg in told} == {drawn} == {BODY["sensor2_left_deg"]}


def modes(steps, seconds, clock):
    pico = Pico(clock, None, Coin(1.0), {**BODY, "front_present": True, "left_present": False, "buzzer_present": False})
    steps, found, start = sorted(steps), [], clock.ms
    for ms in range(0, round(seconds * 1000), 10):
        clock.ms = start + ms
        while steps and steps[0][0] * 1000 <= ms:
            pico.cmd({"go": steps.pop(0)[1]})
        pico.loop()
        if not found or found[-1][1] != pico.mode:
            found.append((ms / 1000, pico.mode))
    return found


def test_the_twin_trip_gives_the_same_modes_however_late_each_message_lands(capsys):
    right = modes(TRIP, SECONDS, Clock())
    assert len(right) > 8
    for seed, rng in cases(6):
        late = [(at + float(rng.uniform(0, 0.2)), go) for at, go in TRIP]
        got = modes(late, SECONDS, Clock())
        assert [mode for _, mode in got] == [mode for _, mode in right], (seed, late)
        assert all(abs(a - b) <= 0.21 for (a, _), (b, _) in zip(got, right)), (seed, got, right)


def test_a_held_key_goes_out_every_0_15_s_from_the_press_to_the_release():
    for seed, rng in cases(500):
        start, long = float(rng.uniform(0, 20)), float(rng.uniform(0, 5))
        ats = [at for at, _ in held("left", start, start + long)]
        assert ats[0] == start and 0 <= start + long - ats[-1] + 1e-6 < HOLD_EVERY + 2e-6, (seed, start, long)
        assert np.diff(ats) == pytest.approx([HOLD_EVERY] * (len(ats) - 1)), (seed, start, long)


def test_a_move_every_tick_keeps_her_flying_when_each_one_lands_up_to_0_19_s_late(capsys):
    for seed, rng in cases(8):
        sent = [(k * TICK + float(rng.uniform(0, 0.19)), "forward") for k in range(40)]
        assert [mode for _, mode in modes(sent, 39 * TICK, Clock())][-1:] == ["manual"], seed
        assert [mode for _, mode in modes(sent, 39 * TICK, Clock())].count("idle") <= 1, (seed, sent)
        gone = int(rng.integers(5, 30))
        assert [mode for _, mode in modes(sent[:gone] + sent[gone + 2:], 39 * TICK, Clock())].count("idle") >= 1, (seed, gone)


LETTERS = string.printable + "\t\n\r\0%&=+\"'\\é٣🙂"


def any_text(rng, longest=12):
    return "".join(rng.choice(list(LETTERS), int(rng.integers(0, longest))))


def test_any_request_gets_an_answer_and_her_real_code_hears_it_in_one_piece():
    pico = Pico(Clock(), None, Coin(1.0), {**BODY, "buzzer_present": False})
    for seed, rng in cases(2000):
        go = str(rng.choice(["forward", "back", "left", "right", any_text(rng)]))
        args = {"go": go, "speed": str(rng.choice([any_text(rng), "1e999", "-1e999", ".", "0.5"])), any_text(rng): any_text(rng)}
        path = str(rng.choice(["/cmd", "/status", "/" + any_text(rng)]))
        code, _, text, _ = pico.answer(path, args)
        assert code in (200, 400, 404) and np.isfinite(pico.decide(0)).all(), (seed, path, args)
        if path == "/status":
            json.loads(text)
        line, real = io.StringIO(), wasm_pico.Firmware.__new__(wasm_pico.Firmware)
        real.lock, real.node = threading.Lock(), SimpleNamespace(stdin=line, stdout=io.StringIO("{}"))
        real.ask(path, args)
        said = line.getvalue()
        assert said.count("\n") == 1 and said.endswith("\n"), (seed, path, args)
        assert [unquote(word) for word in said[:-1].split("\t")] == ["ask", path, *itertools.chain(*args.items())], (seed, path, args)


def a_look(rng, **extra):
    return {"mode": str(rng.choice(["idle", "manual"])), "forward_mm": int(rng.integers(0, 3000)), "angled_mm": int(rng.integers(0, 3000)),
            "tof_ok": rng.integers(0, 2, 2).tolist(), "battery_v": 3.9, "power_left": float(rng.uniform(-1, 1)),
            "power_right": float(rng.uniform(-1, 1)), "escaping": bool(rng.integers(2)), "rssi": -50, "uptime_s": 1, **extra}


def a_log(rng, spoiled=0.0):
    log = []
    for k in range(int(rng.integers(0, 30))):
        text = json.dumps(a_look(rng))
        if rng.random() < spoiled:
            text = str(rng.choice(["", "null", "5", "[]", "{}", '"hi"', text[:int(rng.integers(len(text)))], '{"mode": "idle"}', any_text(rng),
                                   json.dumps(a_look(rng, tof_ok=1)), json.dumps(a_look(rng, forward_mm=None))]))
        code = int(rng.choice([200, 200, 200, 0]))
        look = {"path": "/status", "query": {}, "body": text if code else ""}
        told = {"path": "/cmd", "query": {"go": str(rng.choice(["forward", "stop"]))}, "body": "ok" if code else ""}
        log.append({"t": k / 10, **(look if rng.random() < 0.7 else told), "status_code": code, "rtt_ms": float(rng.uniform(1, 90))})
    return log


def verdicts(result):
    return [check(result[key]) if result[key] is not None else False for _, key, _, _, check in compare.LIMITS]


def test_no_flight_log_crashes_the_twin_check_and_one_with_nothing_to_compare_never_passes(tmp_path):
    for seed, rng in cases(250):
        logs = []
        for _ in range(2):
            lines = [json.dumps(r) for r in a_log(rng, spoiled=0.4)]
            lines += [str(rng.choice(["5", "[]", "{}", any_text(rng).replace("\n", ""), json.dumps({"t": None, "path": "/status"})]))]
            path = tmp_path / "log.jsonl"
            path.write_text("\n".join(lines), encoding="utf-8")
            logs.append(compare.load(path))
        result = compare.twin(logs[0][0], logs[1][0])
        said = compare.verdict(result)
        compare.table(["a", "b"], [compare.summarize(*log) for log in logs])
        assert result["paired_looks"] or not all(verdicts(result)) and " NO" in said, (seed, logs)
    for a, b in itertools.product(([], a_log(np.random.default_rng(10_000))), repeat=2):
        assert a and b or not all(verdicts(compare.twin(a, b)))


def test_two_flights_whose_looks_never_line_up_are_a_fail_and_the_same_flight_twice_is_a_pass():
    for seed, rng in cases(200):
        same, late = a_look(rng, mode="manual", tof_ok=[1, 1], forward_mm=1500), float(rng.uniform(0.2, 0.8))
        told = [{"t": float(k), "path": "/cmd", "query": {"go": "forward"}, "status_code": 200, "body": "ok", "rtt_ms": 9.0} for k in range(8)]
        looks = [{**line, "t": line["t"] + 0.05, "path": "/status", "query": {}, "body": json.dumps(same)} for line in told]
        shifted = [{**line, "t": line["t"] + late} for line in looks]
        assert all(verdicts(compare.twin(told + looks, told + looks))), (seed, same)
        apart = compare.twin(sorted(told + looks, key=lambda r: r["t"]), sorted(told + shifted, key=lambda r: r["t"]))
        assert apart["paired_looks"] == 0 and not all(verdicts(apart)), (seed, same, late, apart)


def test_the_order_lines_were_written_in_never_changes_a_flight_logs_numbers(tmp_path):
    for seed, rng in cases(200):
        log = a_log(rng)
        said = []
        for order in (range(len(log)), rng.permutation(len(log))):
            path = tmp_path / "log.jsonl"
            path.write_text("".join(json.dumps(log[k]) + "\n" for k in order), encoding="utf-8")
            said.append(compare.summarize(*compare.load(path)))
        assert said[0] == said[1], (seed, log)


REPLIES = [f"HTTP/1.1 {code}\r\nContent-Type: {kind}\r\nContent-Length: {len(text)}\r\n\r\n{text}".encode()
           for code, kind, text in (("200 OK", "application/json", '{"mode":"idle"}'), ("400 Bad Request", "text/plain", "unknown go"))]


def test_a_reply_cut_at_any_byte_is_logged_as_lost_and_a_whole_one_never_is(tmp_path):
    waiting = []

    def answer(listener):
        while True:
            try:
                talk, _ = listener.accept()
            except OSError:
                return
            with talk:
                heard = b""
                while b"\r\n\r\n" not in heard:
                    heard += talk.recv(1024)
                talk.sendall(waiting.pop())

    listener, log = socket.create_server(("127.0.0.1", 0)), tmp_path / "flight.jsonl"
    threading.Thread(target=answer, args=(listener,), daemon=True).start()
    proxy = flight_log.make_proxy("0", f"127.0.0.1:{listener.getsockname()[1]}", log, timeout=60)
    proxy.daemon_threads = False
    threading.Thread(target=proxy.serve_forever, args=(0.02,), daemon=True).start()
    cuts = [(reply, cut) for reply in REPLIES for cut in range(len(reply) + 1)]
    got = []
    for reply, cut in cuts:
        waiting.append(reply[:cut])
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{proxy.server_port}/status", timeout=60) as heard:
                got.append((heard.status, heard.read()))
        except urllib.error.HTTPError as heard:
            got.append((heard.code, heard.read()))
    proxy.shutdown()
    proxy.server_close()
    listener.close()
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == len(cuts)
    for (reply, cut), line, (code, text) in zip(cuts, lines, got):
        whole = int(reply[9:12]), reply.split(b"\r\n\r\n")[1]
        assert (line["status_code"], line["body"].encode()) == (whole if cut == len(reply) else (0, b"")), (reply[:cut], line)
        assert (code, text) == (whole if cut == len(reply) else (504, b"")), (reply[:cut], code, text)


def test_clay_at_the_clay_spot_hangs_her_level_for_any_weights(tmp_path):
    parts = [key for key in RAW if key.startswith("part_")]
    for seed, rng in cases(150):
        grams = {key: sorted(rng.uniform(0, 20, 2).tolist()) for key in parts}
        values = body.load(a_body(rng, tmp_path, balloon_count=1, **grams))
        end, clay = int(rng.integers(2)), float(rng.uniform(0.5, 60))
        placed = balance.places(values, end)
        assert sum(part[0] for part in placed) == pytest.approx(body.parts_g(values)[end]), (seed, end, grams)
        forward, left = balance.clay_spot(placed, clay)
        level = balance.tilt([*placed, (clay, forward / 100, left / 100, balance.half_thick(values["body_radius_m"]))])
        assert level == pytest.approx((0, 0), abs=1e-6), (seed, end, clay, grams)


def test_a_brain_made_for_another_tick_look_or_slot_order_is_refused_before_she_flies(tmp_path):
    made = json.loads(score.BRAIN.read_text(encoding="utf-8"))
    score.load(score.BRAIN)
    for seed, rng in cases(20):
        order = [int(k) for k in rng.permutation(len(SLOTS))]
        for key, value in (("tick_s", TICK * float(rng.uniform(1.05, 3))), ("slots", [SLOTS[k] for k in order]),
                           ("n_stack", STACK + int(rng.integers(1, 5))), ("look", len(SLOTS) + int(rng.integers(1, 5)))):
            path = tmp_path / "brain.json"
            path.write_text(json.dumps({**made, key: value}), encoding="utf-8")
            if value != made[key]:
                with pytest.raises(ValueError) as why:
                    score.load(path)
                assert key in str(why.value), (seed, key, value)
        path.write_text(json.dumps({k: v for k, v in made.items() if k != "tick_s"}), encoding="utf-8")
        with pytest.raises(ValueError, match="tick_s"):
            score.load(path)


def test_score_refuses_a_misspelled_word_or_a_level_with_no_bar_before_any_flying():
    good = ["judged", "still", "shaken", "brain.json", "checkpoint.zip"]
    for seed, rng in cases(400):
        words = [str(w) for w in rng.choice(good, int(rng.integers(0, 3)), replace=False)]
        mode, levels = str(rng.choice(["practice", "valid"])), tuple(int(v) for v in rng.choice([0, 9], int(rng.integers(1, 3)), replace=False))
        valid, picked, paths = score.asked([mode, *words], levels, 0)
        assert valid == (mode == "valid") and set(picked) | set(paths) >= set(words), (seed, mode, words)
        letters = list(str(rng.choice([mode, "judged", "still", "shaken"])))
        k = int(rng.integers(len(letters) - 1))
        letters[k:k + 2] = letters[k + 1], letters[k]
        typo = "".join(letters)
        if typo not in (*good, "practice", "valid"):
            for args in ([typo, *words], [mode, *words, typo], []):
                with pytest.raises(SystemExit):
                    score.asked(args, levels, 0)
        level = int(rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 10]))
        score.asked([mode, *words], (*levels, level), 4)
        with pytest.raises(SystemExit, match=str(level)):
            score.asked([mode, *words], (*levels, level), 0)


def test_the_laptops_look_is_the_sims_look_for_any_sensor_reach_and_eyes(tmp_path):
    for seed, rng in cases(120):
        env = RealBodyEnv(body_path=a_body(rng, tmp_path, sensor_max_m=float(rng.uniform(1, 4)), left_present=bool(rng.integers(2))))
        env.reset(seed=seed)
        boards = []
        for _ in range(2):
            at = a_pose(rng, env)
            env.vel, env.spin = np.zeros(2), 0.0
            obs = env.step(0)[0]
            far, fitted = env.body["sensor_far_mm"], env.fitted
            mm = [gap * 1000 if ok else far for gap, ok in zip(env.gaps(), fitted)]
            boards.append({"forward_mm": mm[0], "angled_mm": mm[1], "tof_ok": [int(ok) for ok in fitted]})
        told = status_look(boards[1], 0, boards[0], env.body["sensor_max_m"])
        assert obs[-len(SLOTS):] == pytest.approx(told, abs=1e-5), (seed, at, env.body["sensor_max_m"], boards)


def test_her_balloons_are_listed_front_first_evenly_around_her_middle():
    for seed, rng in cases(1000):
        radius, count, layout = float(rng.uniform(0.05, 1)), int(rng.integers(1, 12)), str(rng.choice(body.LAYOUTS))
        spots = body.offsets(radius, count, layout)
        assert spots[0] == max(spots) and sum(spots) == pytest.approx(0, abs=1e-9), (seed, radius, count, layout, spots)
        assert np.diff(spots) == pytest.approx([-2 * radius] * (len(spots) - 1)), (seed, radius, count, layout, spots)
        assert len(spots) == (count if layout == "side_by_side" else 1), (seed, count, layout)


def spoil(rng, thing):
    """Changes one random number, word or list length, or drops one label, however deep in thing."""
    keys = [*thing] if isinstance(thing, dict) else range(len(thing))
    key = keys[int(rng.integers(len(keys)))]
    value = thing[key]
    if isinstance(thing, dict) and rng.random() < 0.3:
        return key, "dropped", thing.pop(key)
    if isinstance(value, dict) or isinstance(value, list) and value and rng.random() < 0.95:
        return key, spoil(rng, value)
    if isinstance(value, list):
        thing[key] = value[:-1] or [0]
    elif isinstance(value, str):
        thing[key] = str(rng.choice([word for word in ("left", "reflex", "lost", "working", value + "?") if word != value]))
    else:
        thing[key] = not value if isinstance(value, bool) else 0.5 if value is None else float(rng.choice([value + 0.001, value - 1, math.nan]))
    return key, value, thing[key]


@pytest.fixture(scope="module")
def flight():
    return json.dumps(trip.fly(10_212, plan="site85_10aa8e7b", sensors_on="both", seconds=30))


def test_one_thing_changed_or_dropped_anywhere_in_a_saved_trip_is_a_lie_and_the_true_trip_has_none(flight):
    told = json.loads(flight)
    assert trip.lies(told) == [] and {"reflex", "forward"} < set(told["modes"]) and max(told["hits"]) > 0
    for seed, rng in cases(40):
        told = json.loads(flight)
        change = spoil(rng, told)
        assert trip.lies(told), (seed, change)


def test_a_saved_trip_cut_short_is_a_lie_even_without_its_length(flight):
    short = trip.fly(10_212, plan="site85_10aa8e7b", sensors_on="both", seconds=15)
    cut = {**json.loads(flight), **{key: json.loads(flight)[key][:len(short[key])] for key in trip.PER_STEP}, "floor_seen_m2": short["floor_seen_m2"]}
    assert trip.lies(cut) and trip.lies({key: value for key, value in cut.items() if key != "seconds"})


@pytest.mark.parametrize("name", ("pilot", "super_brain.json", "{folder}/code.py:Player"))
def test_a_saved_trip_cant_name_another_brain_or_pick_code_to_run(name, flight, tmp_path):
    (tmp_path / "code.py").write_text(f"open({str(tmp_path / 'ran')!r}, 'w')\nclass Player:\n    reset = lambda self: None\n", encoding="utf-8")
    told = {**json.loads(flight), "brain": name.format(folder=tmp_path)}
    one_step = {**told, **{key: told[key][:1] for key in trip.PER_STEP}}
    found = trip.lies(one_step), trip.lies(told)
    assert not (tmp_path / "ran").exists() and all(found)


def test_the_flights_kept_for_the_film_are_true_and_whole():
    folder = HERE / "beam_film"
    seconds = json.loads((folder / "table.json").read_text(encoding="utf-8"))["seconds"]
    for name in ("both", "nose"):
        told = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
        assert trip.lies(told) == [] and len(told["path"]) == round(seconds / real_body.DT) + 1


def test_a_saved_trip_says_she_heard_a_number_only_when_her_brain_got_one(tmp_path):
    env = trip.Recorded("both", body_path=a_body(np.random.default_rng(0), tmp_path, balloon_count=1))
    env.reset(seed=10_000)
    env.room, env.boxes, env.heading, far = np.array([30.0, 30.0]), np.zeros((0, 4)), 0.0, env.body["sensor_max_m"]
    for past in np.linspace(-1e-4, 1e-4, 41):
        env.pos = np.array([30 - env.radius - far - past, 15.0])
        env._read()
        assert isinstance(env.rows[-1]["heard"][0], str) == (env.rows[-1]["reads"][0] > far), (past, env.rows[-1])


def test_a_saved_trip_is_only_written_over_when_you_say_so_and_a_stopped_save_leaves_it_whole(tmp_path, monkeypatch):
    out, real = tmp_path / "trip.json", open
    out.write_text("an old trip", encoding="utf-8")

    def full_disk(file, mode="r", *args, **kwargs):
        if mode[0] in "wx":
            with real(file, mode, *args, **kwargs) as half:
                half.write("half a trip")
            raise OSError("the disk is full")
        return real(file, mode, *args, **kwargs)

    for flags, opens, stop in ([], real, SystemExit), (["--replace"], full_disk, OSError):
        monkeypatch.setattr(sys, "argv", ["trip.py", "--seconds", "3", "--out", str(out), *flags])
        monkeypatch.setattr("builtins.open", opens)
        with pytest.raises(stop):
            runpy.run_path(str(HERE / "trip.py"), run_name="__main__")
        assert out.read_text(encoding="utf-8") == "an old trip" and [*tmp_path.iterdir()] == [out]
    monkeypatch.setattr("builtins.open", real)
    runpy.run_path(str(HERE / "trip.py"), run_name="__main__")
    assert trip.lies(json.loads(out.read_text(encoding="utf-8"))) == [] and [*tmp_path.iterdir()] == [out]
