"""The lying seal is drawn at the sizes in shape.json, and today's Belfy looks the same as before. Run: python -m pytest test_seal.py"""

import json
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

import scene
import seal

SHEET = json.loads((Path(__file__).parent / "shape.json").read_text(encoding="utf-8"))
MIRROR = np.array((1, -1, 1))


@pytest.mark.parametrize("name", ["main", "spare"])
def test_the_seal_is_as_big_as_shape_json_says(name):
    s = {k: row["value"] for k, row in SHEET[name].items() if k != "about"}
    drawn = seal.BODIES[name]()
    points = {part: np.concatenate([mesh[0] for look, mesh in meshes]) + spot for part, (spot, meshes, _) in drawn.items()}
    skins = np.concatenate([p for part, p in points.items() if part.startswith("balloon")])
    halves = [np.array(middle) + sign * np.array(half) for middle, half in zip(s["balloon_middles"], s["balloon_half_sizes"], strict=True) for sign in (-1, 1)]
    want = np.array([np.min(halves, 0), np.max(halves, 0)])
    print(name, "foil, cm:", (np.ptp(skins, axis=0) * 100).round(1), "shape.json:", (np.ptp(want, axis=0) * 100).round(1))
    assert np.abs(np.array([skins.min(0), skins.max(0)]) - want).max() < 0.012

    glass = next(mesh[0] for look, mesh in drawn["body"][1] if look == "dark" and mesh[0][:, 0].min() > 0.4)
    x, y, z = glass.max(0)[0], *glass.mean(0)[1:]
    near = skins[np.hypot(skins[:, 1], skins[:, 2] - z) < 0.02]
    print(f"front sensor's glass at {x:.3f} m, foil there reaches {near[near[:, 2] < -0.012][:, 0].max():.3f}, shape.json says {s['nose_sensor'][0]}")
    assert abs(x - s["nose_sensor"][0]) < 0.025 and abs(y) < 0.001 and abs(z - s["nose_sensor"][2]) < 0.001
    assert near[near[:, 2] < -0.012][:, 0].max() < x

    start, long, tall = s["tail_fan"]
    tail = np.concatenate([mesh[0] for look, mesh in drawn["body"][1] if look == "fin"])
    assert np.allclose((tail[:, 0].min(), np.ptp(tail[:, 2])), (start - long, tall), atol=0.001)
    whole = max(skins[:, 0].max(), 0) - tail[:, 0].min()
    assert abs(whole - s["size"][0]) < 0.01, f"{whole:.3f} m long, shape.json says {s['size'][0]}"

    for job in ("row", "lift")[: 1 + ("lift_hinge" in s)]:
        for side, way in (("left", 1), ("right", MIRROR)):
            hinge, blade = (np.array(s[f"{job}_{k}"]) * way for k in ("hinge", "blade"))
            spot, meshes, turns = drawn[f"{side} {job}"]
            film = next(mesh[0] for look, mesh in meshes if look == "fin")
            reach = film @ blade / np.linalg.norm(blade)
            print(f"{side} {job} fin: {reach.min():.3f} to {reach.max():.3f} m from its motor at {np.round(spot, 3)}")
            assert np.allclose(spot, hinge) and np.allclose((reach.min(), reach.max()), (s["fin_hub"], s["fin_hub"] + s["fin_long_wide"][0]), atol=0.001)
            assert abs(film @ np.array(turns)).max() < 0.13 and abs(np.cross(turns, blade) @ film.T).max() < 0.01
            assert (np.cross(np.array(s[f"{job}_shaft"]), s[f"{job}_blade"]) * way @ np.cross(turns, blade)) > 0.99
    tip = s["row_hinge"][1] + s["row_blade"][1] * (s["fin_hub"] + s["fin_long_wide"][0])
    assert abs(2 * tip - s["size"][1]) < 0.001


def test_the_seals_foil_holds_as_much_as_the_plan():
    u = np.linspace(-1, 1, 20001)
    girth = (1 - u**2) * seal.fat(u) ** 2
    assert abs(np.trapezoid(girth, u) * 3 / 4 - 1) < 0.001 and abs(np.trapezoid(girth * u, u)) < 0.001 and abs(girth.max() - 1) < 0.005


def test_todays_belfy_looks_the_same():
    want = {
        "head": (226368, 37640.28775, 163269.940618), "belly": (226368, 37640.28775, 163269.940618), "body": (3916, 1023.480495, 2572.434144),
        "left": (9084, 796.242519, 5517.605044), "right": (9084, 795.789896, 5530.60081),
    }
    drawn = seal.BODIES["today"]()
    assert set(drawn) == set(want) and next(iter(seal.BODIES)) == "today"
    for name, (_, meshes, _) in drawn.items():
        sizes = [np.abs(np.concatenate([mesh[k] for _, mesh in meshes])).sum() for k in (0, 1)]
        assert np.allclose((sum(len(mesh[2]) for _, mesh in meshes), *sizes), want[name], rtol=1e-9)
    assert np.allclose(drawn["left"][0], (0, scene.ARM, -scene.HANGS)) and drawn["left"][2] == (0, 1, 0)
