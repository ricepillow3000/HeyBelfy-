"""Checks for the two balloon seal drawings."""

import numpy as np
import pytest

pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

import scene
import two


@pytest.mark.parametrize("name", two.IDEAS)
def test_her_face_is_today_s_and_nothing_covers_her_smile(name):
    drawn = two.BODIES[name]()
    ((_, (points, _, _, uvs)),) = drawn["balloon front"][1]
    picture, today = scene.PRINTS[f"{name} front"].astype(int), scene.face().astype(int)
    if name != "pup":
        assert np.array_equal(
            np.roll(today, -round(two.SLIDE[1] * 1200), 0)[:, 700:1345],
            picture[:, 700:1345],
        )
    high, wide = picture.shape[:2]
    ink = (
        picture[
            ((1 - uvs[:, 1]) * high).astype(int).clip(0, high - 1),
            (uvs[:, 0] * wide).astype(int).clip(0, wide - 1),
        ]
        < 60
    ).all(1)
    front = points[ink & (abs(points[:, 1]) < 0.045) & (points[:, 0] > 0.3)]
    mouth = front[front[:, 2] < front[:, 2].min() + 0.05]
    eyes = points[ink & (abs(points[:, 1]) > 0.06) & (points[:, 0] > 0.2)]
    assert len(mouth) > 20 and eyes[:, 2].min() > mouth[:, 2].min()
    over = np.concatenate(
        [mesh[0] for _, mesh in drawn["body"][1]] + [points[-4 * 865 :]]
    )
    over = over[(over[:, 0] > mouth[:, 0].min() - 0.02) & (abs(over[:, 1]) < 0.045)]
    print(
        name,
        "mouth",
        mouth[:, 2].min().round(3),
        "highest thing in front",
        over[over[:, 2] < mouth[:, 2].max(), 2].max().round(3),
    )
    assert not (
        (over[:, 2] > mouth[:, 2].min()) & (over[:, 2] < mouth[:, 2].max())
    ).any()


@pytest.mark.parametrize("name", two.IDEAS)
def test_she_fits_a_door_and_the_fins_miss_her(name):
    drawn = two.BODIES[name]()
    every = np.concatenate(
        [mesh[0] + spot for spot, meshes, _ in drawn.values() for _, mesh in meshes]
    )
    print(name, "size", np.ptp(every[every[:, 2] > -0.6], 0).round(2))
    assert np.ptp(every[:, 1]) < 0.75
    s = two.IDEAS[name]
    for side in ("left", "right"):
        spot, meshes, _ = drawn[f"{side} row"]
        film = next(mesh[0] for look, mesh in meshes if look == "fin") + spot
        for part in ("front", "back"):
            x, z, tip = s[part]
            size = (film - (x, 0, z)) @ two.nose_up(tip) / (two.R, two.R, scene.HALF)
            assert np.linalg.norm(size, axis=1).min() > 1
