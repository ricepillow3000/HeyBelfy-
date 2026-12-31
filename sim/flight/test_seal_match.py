"""Does the long seal fly the same here as in the full 3D simulator? Run: python -m pytest test_seal_match.py, with sim/.venv. It needs the saved 3D flights, seal3d_*.npz.

The limits were set before these flights: exam bodies 600 to 799 and practice homes 1, 4, 7..., which nobody tuned on.
Every planted mistake at the end must break at least one check.
"""

import functools
import re

import numpy as np
import pytest

torch = pytest.importorskip("torch", reason="needs the graphics card version of torch")

import bodies
import practise
import score
from bodies import BACK, CARD, FORWARD, HERE, LEFT, Crew
from brain import Net

WHEEL = 0.05 * 0.5 * 9.81e-3
FAN, FIN = -0.6, 0.1


def put(crew, saved, start, home, minutes=1e5, push=0.0, wheel=0.0):
    """Hands the fast simulator the very bodies, starts and paint that flew in 3D."""
    card = lambda x: torch.as_tensor(np.array(x, np.float32), device=CARD)
    n, now, body = crew.n, bodies.Table(bodies.NOW, crew.n), bodies.Table(crew.drawn, crew.n)
    for name in crew.drawn:
        if f"body_{name}" in saved:
            getattr(body, name)[:] = card(saved[f"body_{name}"])
    body.mass[:], body.mass_side[:] = card(saved["body_moves"][:, :2]).T
    body.cda[:], body.cda_side[:] = card(saved["body_drags"][:, :2]).T
    body.inertia[:], body.wheel[:], body.air[:] = card(saved["body_spin"][:, 2]), wheel, float(saved.get("wind", 0))
    for name, value in crew.fixed.items():
        if name in crew.drawn:
            getattr(body, name)[:] = value
    now.x[:], now.y[:], now.heading[:], room = card(start).T
    now.home[:], now.been[:], now.last_step[:], now.steps[:] = card(home), 2**room, minutes * 600, -1
    crew.settle(torch.ones(n, 1, dtype=torch.bool, device=CARD), now.rows, body.rows, card(saved["body_shine"]))
    if push:
        crew.now.vx[:], crew.now.vy[:] = 0.08, push


@functools.cache
def flown_path(name, kind):
    return dict(np.load(HERE / f"seal3d_{name}_{kind}.npz"))


def flight(name, kind, **change):
    """The 3D path and the fast one, each as x, y, heading, sensor, left, right, escape for every look."""
    saved = flown_path(name, kind)
    world = {} if saved["chip"] else {"stop": 0.0, "slow": 0.0}
    still = {"recoil": 0.0, "recoil_turn": 0.0} if kind == "locked" else {}
    n = len(saved["home"])
    crew = Crew("score_0.71", n, 0, looks_a_move=1, shape="seal", **{"jitter": 0.0, "missed": 0.0} | world | still | change)
    crew.home[:n] = torch.from_numpy(saved["home"]).to(CARD)
    put(crew, saved, saved["begun"], np.arange(n), push=float(saved["push"]), wheel=WHEEL * (kind == "wheel"))
    path, touched, hard = [], [], []
    for move in saved["plan"]:
        crew.fly(crew.moves.new_full((n,), int(move)))
        now = crew.now
        path.append(torch.stack([now.x, now.y, now.heading, now.front, now.left, now.right, now.escape]))
        touched.append(crew.out.touches > 0)
        hard.append(crew.out.hits > 0)
    felt = saved["felt"]
    path, touched, hard = (torch.stack(each).cpu().numpy() for each in (path, touched, hard))
    ours = {"path": path, "touched": np.logical_or.accumulate(touched), "hard": np.logical_or.accumulate(hard)}
    return {"path": saved["path"], "touched": felt > 0, "hard": felt > 0.06}, ours


def yaw(path):
    return np.unwrap(path[:, 2], axis=0)


def moved(path, a, b):
    return np.hypot(*(path[b, :2] - path[a, :2]))


def near(what, theirs, ours, most, times=False):
    theirs, ours = float(np.median(theirs)), float(np.median(ours))
    gap = abs(ours / theirs - 1) if times else abs(ours - theirs)
    print(f"{what}: 3D {theirs:.4f}, fast {ours:.4f}, gap {gap:.4f}, limit {most}")
    assert gap <= most, what


def share(what, theirs, ours, most=0.10):
    print(f"{what}: 3D {theirs.mean():.3f}, fast {ours.mean():.3f}, limit {most}")
    assert abs(theirs.mean() - ours.mean()) <= most, what


def same_path(**change):
    far, turned, seen = 0, 0, []
    for name in ("ahead", "turn", "bend", "slip", "door", "wall", "air"):
        theirs, ours = flight(name, "locked", **change)
        a, b = theirs["path"], ours["path"]
        same = (np.abs(a[:, 4:6] - b[:, 4:6]).sum(1) < 1e-3) & (a[:, 6] <= 0) & (b[:, 6] <= 0)
        free = np.logical_and.accumulate(same) & ~ours["touched"] & ~theirs["touched"]
        assert free[0].all()
        gap = np.where(free, np.hypot(*(a[:, :2] - b[:, :2]).transpose(1, 0, 2)), 0).max()
        off = np.where(free, np.degrees(np.abs(yaw(a) - yaw(b))), 0).max()
        print(f"{name}, {free.sum(0).mean() * 0.3:.0f} s free: worst body {gap * 100:.2f} cm and {off:.2f} degrees off")
        far, turned = max(far, gap), max(turned, off)
        both = free & (a[:, 3] > 0) & (a[:, 3] < 3) & (b[:, 3] > 0) & (b[:, 3] < 3)
        seen.append(np.abs(a[:, 3] - b[:, 3])[both])
    seen = np.percentile(np.concatenate(seen), 95)
    print(f"sensor: 95 of 100 looks within {seen * 100:.2f} cm")
    assert far < 0.03
    assert turned < 2
    assert seen < 0.01


def speed_stop_and_back(**change):
    a, b = (one["path"] for one in flight("ahead", "wheel", **change))
    near("speed ahead, m/s", moved(a, 150, 199) / 14.7, moved(b, 150, 199) / 14.7, 0.05, times=True)
    near("backing speed, m/s", moved(a, 400, 449) / 14.7, moved(b, 400, 449) / 14.7, 0.08, times=True)
    near("metres to stop", moved(a, 199, 299), moved(b, 199, 299), 0.08, times=True)


def half_turn(**change):
    took = []
    for one in flight("turn", "wheel", **change):
        done = np.abs(yaw(one["path"]) - yaw(one["path"])[0]) >= np.pi
        took.append(np.where(done.any(0), done.argmax(0) * 0.3 + 0.3, 99))
    near("half a turn, s", *took, 0.06, times=True)


def slip(**change):
    fastest, drift = [], []
    for one in flight("bend", "wheel", **change):
        way, turn = np.diff(one["path"][:, :2], axis=0) / 0.3, yaw(one["path"])
        turn = (turn[1:] + turn[:-1]) / 2
        aside = np.abs(way[:, 1] * np.cos(turn) - way[:, 0] * np.sin(turn))
        fastest.append(np.median(np.sort(aside, 0)[-20:], 0))
    for one in flight("slip", "wheel", **change):
        drift.append(np.degrees(np.abs(yaw(one["path"])[-1])))
    near("sideways in a bend, m/s", *fastest, 0.12, times=True)
    near("nose off after a sideways push, degrees", *drift, 1.5)


def door(**change):
    theirs, ours = flight("door", "wheel", **change)
    through = []
    for one in (theirs, ours):
        x, y, turn = one["path"][:, 0], one["path"][:, 1], one["path"][:, 2]
        through.append(((x + np.minimum(-0.6625 * np.cos(turn), 0) > 100.1) & (np.abs(y - 100) < 1.5)).any(0))
    share("all of her through the door", *through)
    share("touched the door", theirs["touched"][119], ours["touched"][119])
    share("touched it hard", theirs["hard"][119], ours["hard"][119])


def wall(**change):
    theirs, ours = flight("wall", "wheel", **change)
    a, b = theirs["path"], ours["path"]
    near("place at the wall, m", 0, np.hypot(*(a[-1, :2] - b[-1, :2])), 0.10)
    near("facing at the wall, degrees", 0, np.degrees(np.abs(yaw(a)[-1] - yaw(b)[-1])), 5)
    share("hit the wall hard", theirs["hard"][-1], ours["hard"][-1])


def rooms_seen(home, start_room, *path, hull):
    """New rooms with all of her out of the doorway, counted the same way for both simulators."""
    home, start_room, x, y, turn = (torch.as_tensor(part, dtype=torch.float64, device=CARD) for part in (home, start_room, *path))
    boxes = lambda first, many: home[:, first : first + 4 * many].reshape(-1, many, 4)
    gap = lambda x, y, box: torch.hypot(x - x.clamp(box[:, 0], box[:, 2]), y - y.clamp(box[:, 1], box[:, 3]))
    c, s, blocked, room = turn.cos(), turn.sin(), torch.zeros_like(x, dtype=torch.bool), torch.full_like(x, -1)
    for k in range(3):
        there = boxes(152, 3)[:, k]
        for at, off, wide in hull:
            blocked |= (there[:, 2] > 0) & (gap(x + at * c - off * s, y + at * s + off * c, there) < wide - 0.001)
    for k in range(4, -1, -1):
        inside = (home[:, 147 + k] >= 0) & (gap(x, y, boxes(127, 5)[:, k]) == 0)
        room = torch.where(inside, home[:, 147 + k], room)
    room[blocked] = -1
    return torch.stack([(room == k).any(0) & (start_room != k) for k in range(4)]).sum(0).cpu().numpy()


@functools.cache
def flown_in_3d(kind, fan):
    """The 8 saved sets of trips behind each other, and the rooms she found in each."""
    sets = [dict(np.load(HERE / f"seal3d_homes_{kind}{'' if fan else '_nofan'}_{dice}.npz")) for dice in range(8)]
    rooms = []
    for one in sets:
        x, y = one["millimetres"].transpose(1, 0, 2) / 1000.0
        rooms.append(rooms_seen(one["home"], one["begun"][:, 3], x, y, one["facing"], hull=bodies.SHAPES["seal"]["hull"]))
    each_trip = [name for name in sets[0] if name.startswith("body_")] + ["home", "begun", "which"]
    return {name: np.concatenate([one[name] for one in sets]) for name in each_trip}, np.array(rooms, float)


@torch.no_grad()
def trips(kind, fan, **change):
    """Today's brain in 600 homes, 8 sensor dice each side: rooms in 3D, here, and by fly.cu's own count."""
    whole = bodies.SHAPES["seal"]["hull"]
    hull = change.pop("hull", whole if fan else [one for one in whole if one[0] > FAN])
    change = ({"recoil": 0.0, "recoil_turn": 0.0} if kind == "locked" else {}) | change
    saved, theirs = flown_in_3d(kind, fan)
    n, net = len(saved["home"]), Net().load(HERE / "p_mega-still_1.json").to(CARD)
    crew = Crew("practice", n, 0, looks_a_move=1, shape="seal", hull=hull, **change)
    put(crew, saved, saved["begun"], saved["which"], minutes=10)
    memory, path, news = Net.blank(n), torch.zeros(2000, 3, n, device=CARD), torch.zeros(n, device=CARD)
    for look in range(2000):
        if look % 4 == 0:
            will, memory = net.think(crew.looks, memory)
        crew.fly(will.argmax(1))
        news += crew.out.news
        path[look] = torch.stack([crew.now.x, crew.now.y, crew.now.heading])
    path, ours = path.transpose(0, 1), []
    for some in np.split(np.arange(n), len(theirs)):
        ours.append(rooms_seen(saved["home"][some], saved["begun"][some, 3], *path[..., some], hull=hull))
    return theirs, np.array(ours, float), news.cpu().numpy().reshape(theirs.shape)


def homes(**change):
    for kind, most in (("locked", 0.05), ("free", 0.15)):
        with_fan, without = trips(kind, True, **change), trips(kind, False, **change)
        for words, (theirs, ours, counted) in (("", with_fan), (", fan passes through things", without)):
            each = (ours - theirs).mean(0)
            gap, doubt = each.mean(), 1.96 * each.std(ddof=1) / len(each) ** 0.5
            print(f"{kind} 3D{words}: {theirs.mean():.3f} rooms, fast {ours.mean():.3f}, gap {gap:+.3f} +-{doubt:.3f}, by itself {counted.mean():.3f}, limit {most}")
            assert abs(gap) <= most, "rooms a trip"
            assert (ours != counted).mean() < 0.005, "fly.cu counts rooms another way"
        assert with_fan[0].mean() < without[0].mean()
        assert with_fan[1].mean() < without[1].mean()


def room_left(crew, shape):
    """Metres between each Belfy's skin and the nearest wall or box. Below 0 she's inside it."""
    n, now, home = crew.n, crew.now, crew.home[crew.now.home.long()]
    c, s, least = now.heading.cos(), now.heading.sin(), torch.full((n,), 9.0, device=CARD)
    box, solid = home[:, 7:127].reshape(n, 30, 4), torch.arange(30, device=CARD) < home[:, 4:5]
    for at, off, wide in bodies.SHAPES[shape]["hull"]:
        x, y = now.x + at * c - off * s, now.y + at * s + off * c
        walls = torch.stack([x, y, home[:, 0] - x, home[:, 1] - y]).min(0).values
        aside, along = (p[:, None] - p[:, None].clamp(box[..., k], box[..., k + 2]) for k, p in enumerate((x, y)))
        boxes = torch.where(solid, torch.hypot(aside, along), 9.0).min(1).values
        least = torch.minimum(least, torch.minimum(walls, boxes) - wide)
    return least


def door_widths(home):
    doors = home[:, 152:].reshape(-1, 3, 4)
    return (doors[..., 2:] - doors[..., :2]).amax(2)


def starts(shape="seal", **change):
    n = 65_536
    crew = Crew("practice", n, 0, shape=shape, **change)
    crew.begin(torch.ones(n, dtype=torch.bool))
    lost, least = crew.out.over > 0, room_left(crew, shape)
    print(f"{shape}: {lost.float().mean():.3%} of new trips have no place to start, the tightest other one has {least[~lost].min() * 100:.1f} cm")
    assert lost.float().mean() < 0.01
    assert least[~lost].min() > 0


def never_in_a_wall(shape="seal", **change):
    n, deepest = 8192, 0
    for pilot in ("left", "random"):
        crew = Crew("practice", n, 47, shape=shape, **{"air": 0.0} | change)
        crew.begin(torch.ones(n, dtype=torch.bool))
        torch.manual_seed(4)
        inside = 0
        for _ in range(300):
            crew.fly((torch.rand(n, device=CARD) * 5).long() if pilot == "random" else crew.moves.new_full((n,), LEFT))
            left = torch.where(crew.out.over > 0, 9.0, room_left(crew, shape))
            deepest, inside = min(deepest, left.min().item()), inside + (left < -0.002).sum().item()
        print(f"{shape}, {pilot}: {inside} of {300 * n} moves end over 2 mm inside a wall, deepest so far {-deepest * 1000:.1f} mm")
    assert deepest > -0.002, "a move ends inside a wall"


def the_wheel_holds_the_floor(**change):
    """She sits still for a minute while the air slides past at 2 cm/s, with the wheel down and with no wheel."""
    drift = []
    for wheel in (WHEEL, 0.0):
        crew = Crew("score_0.71", 200, 0, shape="seal", **{"air": 0.02, "carry": 0.0, "wheel": wheel, "missed": 0.0} | change)
        crew.home[:] = torch.tensor([200.0, 200.0, 1, 1, *[0] * 160], device=CARD)
        crew.sit_exam()
        crew.now.x[:], crew.now.y[:] = 100, 100
        for _ in range(50):
            crew.fly(crew.moves.new_zeros(200))
        drift.append(torch.hypot(crew.now.x - 100, crew.now.y - 100).median().item())
    print(f"a minute of air at 2 cm/s: she drifts {drift[0]:.3f} m with the wheel, {drift[1]:.3f} m without")
    assert drift[0] < drift[1] / 2, "the wheel rubs the air"


def judge_knows_the_walls(**change):
    crew = Crew("score_0.71", 200, 0, shape="seal", **change)
    crew.home[:, :7] = torch.tensor([3.0, 3.0, 1, 1, 0, 0, 0], device=CARD)
    crew.home[:, 127:] = -1
    crew.sit_exam()
    crew.now.x[:], crew.now.y[:], crew.now.heading[:], crew.now.steps[:] = 1.4, 1.5, 0, -1
    crew.run(1)
    ahead, left, back, right = 2 * crew.told[0, [15, 17, 19, 21]].cpu().numpy()
    print(f"free space ahead {ahead:.3f}, left {left:.3f}, behind {back:.3f}, right {right:.3f} m")
    assert np.allclose([ahead, left, back, right], [1.6 - 0.5424, 1.5 - 0.359, 1.4 - 0.6625, 1.5 - 0.359], atol=0.002)


CHECKS = (same_path, speed_stop_and_back, half_turn, slip, door, wall, judge_knows_the_walls, starts, never_in_a_wall, the_wheel_holds_the_floor, homes)


@pytest.mark.parametrize("check", CHECKS)
def test_the_seal_flies_like_in_3d(check):
    check()


def test_the_exam_leaves_out_trips_she_cannot_start():
    gone = [np.isnan(score.trips("forward", "score_0.71", roll, shape="seal", air=0.0)[0]) for roll in (0, 1)]
    print(f"{gone[0].sum()} of 1,200 exam trips have no way of facing that fits her")
    assert (gone[0] == gone[1]).all()
    assert 0 < gone[0].sum() < 240


def test_the_pup_never_ends_a_move_in_a_wall():
    never_in_a_wall("pup")


def test_her_exam_has_doors_she_fits_through():
    old, new = (np.load(HERE / f"homes_{name}.npz") for name in ("score_0.71", score.EXAMS["seal"]))
    widths, she = door_widths(torch.from_numpy(new["home"])), max(bodies.across(shape) for shape in ("seal", "pup"))
    print(f"she's {she:.3f} m wide, and the narrowest door in her exam is {widths[widths > 0].min():.3f} m")
    assert widths[widths > 0].min() > she + 0.05
    assert all((old[name] == new[name]).all() for name in old.files if name.startswith("exam_"))
    tight, roomy = (np.nanmean(score.trips("map", name, shape="seal", air=0.0)[0]) for name in ("score_0.71", score.EXAMS["seal"]))
    print(f"a pilot that knows the map finds {tight:.2f} rooms behind 0.71 m doors and {roomy:.2f} in her own exam")
    assert roomy > 3 * tight


@pytest.mark.parametrize("shape", ["seal", "pup"])
def test_she_only_practises_where_the_doors_let_her_through(shape):
    crew = Crew("practice", 8192, 0, shape=shape)
    crew.begin(torch.ones(8192, dtype=torch.bool))
    widths = door_widths(crew.home[crew.now.home.long()])
    print(f"narrowest practice door {widths[widths > 0].min():.2f} m")
    assert widths[widths > 0].min() > 0.75


def test_the_pup_waits_for_her_3d_flights(tmp_path, monkeypatch):
    monkeypatch.setattr(practise, "HERE", tmp_path)
    with pytest.raises(SystemExit, match="3D"):
        practise.practise("never", 1, 1, shape="pup")


def test_her_exam_bodies_are_seal_bodies():
    crew = Crew("score_0.71", 1200, 0, shape="seal")
    crew.sit_exam()
    seal = bodies.SHAPES["seal"]
    for name in ("mass", "mass_side", "cda", "cda_side", "inertia", "give", "wheel"):
        drawn, (low, high) = getattr(crew.body, name).cpu().numpy(), seal[name]
        assert low * 0.999 <= drawn.min() < low + 0.1 * (high - low), name
        assert high * 1.001 >= drawn.max() > high - 0.1 * (high - low), name
    assert torch.corrcoef(torch.stack([crew.body.mass, crew.body.mass_side]))[0, 1] > 0.999


def test_the_pup_flies_like_her_paper_sums():
    """The pup has never flown in 3D, so all I can hold her to is sealbody/two/shape_change.json's own range."""
    starts("pup")
    for move, low, high in ((FORWARD, 0.068, 0.096), (BACK, 0.048, 0.073), (LEFT, 0.17, 0.23)):
        crew = Crew("score_0.71", 200, 0, shape="pup", air=0.0, missed=0.0)
        crew.home[:] = torch.tensor([200.0, 200.0, 1, 1, *[0] * 160], device=CARD)
        crew.sit_exam()
        crew.now.x[:], crew.now.y[:] = 100, 100
        for _ in range(50):
            crew.fly(crew.moves.new_full((200,), move))
        fast = crew.now.spin.abs() if move == LEFT else torch.hypot(crew.now.vx, crew.now.vy)
        print(f"pup, move {move}: {fast.median():.3f}, paper says {low} to {high}")
        assert low <= fast.median() <= high


def swapped(text):
    return re.sub(r"body\.(mass_side|mass)\b", lambda one: "body.mass" if one[1] == "mass_side" else "body.mass_side", text)


def without(low, high):
    return {"hull": [one for one in bodies.SHAPES["seal"]["hull"] if not (low <= one[0] <= high and one[2] < 0.1)]}


SIDEWAYS = "(body.mass_side - body.mass) * u * w"
RUBS = "body.wheel / (hypotf"
PLANTS = {
    "no mistake": lambda: ({}, []),
    "no sideways push": lambda: ({}, [(SIDEWAYS, "0 * u * w")]),
    "half the sideways push": lambda: ({}, [(SIDEWAYS, "0.5f * " + SIDEWAYS)]),
    "sideways push the wrong way": lambda: ({}, [(SIDEWAYS, "-" + SIDEWAYS)]),
    "the two weights swapped": lambda: ({}, [("", "")]),
    "fan at the nose": lambda: ({"fan_at": -bodies.SHAPES["seal"]["fan_at"]}, []),
    "no fan": lambda: ({"fan": 0.0}, []),
    "drag all in the middle": lambda: ({"drag_front": 0.0, "drag_back": 0.0}, []),
    "drag ahead 10% up": lambda: ({}, [("slows * body.cda *", "1.1f * slows * body.cda *")]),
    "drag ahead 10% down": lambda: ({}, [("slows * body.cda *", "0.9f * slows * body.cda *")]),
    "no recoil": lambda: ({"recoil": 0.0, "recoil_turn": 0.0}, []),
    "a wheel that never rubs": lambda: ({}, [(RUBS, "0 * " + RUBS)]),
    "a wheel that rubs 4 times more": lambda: ({}, [(RUBS, "4 * " + RUBS)]),
    "sensor where the round body has it": lambda: ({"nose": 0.27}, []),
    "fins that don't touch": lambda: (without(-FIN, FIN), []),
    "a fan that doesn't touch": lambda: (without(-1, FAN), []),
    "a touch that never turns her": lambda: ({}, [("lever / body.inertia", "0 * lever")]),
    "rooms counted by her middle": lambda: ({}, [("at_door(now, door)", "gap(now.x, now.y, door) < RADIUS - 0.001f")]),
    "a stuck body keeps her new heading": lambda: ({}, [("now.heading = facing, now.spin = 0;", "now.spin = 0;")]),
    "air that carries her backwards": lambda: ({}, [("wind_x = now.vx - ax, wind_y = now.vy - ay", "wind_x = ax - now.vx, wind_y = ay - now.vy")]),
    "moving air that doesn't carry her": lambda: ({"carry": 0.0}, []),
    "a wheel that rubs the air": lambda: ({}, [("hypotf(now.vx, now.vy) + 0.002f", "hypotf(u, w) + 0.002f"), ("rubs * (now.vx * c + now.vy * s)", "rubs * u"), ("rubs * (now.vy * c - now.vx * s)", "rubs * w")]),
    "the judge is told the round body's walls": lambda: ({}, [("far - skin(k)", "far - RADIUS")]),
}

QUICKEST = {
    "rooms counted by her middle": homes,
    "a stuck body keeps her new heading": never_in_a_wall,
    "a wheel that rubs the air": the_wheel_holds_the_floor,
    "the judge is told the round body's walls": judge_knows_the_walls,
    "a wheel that never rubs": speed_stop_and_back,
    "a wheel that rubs 4 times more": speed_stop_and_back,
    "fins that don't touch": door,
    "a fan that doesn't touch": judge_knows_the_walls,
    "a touch that never turns her": door,
    "no recoil": speed_stop_and_back,
}


@pytest.mark.parametrize("name", PLANTS)
def test_planted_mistakes_are_caught(name, monkeypatch):
    change, swaps = PLANTS[name]()
    code = bodies.FLIGHT
    for old, new in swaps:
        assert code.count(old) == 1 or not old, old
        code = code.replace(old, new) if old else swapped(code)
    monkeypatch.setattr(bodies, "FLIGHT", code)
    caught = []
    for check in sorted(CHECKS, key=lambda check: check is not QUICKEST.get(name)):
        try:
            check(**change)
        except AssertionError as failed:
            caught.append(f"{check.__name__} ({str(failed).splitlines()[0] if str(failed) else 'limit'})")
            break
    print(f"{name}: {caught or 'nothing caught it'}")
    assert bool(caught) == (name != "no mistake")
