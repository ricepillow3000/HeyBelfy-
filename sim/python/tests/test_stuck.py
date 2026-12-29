import json
import pathlib

import numpy as np
import pytest

import belfy_env as E
from belfy_env import BACK, FORWARD, IDLE, LEFT, RIGHT, BlankRoomEnv

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "godot" / "fixtures" / "obs_cases.json"


def _start(heading_to_middle=False):
    env = BlankRoomEnv(senses="v2")
    obs, _ = env.reset(seed=5)
    assert np.linalg.norm(env.goal - env.pos) > 1.0 and obs[16] == 0.0
    if heading_to_middle:
        env.heading = float(np.arctan2(*(env.room / 2 - env.pos)[::-1]))
    return env


def _fly(env, actions):
    counts, slots = [], []
    for a in actions:
        obs, _, done, cut, _ = env.step(a)
        assert not (done or cut)
        counts.append(env.stuck)
        slots.append(float(obs[16]))
    return counts, slots


def _value(n):
    return float(np.float32(min(n / E.STUCK_LOOKS, 1.0)))


def test_stuck_numbers_sit_beside_radius_and_slot_16_is_stuck():
    assert (E.STUCK_WINDOW, E.STUCK_MOVE, E.STUCK_LOOKS) == (20, 0.08, 50)
    assert E.V2_SLOTS[16] == "stuck" and "battery_drain" not in E.V2_SLOTS
    assert E.LOOK["v2"] == 31
    assert E.RESERVED == set(range(17, 25)) | {28, 29, 30}


@pytest.mark.parametrize("pattern", [[IDLE], [LEFT, RIGHT]], ids=["hover", "twitch"])
def test_hover_and_twitch_count_every_look(pattern):
    counts, slots = _fly(_start(), pattern * (80 // len(pattern)))
    assert counts == list(range(1, 81))
    assert slots == [_value(n) for n in counts]
    assert slots[-1] == 1.0


def test_forward_back_dither_counts_as_stuck():
    counts, _ = _fly(_start(), [FORWARD, BACK] * 40)
    assert counts == list(range(1, 81))


def test_wedged_against_a_wall_counts_as_stuck():
    env = _start()
    env.heading = 0.0
    env.pos = np.array([env.room[0] - E.RADIUS - 0.01, env.pos[1]])
    counts, slots = _fly(env, [FORWARD] * 120)
    assert counts[-1] >= 60 and slots[-1] == 1.0


def test_slow_straight_drift_is_not_stuck():
    env = _start(heading_to_middle=True)
    counts, _ = _fly(env, ([FORWARD] + [IDLE] * 9) * 10)
    assert np.linalg.norm(env.vel) < E.GENTLE_SPEED
    assert counts[30:] == [0] * 70


def test_real_motion_resets_the_count():
    env = _start(heading_to_middle=True)
    _fly(env, [IDLE] * 30)
    counts, slots = _fly(env, [FORWARD] * 20)
    assert counts[-1] == 0 and slots[-1] == 0.0


def test_the_move_edge_is_exact():
    assert E.next_stuck(7, E.STUCK_MOVE) == 0
    assert E.next_stuck(7, float(np.nextafter(E.STUCK_MOVE, 0))) == 8


def test_reset_clears_the_count():
    env = _start()
    _fly(env, [IDLE] * 60)
    obs, _ = env.reset(seed=6)
    assert env.stuck == 0 and obs[16] == 0.0


def test_fixture_carries_the_stuck_numbers_and_table_from_python():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert (data["stuck_window"], data["stuck_move"], data["stuck_looks"]) == (E.STUCK_WINDOW, E.STUCK_MOVE, E.STUCK_LOOKS)
    assert "net" in data["stuck_rule"] and "start" in data["stuck_rule"]
    assert data["stuck_table"] == [min(n / E.STUCK_LOOKS, 1.0) for n in range(E.STUCK_LOOKS + 2)]
    trip = data["stuck_trip"]
    assert len(trip["actions"]) == len(trip["pos"]) == len(trip["stuck"])
    assert max(trip["stuck"]) == 1.0 and 0.0 in trip["stuck"][31:]


def test_the_window_is_exactly_20_looks_back_and_starts_at_the_trip_start():
    env = _start()
    spot = env.pos + (env.room / 2 - env.pos) / np.linalg.norm(env.room / 2 - env.pos) * 0.1
    counts = []
    env.step(IDLE)
    for _ in range(30):
        env.pos, env.vel = spot.copy(), np.zeros(2)
        env.step(IDLE)
        counts.append(env.stuck)
    assert counts == [0] * 20 + list(range(1, 11))
