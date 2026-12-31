"""With height and nod locked, does Belfy in NVIDIA's Newton fly the same path as in our flat simulator?

The line was set before the first run: 3 cm and 2 degrees after up to a minute of free flight, and 1 cm for her sensor.
Both take 0.01 s steps, and they're compared until either one backs away from a wall, our flat one touches something,
or her chip first tells the flippers something different (it slows down at 0.90 m, so a hair's difference can flip it).
"""

import numpy as np
import pytest

pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

from belfy3d import HERE, SHARE, B, Belfys

STILL, CARRIED, STROKE = (np.load(HERE / f"flat_{name}.npz") for name in ("path", "air", "stroke"))


def gaps(saved=STILL, air=0.0, share=B["share"], **change):
    longest = np.argsort(-saved["free"].sum(0), kind="stable")[:200]
    crew = Belfys(longest, flat=True, air=air, share=share, jitter=0.0, missed=0.0)
    for name, times in change.items():
        if name == "inertia":
            crew.model.body_inertia.assign(crew.model.body_inertia.numpy() * times)
            crew.model.body_inv_inertia.assign(crew.model.body_inv_inertia.numpy() / times)
        else:
            getattr(crew.body, name).assign(getattr(crew.body, name).numpy() * times)
    far, turned, seen, calm = [], [], [], []
    for k, move in enumerate(saved["plan"]):
        crew.one_look(np.full(crew.n, move))
        x, y, _, _, _, qz, qw = crew.places().T
        flat = {name: saved[name][k][longest] for name in ("x", "y", "heading", "front", "left", "right")}
        off = np.degrees(2 * np.arctan2(qz, qw) - flat["heading"])
        far.append(np.hypot(x - flat["x"], y - flat["y"]))
        turned.append(np.abs((off + 180) % 360 - 180))
        both = (crew.front < 3) & (flat["front"] < 3) & (crew.front > 0) & (flat["front"] > 0)
        seen.append(np.where(both, np.abs(crew.front - flat["front"]), 0))
        same = np.abs(crew.left - flat["left"]) + np.abs(crew.right - flat["right"]) < 1e-3
        calm.append((crew.escape <= 0) & same)
    free = saved["free"][:, longest] & np.logical_and.accumulate(calm)
    print(f"compared {free.sum() * 0.3 / 60:.0f} minutes of flight, {int(free[-1].sum())} of {crew.n} trips for the whole minute")
    return [np.where(free, part, 0) for part in (np.array(far), np.array(turned), np.array(seen))]


@pytest.mark.parametrize(("path", "air", "share"), [(STILL, 0.0, 0.25), (CARRIED, 0.05, 0.25), (STROKE, 0.0, 0.35)], ids=["still air", "moving air", "her chip's stroke"])
def test_same_path_as_the_flat_simulator(path, air, share):
    far, turned, _ = gaps(path, air, share)
    print(f"worst gap {far.max() * 100:.2f} cm, middle trip {np.median(far.max(0)) * 100:.2f} cm, worst turn {turned.max():.2f} degrees")
    assert far.max() < 0.03
    assert turned.max() < 2


def test_furniture_keeps_her_chips_stroke_and_the_walls_paint():
    crew = Belfys(np.arange(0, 1200, 300), furniture=1, share=0.35)
    paint, old = crew.shine.numpy(), crew.exam["shine"]
    worst = max(np.abs(paint[i, : 4 + n] - old[i, : 4 + n]).max() for i, n in enumerate(crew.home[:, 4].astype(int)))
    print(f"with furniture on, the stroke is {crew.knob[SHARE]} and the walls' paint moved by at most {worst}")
    assert crew.knob[SHARE] == np.float32(0.35)
    assert worst == 0


def test_locked_belfy_stays_upright_after_bumps():
    crew, worst = Belfys(np.arange(100), flat=True), 0
    for _ in range(150):
        crew.fly(np.full(crew.n, 1))
        x, y = crew.places()[:, 3:5].T
        worst = max(worst, np.degrees(np.arccos(np.clip(1 - 2 * (x**2 + y**2), -1, 1))).max())
    print(f"worst tilt {worst:.2f} degrees")
    assert worst < 0.1


def test_same_sensor_reading():
    _, _, seen = gaps()
    print(f"sensor gap: middle trip {np.median(seen.max(0)) * 100:.2f} cm, 95 of 100 looks under {np.percentile(seen[seen > 0], 95) * 100:.2f} cm")
    assert np.percentile(seen[seen > 0], 95) < 0.01


@pytest.mark.parametrize("mistake", [{"cda": 1.1}, {"plate": 0.9}, {"inertia": 1.5}, {"give": 0.5}])
def test_planted_mistakes_are_caught(mistake):
    far, turned, _ = gaps(**mistake)
    print(f"{mistake}: worst gap {far.max() * 100:.1f} cm, turn {turned.max():.1f} degrees")
    assert far.max() >= 0.03 or turned.max() >= 2


def test_free_belfy_is_as_fast_as_the_locked_one():
    speed = []
    for flat in (True, False):
        crew = Belfys(np.arange(100), flat=flat, open_air=True, missed=0.0)
        for _ in range(50):
            crew.fly(np.full(crew.n, 1))
        before = crew.places()[:, :2]
        for _ in range(10):
            crew.fly(np.full(crew.n, 1))
        speed.append(np.hypot(*(crew.places()[:, :2] - before).T) / 12)
    print(f"top speed: locked {np.median(speed[0]) * 100:.2f} cm/s, free {np.median(speed[1]) * 100:.2f}, worst gap {np.abs(speed[1] / speed[0] - 1).max():.1%}")
    assert np.abs(speed[1] / speed[0] - 1).max() < 0.05


@pytest.mark.parametrize("flat", [True, False])
def test_moving_air_carries_a_still_belfy_along(flat):
    crew = Belfys(np.arange(200), flat=flat, open_air=True, air=0.05)
    speed = crew.now.body_qd.numpy()
    speed[:, :3] = crew.breeze()
    crew.now.body_qd.assign(speed)
    worst = 0
    for _ in range(50):
        crew.fly(np.zeros(crew.n, int))
        worst = max(worst, np.linalg.norm(crew.now.body_qd.numpy()[:, :3] - crew.breeze(), axis=1).max() / 0.05)
    print(f"flat={flat}: worst difference from the air's own speed in a minute {worst:.1%}")
    assert worst < 0.02


def turned_a_while(flat):
    crew, facing = Belfys(np.arange(100), flat=flat, open_air=True, missed=0.0), []
    for _ in range(60):
        crew.one_look(np.full(crew.n, 3))
        facing.append(2 * np.arctan2(*crew.places()[:, 5:7].T))
    return np.unwrap(facing[-20:], axis=0)[[0, -1]].T @ (-1, 1) / 5.7


def test_free_belfy_turns_like_the_locked_one():
    locked, free = turned_a_while(True), turned_a_while(False)
    print(f"turning: locked {np.median(locked):.3f} rad/s, free {np.median(free):.3f}, worst gap {np.abs(free / locked - 1).max():.1%}")
    assert np.abs(free / locked - 1).max() < 0.05


@pytest.mark.parametrize("where", [{"flat": True, "open_air": True}, {"furniture": 1}])
def test_she_rests_after_a_minute_in_3d_too(where):
    crew, pushing, idle = Belfys(np.arange(50), missed=0.0, rest=5, **where), [], []
    for _ in range(230):
        crew.one_look(np.full(crew.n, 3))
        pushing.append(np.maximum(np.abs(crew.left), np.abs(crew.right)) >= 0.02)
        idle.append(crew.looks[:, -6] == 1)
    pushing, idle = np.array(pushing), np.array(idle)
    assert pushing[:200].all()
    assert not pushing[202:217].any()
    assert idle[202:217].all()
    assert pushing[220:].all()


def test_warm_air_brings_her_back_to_her_height():
    crew = Belfys(np.arange(100), open_air=True)
    pose = crew.now.body_q.numpy()
    began = pose[:, 2].copy()
    pose[:, 2] += 0.1
    crew.now.body_q.assign(pose)
    for _ in range(33):
        crew.fly(np.zeros(crew.n, int))
    off = np.abs(crew.places()[:, 2] - began)
    print(f"10 cm too high, and after 40 seconds the worst one is {off.max() * 100:.1f} cm off")
    assert off.max() < 0.08


def test_her_low_weight_pulls_her_upright():
    crew = Belfys(np.arange(100), open_air=True)
    pose = crew.now.body_q.numpy()
    pose[:, 3:] = (np.sin(np.radians(2.5)), 0, 0, np.cos(np.radians(2.5)))
    crew.now.body_q.assign(pose)
    tilt = []
    for _ in range(8):
        crew.one_look(np.zeros(crew.n, int))
        x, y = crew.places()[:, 3:5].T
        tilt.append(np.degrees(np.arccos(1 - 2 * (x**2 + y**2))))
    print("tipped 5 degrees, the middle one leans:", np.median(tilt, 1).round(2), "every 0.3 s")
    assert np.median(tilt, 1)[1] < 2.5
    assert np.median(tilt, 1)[5:].max() < 3
