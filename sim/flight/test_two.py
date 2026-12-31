"""Her two balloon seal is drawn at its real size, shows her own face, and still floats with everything added. Run: python -m pytest test_two.py"""

from unittest.mock import MagicMock

import numpy as np
import pytest

pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

import live
import scene
import two
from belfy3d import LONG, SWING, WIDE

PLAN = {"head": ((0.195, 0, 0.05), 122), "body": ((-0.215, 0, -0.03), 0), "hinge": (0.08, 0.17, -0.13), "droop": 60, "hind": (0.13, 0.17), "hind_lean": 30, "long": 0.99, "wider": (0.065, 0.035)}
WEIGHED = 52.3
GRAMS = {
    "chip, buzzer": (5.3, 5.3), "front sensor": (1.5, 1.5), "2 motors": (8.8, 9.0), "2 motor cards": (1, 2), "battery": (8.2, 8.2), "booster": (0.7, 1),
    "switch and small parts": (1.3, 2), "tape": (2, 4), "solder": (0.3, 1), "side fins": (3.1, 3.9), "wire": (3.7, 9), "motor legs": (0.6, 1.6),
    "wheel and its wire": (1.95, 2.35), "tape for the tail stick": (0.1, 0.2), "whiskers": (0.03, 0.08), "spots": (0.05, 0.12),
}
ROD, STICK = (1.3 / 0.54, 3.0 / 0.54), (1.13, 1.38)
RIBBED, FILM = (24, 48), (8, 12)


def sticks(drawn, thick, kind="dark"):
    """Both ends of every straight rod of this kind and thickness."""
    tubes = [mesh[0] for look, mesh in drawn["body"][1] if look == kind and len(mesh[0]) == 44]
    return [(m[0], m[-1]) for m in tubes if abs(np.linalg.norm(m[11] - m[0]) - thick) < 1e-5]


def spine(drawn):
    return next((a, b) for a, b in sticks(drawn, 0.001) if abs(a[2] - b[2]) < 0.01)


def spot_of(drawn, parts):
    """The middle of a part, found by its shape, wherever it hangs."""
    print_ = lambda mesh: np.sort(np.linalg.norm(mesh[0] - mesh[0].mean(0), axis=1))
    look, want = parts[0][0], print_(parts[0][1])
    return [m[0].mean(0) for k, m in drawn["body"][1] if k == look and len(m[0]) == len(want) and np.allclose(print_(m), want, atol=1e-6)]


def pressed():
    """Grams of lift she loses where her two balloons push into each other."""
    dice = np.random.default_rng(1).uniform(-1, 1, (1_000_000, 3)) * (two.R, two.R, scene.HALF)
    egg = lambda points: (points / (two.R, two.R, scene.HALF)) ** 2 @ np.ones(3) < 1
    inside = dice[egg(dice)] @ two.nose_up(PLAN["head"][1]).T + PLAN["head"][0]
    return float(egg(own(inside, *PLAN["body"])).mean()) * 54.6 * 1.017


def weights(drawn):
    """Every gram of parts she can float in, low and high. What her drawn film and rods weigh comes from their drawn size."""
    body = drawn["body"][1]
    flat, cone = (sum(spread(m) for look, m in body if look == kind) for kind in ("fin", "foil"))
    a, b = spine(drawn)
    parts = GRAMS | {"spine rod": tuple(k * np.linalg.norm(b - a) for k in ROD), "hind flippers": tuple(k * flat for k in RIBBED), "tail cone": tuple(k * cone for k in FILM), "lift lost where the balloons press": (pressed(),) * 2}
    return parts | {"tail stick": tuple(k * sum(np.linalg.norm(b - a) for a, b in sticks(drawn, 0.0005)) for k in STICK)}


def wired(drawn):
    return [m[0] for look, m in drawn["body"][1] if look in ("red", "dark", "yellow", "servo") and len(m[0]) > 44 and np.ptp(m[0][11:22], 0).max() < 0.0017]


def length(wire):
    return np.linalg.norm(np.diff(wire[::11], axis=0), axis=1).sum()


def wire_run(drawn):
    return float(sum(length(m) for m in wired(drawn)))


def loads(drawn):
    """Middle grams and place of everything that hangs on her, read off the drawing. A pair counts at one side's spot."""
    grams, body = {k: sum(v) / 2 for k, v in weights(drawn).items()}, drawn["body"][1]
    middle = np.mean([np.array(PLAN[k][0]) for k in ("head", "body")], 0)
    (a, b), at = spine(drawn), lambda parts: np.abs(spot_of(drawn, parts)).mean(0) * np.sign(np.mean(spot_of(drawn, parts), 0) + (0, 1, 0))
    string = next(a for a, b in sticks(drawn, 0.001) if b[2] < -1)
    wires = wired(drawn)
    film = np.concatenate([m[0] for look, m in body if look == "fin"]).mean(0)
    fins = next(spot + np.concatenate([m[0] for look, m in meshes if look == "fin"]).mean(0) for name, (spot, meshes, _) in drawn.items() if name == "left row")
    rows = [("chip and buzzer", grams["chip, buzzer"], at(scene.chip(0))), ("booster, switch, cards", grams["booster"] + grams["switch and small parts"] + grams["2 motor cards"], at(scene.booster(0))), ("battery", 8.2, at(scene.battery(0))),
            ("front sensor", 1.5, at(scene.nose(0, 0)[1:])), ("2 motors", grams["2 motors"], at([scene.motor(0, 1, 0)])), ("motor legs", grams["motor legs"], (at([scene.motor(0, 1, 0)]) + (0, 0, a[2])) * (1, 0.5, 0.5)), ("2 fins", grams["side fins"], fins),
            ("wire", grams["wire"], np.average([m.mean(0) for m in wires], 0, [length(m) for m in wires])), ("tape and solder", grams["tape"] + grams["solder"], (middle[0], 0, a[2] / 2)), ("wheel and wire, half of it in the air", 1.2, string), ("spine rod", grams["spine rod"], (a + b) / 2), ("hind flippers", grams["hind flippers"], film)]
    rows += [("tail stick", grams["tail stick"] + grams["tape for the tail stick"], (a + b) / 2) for a, b in sticks(drawn, 0.0005)]
    return middle, [(name, g, *map(float, spot)) for name, g, spot in rows]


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
        blade, shaft = np.array((0, way * np.cos(np.radians(PLAN["droop"])), -np.sin(np.radians(PLAN["droop"])))), np.array(drawn[f"{side} row"][2])
        assert abs((fin[0] @ blade).min() - two.HUB) < 0.001 and abs((fin[0] @ blade).max() - two.HUB - LONG) < 0.001 and abs(fin[0][:, 0]).max() < 0.01
        assert np.allclose(shaft, np.cross(blade, (way, 0, 0)) * way) or np.allclose(shaft, -np.cross(blade, (way, 0, 0)) * way)
        assert (fin[0][:, 1] * way > -0.08).all() and fin[0][:, 2].min() < -0.1
    hind = [mesh for look, mesh in drawn["body"][1] if look == "fin"]
    long, wide = PLAN["hind"]
    print("hind flippers, cm2:", [round(spread(m) * 1e4) for m in hind], "plan", long * wide * 1e4)
    assert len(hind) == 2 and all(abs(spread(m) / (long * wide) - 1) < 0.02 for m in hind)
    every = np.concatenate([mesh[0] + spot for spot, meshes, _ in drawn.values() for look, mesh in meshes if look != "slate"])
    size = np.ptp(every[every[:, 2] > -0.6], 0)
    print("all of her, m:", size.round(2))
    d = np.radians(PLAN["droop"])
    flown = 2 * (PLAN["hinge"][1] + (two.HUB + LONG) * np.cos(d) + WIDE / 2 * np.sin(d))
    print(f"width with her fins out: drawn {size[1]:.3f}, the flat fins the flight sums use {flown:.3f} m")
    assert abs(size[0] - PLAN["long"]) < 0.02 and abs(size[1] - flown) < 0.01 and flown < 0.75


def test_her_own_face_is_on_the_front_and_nothing_covers_it():
    drawn = two.BODIES["spare"]()
    (look, (points, _, _, uvs)) = drawn["balloon front"][1][0]
    picture, today, flat = scene.PRINTS[look].astype(int), scene.face().astype(int), own(points, *PLAN["head"])
    ahead = np.flatnonzero((flat[:, 2] < -0.02) & (np.hypot(flat[:, 0], flat[:, 1]) < 0.24))
    down, across = ((1 - uvs[ahead, 1]) * picture.shape[0]).astype(int), (uvs[ahead, 0] * picture.shape[1]).astype(int)
    seen, printed = picture[down, across], today[(today.shape[0] / 2 - (flat[ahead, 0] + 0.03) * 1200).astype(int).clip(0, today.shape[0] - 1), (today.shape[1] / 2 + (flat[ahead, 1] - np.sign(flat[ahead, 1]) * np.clip(abs(flat[ahead, 1]) - 0.0375, 0, np.where(flat[ahead, 0] + 0.03 > -0.0142, *PLAN["wider"]))) * 1200).astype(int)]
    shown, want = (seen < 60).all(1), (printed < 60).all(1)
    pink, cheeks = (np.ptp(k, 1) > 60 for k in (seen, printed))
    print(f"dark dots of her face: {want.sum()} in today's print, {shown.sum()} drawn, {(want & shown).sum()} in the same spot")
    assert want.sum() > 500 and (want ^ shown).sum() < 0.05 * want.sum()
    print(f"pink dots of her cheeks: {cheeks.sum()} wanted, {(pink ^ cheeks).sum()} in the wrong spot")
    assert cheeks.sum() > 500 and (pink ^ cheeks).sum() < 0.05 * cheeks.sum()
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


def test_she_hangs_level_under_the_middle_of_her_two_balloons():
    middle, rows = loads(two.BODIES["spare"]())
    grams = np.array([r[1] for r in rows])
    at = np.array([r[2:] for r in rows])
    low = grams @ at / grams.sum() - middle
    print(f"parts {grams.sum():.1f} g, {low[0] * 1000:.1f} mm ahead of the lift and {-low[2]:.3f} m under it, tips her {np.degrees(np.arctan2(low[0], -low[2])):.2f} degrees nose down")
    assert abs(np.degrees(np.arctan2(low[0], -low[2]))) < 0.5 and low[2] < -0.1


def test_the_rod_touches_both_balloons_and_everything_hangs_on_something():
    drawn = two.BODIES["spare"]()
    foil = {name: drawn[part][1][0][1][0] for part, name in (("balloon front", "head"), ("balloon back", "body"))}
    a, b = spine(drawn)
    for name, points in foil.items():
        near = points[abs(points[:, 1]) < 0.03]
        low = near[near[:, 2].argmin()]
        print(f"rod is {(low[2] - a[2]) * 1000:.1f} mm under her {name}, and goes on {(low[0] - a[0]) * 100:.1f} and {(b[0] - low[0]) * 100:.1f} cm past that spot")
        assert 0 < low[2] - a[2] < 0.004 and min(low[0] - a[0], b[0] - low[0]) > 0.02
    for parts in (scene.chip(0), scene.battery(0), scene.booster(0)):
        (spot,) = spot_of(drawn, parts)
        assert a[0] < spot[0] < b[0] and abs(spot[1]) < 0.03 and 0 < a[2] - spot[2] < 0.015
    motors = spot_of(drawn, [scene.motor(0, 1, 0)])
    assert len(motors) == 2 and all(np.linalg.norm(m - np.array(PLAN["hinge"]) * (1, way, 1)) < 0.01 for m, way in zip(motors, (1, -1), strict=True))
    (tail,) = sticks(drawn, 0.0005)
    along = np.linspace(*tail, 200)
    gap = np.linalg.norm(own(along, *PLAN["body"]) / (two.R, two.R, scene.HALF), axis=1) - 1
    taped = (gap * 0.15 < 0.005).sum() / 200 * np.linalg.norm(tail[1] - tail[0])
    print(f"tail stick {np.linalg.norm(tail[1] - tail[0]) * 100:.1f} cm long, {taped * 100:.0f} cm of it within 5 mm of her foil, ends {np.linalg.norm(tail[1] - foil['body'][np.linalg.norm(foil['body'] - tail[1], axis=1).argmin()]) * 100:.1f} cm off it")
    assert gap.min() > -0.01 and taped > 0.1
    assert all(np.linalg.norm(m[0] - tail[1], axis=1).min() < 0.01 for look, m in drawn["body"][1] if look == "fin")


def test_her_hind_flippers_lean_apart_like_a_v():
    hind = [mesh[0] for look, mesh in two.BODIES["spare"]()["body"][1] if look == "fin"]
    leans = []
    for film in hind:
        _, y, z = np.linalg.svd(film - film.mean(0), full_matrices=False)[2][2]
        leans.append(np.degrees(np.arctan2(-z * np.sign(y), abs(y))))
    print("hind flippers lean, degrees from standing up, left is plus:", np.round(leans, 1))
    assert len(hind) == 2 and np.allclose(sorted(leans), (-PLAN["hind_lean"], PLAN["hind_lean"]), atol=1)


def test_a_motor_leg_goes_from_the_rod_to_each_motor():
    drawn = two.BODIES["spare"]()
    a, b = spine(drawn)
    legs = sticks(drawn, 0.0014, "paper")
    print("motor legs, cm:", [round(np.linalg.norm(foot - top) * 100, 1) for foot, top in legs])
    assert len(legs) == 2
    for way in (1, -1):
        motor = np.array(PLAN["hinge"]) * (1, way, 1)
        foot, top = min(legs, key=lambda leg: np.linalg.norm(leg[1] - motor))
        assert np.linalg.norm(top - motor) < 0.005 and a[0] < foot[0] < b[0] and np.linalg.norm((foot - a)[1:]) < 0.005


def test_her_resting_fins_fold_back_in_the_window(monkeypatch):
    placed, turn = {}, (0.0, 0.0, 0.0, 1.0)
    monkeypatch.setattr(live.Show, "begin", lambda show: None)
    nothing = MagicMock()
    show = live.Show(nothing, 7, "spare")
    show.scene, show.crew, show.move, show.trail, show.aim = MagicMock(), MagicMock(), [0], [], 1.2
    show.scene.place = lambda name, spots, *rest: placed.update({name: spots[0]})
    crew = show.crew
    crew.steps, crew.knob, crew.left, crew.right, crew.front, crew.escape, crew.rooms, crew.home = 0, np.ones(99) * 0.25, np.zeros(1), np.zeros(1), np.ones(1), np.zeros(1), np.zeros(1), np.ones((1, 9))
    crew.now.body_qd.numpy.return_value = np.zeros((1, 6))
    show.move_her(np.zeros(3), turn)
    for side in ("left", "right"):
        film = next(mesh[0] for look, mesh in show.her[f"{side} row"][1] if look == "fin")
        back = np.mean([live.turned(placed[f"{side} row"][1], p)[0] for p in film[::50]])
        print(f"{side} fin rests with its middle {back * 100:.1f} cm ahead of its motor")
        assert -0.12 < back < -0.05


def test_she_still_floats_with_everything_added():
    n, dice, parts = 200_000, np.random.default_rng(7), weights(two.BODIES["spare"]())
    lift = WEIGHED + dice.normal(0, 0.5, n) + 105.8 * dice.triangular(-0.03, 0, 0.03, n) - 0.37 * dice.uniform(-3, 3, n)
    spare = lift - sum(dice.uniform(*k, n) for k in parts.values())
    print({k: np.round(v, 2).tolist() for k, v in parts.items()}, f"spare {np.percentile(spare, (5, 50, 95)).round(2)} g, floats in {(spare > 0).mean():.1%}")
    assert (spare > 0).mean() >= 0.9


@pytest.mark.parametrize(("says", "never"), [("wheel on a wire is only drawn", "Her hind fins"), ("her two balloon seal pup: the two balloons she already has", "Her hind fins")])
def test_the_window_says_what_is_only_drawn(says, never, monkeypatch):
    said = []

    class Panel:
        def text_wrapped(self, words):
            said.append(words)

        def __getattr__(self, tool):
            return lambda *a: (False, a[1]) if tool in ("checkbox", "slider_float") else False

    class Window:
        renderer = type("Bar", (), {"set_title": lambda self, words: None})()

        def register_ui_callback(self, *a):
            pass

    monkeypatch.setattr(live.Show, "begin", lambda show: None)
    live.Show(Window(), 7, "spare").panel(Panel())
    words = " ".join(said)
    assert "Shape preview: she still flies like the round body" in words and says in words and never not in words


def test_todays_belfy_looks_the_same():
    want = {
        "head": (226368, 37640.28775, 163269.940618), "belly": (226368, 37640.28775, 163269.940618), "body": (3916, 1023.480495, 2572.434144),
        "left": (9084, 796.242519, 5517.605044), "right": (9084, 795.789896, 5530.60081),
    }
    drawn = two.BODIES["today"]()
    assert set(drawn) == set(want) and next(iter(two.BODIES)) == "today"
    for name, (_, meshes, _) in drawn.items():
        sizes = [np.abs(np.concatenate([mesh[k] for _, mesh in meshes])).sum() for k in (0, 1)]
        assert np.allclose((sum(len(mesh[2]) for _, mesh in meshes), *sizes), want[name], rtol=1e-9)
    assert np.allclose(drawn["left"][0], (0, scene.ARM, -scene.HANGS)) and drawn["left"][2] == (0, 1, 0)


def test_nobody_gets_the_seal_without_asking(monkeypatch):
    got = []
    monkeypatch.setattr("sys.argv", ["live.py"])
    monkeypatch.setattr(live.newton.viewer, "ViewerGL", lambda **k: None)
    monkeypatch.setattr(live, "Show", lambda viewer, row, body: got.append(body) or (_ for _ in ()).throw(SystemExit))
    with pytest.raises(SystemExit):
        live.main()
    assert got == ["today"]
