"""Her two balloon seal is drawn at its real size, shows her own face, and still floats with everything added. Run: python -m pytest test_two.py"""

import numpy as np
import pytest

pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

import live
import scene
import two
from belfy3d import LONG, SWING, WIDE

PLAN = {"head": ((0.195, 0, 0.055), 122), "body": ((-0.215, 0, -0.03), 0), "hinge": (0.08, 0.17, -0.13), "hind": (0.15, 0.125), "long": 1.10}
WEIGHED = 52.3
GRAMS = {
    "chip, buzzer, front sensor": (6.8, 6.8), "2 motors": (8.8, 9.0), "2 motor cards": (1, 2), "battery": (8.2, 8.2), "booster": (0.7, 1),
    "switch and small parts": (1.3, 2), "tape": (2, 4), "solder": (0.3, 1), "side fins": (3.1, 3.9), "wire": (3.7, 9), "motor legs": (0.6, 1.6),
    "spine rod": (1.3, 3), "wheel and its wire": (1.95, 2.35), "tape for the cone": (0.1, 0.2), "whiskers": (0.03, 0.08), "spots": (0.05, 0.12), "lift lost where the balloons press": (0.06, 0.08),
}
RIBBED, FILM = (24, 48), (8, 12)


def spread(mesh):
    a, b, c = mesh[0][mesh[2].reshape(-1, 3)].transpose(1, 0, 2)
    return np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 4


def own(points, spot, tip):
    return (points - spot) @ two.nose_up(tip)


def test_the_balloons_and_fins_are_their_real_size():
    drawn = two.BODIES["spare"]()
    for part, name in (("balloon front", "head"), ("balloon back", "body")):
        size = np.ptp(own(drawn[part][1][0][1][0] + drawn[part][0], *PLAN[name]), 0)
        middle = own(drawn[part][1][0][1][0] + drawn[part][0], *PLAN[name])
        print(name, "foil, cm:", (size * 100).round(1), "her weighed 28 inch balloon, full:", 54.2, 54.2, 32.5)
        assert np.abs(size - (0.5425, 0.5425, 0.325)).max() < 0.012 and np.abs(middle.max(0) + middle.min(0)).max() < 0.012
    for side, way in (("left", 1), ("right", -1)):
        spot, meshes, _ = drawn[f"{side} row"]
        fin = next(mesh for look, mesh in meshes if look == "fin")
        assert np.allclose(spot, np.array(PLAN["hinge"]) * (1, way, 1)) and abs(spread(fin) / (LONG * WIDE) - 1) < 0.02
        assert (fin[0][:, 1] * way > -0.08).all() and fin[0][:, 2].min() < -0.1
    hind = [mesh for look, mesh in drawn["body"][1] if look == "fin"]
    long, wide = PLAN["hind"]
    print("hind flippers, cm2:", [round(spread(m) * 1e4) for m in hind], "plan", long * wide * 1e4)
    assert len(hind) == 2 and all(abs(spread(m) / (long * wide) - 1) < 0.02 for m in hind)
    every = np.concatenate([mesh[0] + spot for spot, meshes, _ in drawn.values() for look, mesh in meshes if look != "slate"])
    size = np.ptp(every[every[:, 2] > -0.6], 0)
    print("all of her, m:", size.round(2))
    assert abs(size[0] - PLAN["long"]) < 0.02 and size[1] < 0.75


def test_her_own_face_is_on_the_front_and_nothing_covers_it():
    drawn = two.BODIES["spare"]()
    (look, (points, _, _, uvs)) = drawn["balloon front"][1][0]
    picture, today, flat = scene.PRINTS[look].astype(int), scene.face().astype(int), own(points, *PLAN["head"])
    ahead = np.flatnonzero((flat[:, 2] < -0.02) & (np.hypot(flat[:, 0], flat[:, 1]) < 0.24))
    down, across = ((1 - uvs[ahead, 1]) * picture.shape[0]).astype(int), (uvs[ahead, 0] * picture.shape[1]).astype(int)
    shown = (picture[down, across] < 60).all(1)
    want = (today[(today.shape[0] / 2 - (flat[ahead, 0] + 0.03) * 1200).astype(int).clip(0, today.shape[0] - 1), (today.shape[1] / 2 + flat[ahead, 1] * 1200).astype(int)] < 60).all(1)
    print(f"dark dots of her face: {want.sum()} in today's print, {shown.sum()} drawn, {(want & shown).sum()} in the same spot")
    assert want.sum() > 500 and (want ^ shown).sum() < 0.05 * want.sum()
    ink = points[ahead[shown]][::5]
    assert ink[:, 0].min() > 0.2
    others = np.concatenate([points[-4 * 865 :], drawn["balloon back"][1][0][1][0], *(mesh[0] for _, mesh in drawn["body"][1])])
    others = others[(others[:, 0] > ink[:, 0].min()) & (abs(others[:, 1]) < abs(ink[:, 1]).max() + 0.01)]
    for tilt in np.radians((-15, 0, 15, 30)):
        toward, up = np.array((np.cos(tilt), 0, np.sin(tilt))), np.array((-np.sin(tilt), 0, np.cos(tilt)))
        gap = np.hypot(ink[:, None, 1] - others[None, :, 1], (ink @ up)[:, None] - (others @ up)[None])
        hidden = ((gap < 0.004) & ((others @ toward)[None] > (ink @ toward)[:, None])).any(1)
        print(f"from {np.degrees(tilt):.0f} degrees up: {hidden.sum()} of {len(ink)} dark dots covered")
        assert not hidden.any()


def test_a_whole_flap_and_the_parked_fins_miss_her():
    drawn = two.BODIES["spare"]()
    for side in ("left", "right"):
        spot, meshes, axis = drawn[f"{side} row"]
        film = next(mesh[0] for look, mesh in meshes if look == "fin")
        a = np.array(axis)
        parked = np.radians(two.SEAL["parked"])
        for angle in (*np.linspace(-SWING, SWING, 15), parked):
            turned = film * np.cos(angle) + np.cross(a, film) * np.sin(angle) + np.outer(film @ a, a) * (1 - np.cos(angle)) + spot
            assert min((np.linalg.norm(own(turned, *PLAN[k]) / (two.R, two.R, scene.HALF), axis=1)).min() for k in ("head", "body")) > 1
            if angle == parked:
                assert turned[:, 0].mean() < spot[0] - 0.05


def test_she_still_floats_with_everything_added():
    meshes, n, dice = two.BODIES["spare"]()["body"][1], 200_000, np.random.default_rng(7)
    flat, cone = sum(spread(m) for look, m in meshes if look == "fin"), sum(spread(m) for look, m in meshes if look == "foil")
    parts = GRAMS | {"hind flippers": tuple(k * flat for k in RIBBED), "tail cone": tuple(k * cone for k in FILM)}
    lift = WEIGHED + dice.normal(0, 0.5, n) + 105.8 * dice.triangular(-0.03, 0, 0.03, n) - 0.37 * dice.uniform(-3, 3, n)
    spare = lift - sum(dice.uniform(*k, n) for k in parts.values())
    print(f"hind flippers {parts['hind flippers']}, cone {parts['tail cone']}, spare {np.percentile(spare, (5, 50, 95)).round(2)} g, floats in {(spare > 0).mean():.1%}")
    assert (spare > 0).mean() >= 0.9


def test_nobody_gets_the_seal_without_asking(monkeypatch):
    got = []
    monkeypatch.setattr("sys.argv", ["live.py"])
    monkeypatch.setattr(live.newton.viewer, "ViewerGL", lambda **k: None)
    monkeypatch.setattr(live, "Show", lambda viewer, row, body: got.append(body) or (_ for _ in ()).throw(SystemExit))
    with pytest.raises(SystemExit):
        live.main()
    assert got == ["today"]
