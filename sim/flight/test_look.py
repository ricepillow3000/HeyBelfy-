"""What we draw fills the boxes she bumps into, and nothing else sticks out. Run: python -m pytest test_look.py"""

import math

import numpy as np
import pytest

wp = pytest.importorskip("warp", reason="needs Newton and her homes, see README.md")
pytest.importorskip("newton", reason="needs Newton and her homes, see README.md")

import newton

import scene
from belfy3d import (
    EYE,
    HALF,
    HERE,
    HUB,
    LONG,
    LOW,
    ROOM,
    WIDE,
    Belfys,
    R,
    lay,
    low_things,
)
from live import Show, turned


def covers(points, low, high, flat):
    a, b = (k for k in range(3) if k != flat)
    grid = np.zeros((40, 40), bool)
    lo, hi = points.min(1), points.max(1)
    at = [(np.arange(40) + 0.5) / 40 * (high[k] - low[k]) + low[k] for k in (a, b)]
    for x0, x1, y0, y1 in zip(lo[:, a], hi[:, a], lo[:, b], hi[:, b], strict=True):
        grid[np.ix_((at[0] >= x0 - 0.004) & (at[0] <= x1 + 0.004), (at[1] >= y0 - 0.004) & (at[1] <= y1 + 0.004))] = True
    return grid.mean()


@pytest.mark.parametrize("furniture", [0, 1])
def test_look(furniture, homes=60):
    crew = Belfys(np.arange(0, 1200, 1200 // homes), furniture=furniture)
    out, least, seen, far, count = 0.0, 1.0, 1.0, 0.0, 0
    spots, sizes, world = crew.model.shape_transform.numpy()[:, :3], crew.model.shape_scale.numpy(), crew.model.shape_world.numpy()
    for i, home in enumerate(crew.home):
        n, mine = int(home[4]), world == i
        solid = np.stack([spots[mine] - sizes[mine], spots[mine] + sizes[mine]], 1).astype(float)[3:]
        solid = np.concatenate([solid[6 : 6 + n], solid[:4], solid[6 + n :]])
        pieces = scene.furnished(home, crew.things[i])
        assert max(p.box for p in pieces if p.box is not None) == len(solid) - 1
        for k, (low, high) in enumerate(solid):
            mine = [p for p in pieces if p.box == k]
            assert mine, f"box {k} has nothing drawn in it"
            points = scene.blocks(np.array([p.low for p in mine]), np.array([p.high for p in mine]), 0.004)[0]
            points = points.reshape(len(mine), 24, 3)
            lo, hi = points.min((0, 1)), points.max((0, 1))
            out = max(out, (low - lo).max(), (hi - high).max())
            least = min(least, ((hi - lo) / (high - low)).min())
            seen = min(seen, *(covers(points, low, high, flat) for flat in range(3)))
            count += 1
        for p in (p for p in pieces if p.box is None):
            grid = np.stack(np.meshgrid(*(np.linspace(a, b, 9) for a, b in zip(p.low, p.high, strict=True))), -1).reshape(-1, 1, 3)
            gap = np.linalg.norm(np.maximum(np.maximum(solid[:, 0] - grid, grid - solid[:, 1]), 0), axis=2).min(1)
            far = max(far, np.minimum(gap, np.abs(grid[:, 0, 2])).max())
    print(f"furniture={furniture}, {homes} homes, {count} boxes of the engine's own: sticks out {out * 100:.2f} cm, fills {least:.1%} of the smallest side,")
    print(f"covers {seen:.1%} of the emptiest view, flat things reach {far * 100:.1f} cm from a wall or floor")
    assert out <= 0.01 and least >= 0.9 and seen >= 0.9 and far <= 0.031


def test_she_never_starts_inside_low_furniture():
    crew, high = Belfys([346, 798], furniture=1), []
    for _ in range(17):
        crew.one_look(np.ones(2, int))
        high.append(crew.places()[:, 2])
    print(f"first 5 seconds: {np.min(high):.2f} to {np.max(high):.2f} m high")
    assert np.abs(np.array(high) - 1.4).max() < 0.05


def test_no_low_furniture_starts_within_her_radius_in_any_home():
    saved = np.load(HERE / "homes_score_0.71.npz")
    worst, where = 9.0, (0, "")
    for i, (home, start) in enumerate(zip(saved["home"], saved["exam_start"], strict=True)):
        for name, box, side in low_things(home, start):
            for x0, x1, y0, y1, _, _ in LOW[name][2]:
                corners = np.array(lay(box, side, x0, x1, y0, y1)).reshape(2, 2)
                away = np.maximum(np.maximum(corners.min(0) - start[:2], start[:2] - corners.max(0)), 0)
                if np.linalg.norm(away) < worst:
                    worst, where = float(np.linalg.norm(away)), (i, name)
    print(f"all {len(saved['home'])} homes: the nearest low thing to a start is {worst:.3f} m away, a {where[1]} in home {where[0]}, and she is {R:.3f} m wide")
    assert worst >= R


def test_her_sensor_sees_the_low_furniture_where_it_is_drawn():
    steady = {"jitter": 0.0, "gain": 0.0, "offset": 0.0, "smudge": 0.0, "light": 1.0, "strength": 1.0}
    read = []
    for furniture in (1, 0):
        crew = Belfys(np.arange(0, 1200, 4), furniture=furniture, **steady)
        crew.shine.fill_(0.5)
        if furniture:
            shown = {i: (box, side) for i, things in enumerate(crew.things) for name, box, side in things if name == "tv"}
        pose = crew.now.body_q.numpy()
        for i, (box, side) in shown.items():
            ahead = LOW["tv"][2][1][3] + 0.7 + R
            x, y, *_ = lay(box, side, 0.7, 0.7, ahead, ahead)
            turn = (0, np.pi, np.pi / 2, -np.pi / 2)[side]
            pose[i] = x, y, 0.8 - EYE, 0, 0, np.sin(turn / 2), np.cos(turn / 2)
        crew.now.body_q.assign(pose)
        crew.look()
        read.append(crew.front[list(shown)])
    print(f"{len(shown)} screens 0.70 m ahead: she reads {read[0].min():.3f} to {read[0].max():.3f} m, without them {np.median(read[1]):.2f} m")
    assert np.abs(read[0] - 0.7).max() < 0.02
    assert np.median(read[1]) > 0.9


def test_her_drawing_is_her_size():
    points = scene.balloon()[0]
    print("balloon:", (points.max(0) * 100).round(1), "cm from its middle, the simulator has", round(R * 100, 1), round(HALF * 100, 1))
    assert np.linalg.norm(points / (R, R, HALF), axis=1).max() < 1.02
    assert (points.max(0) > 0.97 * np.array((R, R, HALF))).all()
    for side in (1, -1):
        p, _, tris = scene.flipper(side)[0][1]
        one, two, three = (p[tris[:, k]] for k in range(3))
        area = np.abs(np.cross(two - one, three - one)[:, 0]).sum() / 4
        print(f"flipper: {np.ptp(p[:, 2]) * 100:.1f} cm long, {np.ptp(p[:, 1]) * 100:.1f} cm at its widest, {area * 1e4:.0f} cm2, the simulator has {LONG * WIDE * 1e4:.0f}")
        assert abs(area / (LONG * WIDE) - 1) < 0.01
        assert abs(p[:, 2].max() + HUB) < 1e-6 and abs(p[:, 2].min() + HUB + LONG) < 1e-6
    ends = np.concatenate([mesh[0] for look, mesh in scene.body() if look == "dark"])
    assert np.abs(ends[ends[:, 0] > R - 0.001][:, 2].mean() - EYE) < 0.001 and abs(ends[:, 0].max() - R) < 0.001


def test_one_home_after_another_and_she_still_sees_right():
    wrong = []
    for row in range(7, 91, 7):
        crew = Belfys([row], furniture=1)
        for _ in range(4):
            crew.one_look(np.ones(1, int))
            sees = crew.saw.numpy()
            crew.others = [wp.full(size, 1, dtype=int) for size in range(1, 400)]
            wp.capture_launch(crew.see)
            wrong.append(np.abs(crew.saw.numpy() - sees).max() > 0.001)
    assert not any(wrong), f"new arrays changed what she sees in {sum(wrong)} of {len(wrong)} looks"


@pytest.fixture(scope="module")
def window():
    viewer = newton.viewer.ViewerGL(width=1600, height=900, headless=True)
    yield lambda row: Show(viewer, row)
    viewer.close()


def pink(show, near):
    show.near, show.framed = near, None
    show.draw()
    r, g, b = show.viewer.get_frame().numpy().astype(int).transpose(2, 0, 1)
    return np.argwhere((r > g + 90) & (r > b + 25) & (b > g + 25))


def on_picture(camera, spot):
    yaw, pitch = math.radians(camera.yaw), math.radians(camera.pitch)
    ahead = np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)])
    right = np.array([math.sin(yaw), -math.cos(yaw), 0])
    way = np.array(spot) - [*map(float, camera.pos)]
    size = 450 / math.tan(math.radians(camera.fov / 2)) / (way @ ahead)
    return 450 - size * (way @ np.cross(right, ahead)), 800 + size * (way @ right)


@pytest.mark.parametrize("row", [7, 500, 1137])
def test_you_can_always_find_her_in_the_whole_home_view(window, row):
    show = window(row)
    plain = Belfys([row], furniture=1)
    dots, off = [], []
    for _ in range(6):
        for _ in range(25):
            show.fly()
        arrow = pink(show, 0)
        dots.append(len(arrow))
        tip = arrow[arrow[:, 0] == arrow[:, 0].max()].mean(0)
        off.append(np.hypot(*(tip - on_picture(show.viewer.camera, (*show.place[:2], ROOM + 0.1)))))
    close = len(pink(show, 1)), len(pink(show, 2))
    print(f"home {row}: {min(dots)} to {max(dots)} pink dots in the whole home view, {close} close up, the tip is {max(off):.1f} dots off")
    assert min(dots) > 40
    assert max(off) < 5
    assert max(close) == 0
    assert show.crew.model.shape_count == plain.model.shape_count
    assert show.crew.seen[0].numpy() == plain.seen[0].numpy()


def test_the_window_flies_her_chips_rules_and_says_when_she_rests(window):
    show, said, resting = window(7), [], []
    show.chip = True
    show.knobs()
    for _ in range(230):
        show.fly()
        show.draw()
        said.append("chip" in dict(show.facts)["Doing"])
        resting.append(bool(show.crew.tired()[0]))
    assert show.crew.knob[0] == np.float32(0.35)
    assert show.crew.rest == 5
    assert any(resting)
    assert said == resting


@pytest.mark.parametrize("row", [31, 60, 346])
def test_see_her_face_really_shows_her_face(window, row):
    show = window(row)
    show.near, off, above = 2, [], []
    for _ in range(4):
        for _ in range(20):
            show.fly()
        show.framed = None
        show.draw()
        at, q = show.place[:3], show.place[3:]
        nose = turned(q, (1, 0, 0))
        way = np.array([*map(float, show.viewer.camera.pos)]) - (at + turned(q, (0, 0, HALF)) + R * nose)
        far = np.linalg.norm(way)
        off.append(math.degrees(math.acos(np.clip(way @ nose / far, -1, 1))))
        above.append(math.degrees(math.asin(way[2] / far)))
    print(f"home {row}: the camera sits {min(off):.0f} to {max(off):.0f} degrees off her nose, {min(above):.0f} to {max(above):.0f} degrees above her")
    assert max(off) < 40
