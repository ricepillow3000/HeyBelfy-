import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEA = ROOT / "rive" / "sea"
INDEX = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
PALETTE = {"141C33", "25335C", "6086F2", "9FABCF", "FF9DB8", "FFFFFF"}
DEFAULT_FPS = 60


def _scene():
    path = SEA / "scene.rml"
    assert path.exists(), "rive/sea/scene.rml is missing: the seals and the ocean live there"
    return ET.fromstring(path.read_text(encoding="utf-8"))


def _board(name):
    for board in _scene().iter("Artboard"):
        if board.get("name") == name:
            return board
    raise AssertionError(f"the {name} artboard is missing from rive/sea/scene.rml")


def _node(board, name):
    found = [e for e in board.iter() if e.get("name") == name and e.tag in ("Node", "Shape")]
    assert found, f"the {name} node is missing from the {board.get('name')} artboard"
    return found[0]


def _animation(board, name):
    found = [a for a in board.iter("LinearAnimation") if a.get("name") == name]
    assert found, f"the {name} animation is missing from the {board.get('name')} artboard"
    return found[0]


def _seconds(anim):
    return int(anim.get("duration")) / int(anim.get("fps", DEFAULT_FPS))


def _tracks(board, anim):
    names = {e.get("id"): e.get("name") for e in board.iter() if e.get("id")}
    tracks = {}
    for obj in anim.iter("KeyedObject"):
        for prop in obj.iter("KeyedProperty"):
            keys = [(int(k.get("frame")), float(k.get("value")), k.get("interpolationType", "hold")) for k in prop]
            tracks[(names[obj.get("objectId")], prop.get("property"))] = keys
    return tracks


def _value(keys, frame):
    for (f0, v0, how), (f1, v1, _) in zip(keys, keys[1:]):
        if f0 <= frame < f1:
            return v0 if how == "hold" else v0 + (v1 - v0) * (frame - f0) / (f1 - f0)
    return keys[-1][1]


def _layer(board, name):
    machine = next(board.iter("StateMachine"))
    found = [layer for layer in machine.iter("StateMachineLayer") if layer.get("name") == name]
    assert found, f"the {name} layer is missing from the {board.get('name')} state machine"
    return found[0]


def _view_model(board):
    for vm in _scene().iter("ViewModel"):
        if vm.get("id") == board.get("viewModelId"):
            return vm
    raise AssertionError(f"the {board.get('name')} artboard has no view model")


def _property_id(board, name, tag):
    for prop in _view_model(board):
        if prop.get("name") == name:
            assert prop.tag == tag, f"{name} on {board.get('name')} must be a {tag}, found {prop.tag}"
            return prop.get("id")
    raise AssertionError(f"the {board.get('name')} view model needs a {name} property")


def _collect(node, dx, dy, found):
    for child in node:
        if child.tag not in ("Node", "Shape"):
            continue
        x = dx + float(child.get("x", 0))
        y = dy + float(child.get("y", 0))
        paint = child.find("Fill/SolidColor")
        if paint is not None:
            code = paint.get("colorValue")
            alpha = int(code[:2], 16) / 255 if len(code) == 8 else 1.0
            for rect in child.findall("Rectangle"):
                w, h = float(rect.get("width")), float(rect.get("height"))
                left = x + float(rect.get("x", 0)) - w * float(rect.get("originX", 0.5))
                top = y + float(rect.get("y", 0)) - h * float(rect.get("originY", 0.5))
                found.append((left, top, w, h, code[-6:].upper(), alpha))
        _collect(child, x, y, found)


def _cells(root, unit):
    found = []
    _collect(root, 0, 0, found)
    grid, off_grid = {}, []
    for left, top, w, h, color, alpha in reversed(found):
        edges = [left / unit, top / unit, w / unit, h / unit]
        if any(abs(e - round(e)) > 1e-6 for e in edges):
            off_grid.append((left, top, w, h))
            continue
        for i in range(round(w / unit)):
            for j in range(round(h / unit)):
                grid[(round(left / unit) + i, round(top / unit) + j)] = (color, alpha)
    assert not off_grid, f"pixels must sit on the {unit} unit grid, these do not: {off_grid[:3]}"
    return grid


def _site_cells(svg_class):
    chunks = re.findall(rf'<svg class="{svg_class}"[^>]*>(.*?)</svg>', INDEX, re.S)
    assert chunks, f"site/index.html has no {svg_class} svg"
    assert len(set(chunks)) == 1, f"the site draws its {svg_class} art differently each time"
    grid = {}
    for tag in re.findall(r"<rect ([^>]*)/>", chunks[0]):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        for i in range(int(a["width"])):
            for j in range(int(a["height"])):
                grid[(int(a["x"]) + i, int(a["y"]) + j)] = (a["fill"][1:].upper(), float(a.get("fill-opacity", 1)))
    return grid


def _same_art(rive, site, what):
    def close(a, b):
        return a is not None and b is not None and a[0] == b[0] and abs(a[1] - b[1]) < 0.01

    diff = sorted(c for c in set(rive) | set(site) if not close(rive.get(c), site.get(c)))
    assert not diff, f"{what} is not the site's art, cells (col,row) that differ: {diff[:8]}"


def _poke_parts(board):
    layer = _layer(board, "Poke")
    states = {s.get("id"): s for s in layer.iter("AnimationState")}
    anims = {a.get("id"): a for a in board.iter("LinearAnimation")}
    start = layer.find("EntryState/StateTransition").get("stateToId")
    rest = states[start]
    assert not _tracks(board, anims[rest.get("animationId")]), "the Poke layer rests on an animation that moves nothing"
    out = rest.findall("StateTransition")
    assert len(out) == 1, "the rest state needs exactly one way out: the poke trigger"
    poke = states[out[0].get("stateToId")]
    return layer, rest, out[0], poke, anims[poke.get("animationId")]


def test_sea_uses_only_the_brand_colors():
    codes = [e.get("colorValue") for e in _scene().iter() if e.get("colorValue")]
    assert codes, "the sea scene has no colors at all"
    bad = sorted(c for c in codes if not re.fullmatch(r"[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8}", c) or c[-6:].upper() not in PALETTE)
    assert not bad, f"the sea uses colors outside the brand palette: {bad}"


def test_sea_has_a_seal_and_an_ocean_that_do_not_overlap():
    boards = {b.get("name"): b for b in _scene().iter("Artboard")}
    assert set(boards) == {"Seal", "Ocean"}, f"expected a Seal and an Ocean artboard, found {sorted(boards)}"
    assert (boards["Seal"].get("width"), boards["Seal"].get("height")) == ("40", "36"), "the Seal is 10 by 8 pixels at 4 units each, plus one pixel of headroom for the hop"
    assert (boards["Ocean"].get("width"), boards["Ocean"].get("height")) == ("240", "112"), "the Ocean fills the 15rem by 7rem window"
    for b in boards.values():
        assert b.get("defaultStateMachineId") and b.get("viewModelId"), f"the {b.get('name')} artboard needs a state machine and a view model"

    def box(b):
        x, y = float(b.get("x", 0)), float(b.get("y", 0))
        return x, y, x + float(b.get("width")), y + float(b.get("height"))

    a, o = box(boards["Seal"]), box(boards["Ocean"])
    assert a[2] <= o[0] or o[2] <= a[0] or a[3] <= o[1] or o[3] <= a[1], "the Seal and Ocean artboards sit on top of each other on the stage: give them their own x and y"


def test_view_models_carry_the_blink_delay_and_the_poke():
    _property_id(_board("Seal"), "blinkDelay", "ViewModelPropertyNumber")
    _property_id(_board("Seal"), "poke", "ViewModelPropertyTrigger")
    _property_id(_board("Ocean"), "poke", "ViewModelPropertyTrigger")
    vm = _view_model(_board("Seal"))
    delay_id = _property_id(_board("Seal"), "blinkDelay", "ViewModelPropertyNumber")
    start = [i for i in vm.iter("ViewModelInstanceNumber") if i.get("viewModelPropertyId") == delay_id]
    assert start and float(start[0].get("propertyValue")) == -1, "blinkDelay starts at -1 so a seal waits until the page has written its own delay"


def test_seal_rest_art_is_the_site_seal_pixel_for_pixel():
    board = _board("Seal")
    grid = _cells(board, 4)
    top = min(y for _, y in grid)
    assert top == 1 and max(y for _, y in grid) + 1 == float(board.get("height")) / 4, "the seal stands on the bottom edge with one pixel of headroom above her for the hop"
    _same_art({(x, y - top): v for (x, y), v in grid.items()}, _site_cells("px-seal"), "the Rive seal")


def test_ocean_sun_and_waves_are_the_site_art_pixel_for_pixel():
    board = _board("Ocean")
    _same_art(_cells(_node(board, "Sun"), 6), _site_cells("sun"), "the Rive sun")
    _same_art(_cells(_node(board, "Back"), 5), _site_cells("wave back"), "the back wave")
    _same_art(_cells(_node(board, "Front"), 5), _site_cells("wave front"), "the front wave")


def test_seal_blinks_every_six_seconds_like_the_page():
    board = _board("Seal")
    blink = _animation(board, "Blink")
    assert blink.get("loopValue") == "loop" and _seconds(blink) == 6, "the seal blink loops every 6s"
    ((_, prop), keys), = _tracks(board, blink).items()
    assert prop == "scaleY", "a blink squashes the eyes up and down"
    fps, total = int(blink.get("fps", DEFAULT_FPS)), int(blink.get("duration"))
    assert fps * 6 == total, "blink frames must add up to 6 seconds"
    assert [(f, v) for f, v, _ in keys] == [(0, 1.0), (round(0.94 * total), 1.0), (round(0.96 * total), 0.15), (total, 1.0)], "the eyes stay open to 94% of the loop, are shut to 0.15 at 96% and open again at 100%"


def test_each_seal_waits_its_own_blink_delay_in_seconds():
    board = _board("Seal")
    nodes = {e.get("id"): e for e in board.iter() if e.get("id")}
    anims = {a.get("id"): a for a in board.iter("LinearAnimation")}
    delay_id = _property_id(board, "blinkDelay", "ViewModelPropertyNumber")
    layer = _layer(board, "Blink")
    states = {s.get("id"): s for s in layer.iter("AnimationState")}
    armed = states[layer.find("EntryState/StateTransition").get("stateToId")]
    assert not _tracks(board, anims[armed.get("animationId")]), "a seal waits still until the page has written its blinkDelay"
    (written,) = armed.findall("StateTransition")
    cond = written.find("TransitionViewModelCondition")
    reads = [d.get("sourcePathIds").split("-")[-1] for d in cond.iter("DataBindContext")]
    zero = cond.find("TransitionValueNumberComparator")
    assert reads == [delay_id] and cond.get("opValue") == "greaterThanOrEqual" and zero is not None and float(zero.get("value")) == 0, "the seal leaves its first state once blinkDelay is 0 or more"
    wait = states[written.get("stateToId")]
    (gate,) = wait.findall("StateTransition")
    blink = states[gate.get("stateToId")]
    assert anims[blink.get("animationId")].get("name") == "Blink" and not blink.findall("StateTransition"), "after the wait the seal blinks forever"
    cond = gate.find("TransitionViewModelCondition")
    reads = [d.get("sourcePathIds").split("-")[-1] for d in cond.iter("DataBindContext")]
    assert reads == [delay_id], f"the blink gate reads blinkDelay, found {reads}"
    assert cond.get("opValue") == "greaterThanOrEqual", "the gate opens once the clock reaches blinkDelay"
    clock = cond.find("TransitionPropertyComponentComparator")
    assert clock is not None and nodes[clock.get("objectId")].get("name") == "Timer" and clock.get("propertyKey") == "13", "the gate reads the Timer node's x"
    delay = anims[wait.get("animationId")]
    ((who, prop), keys), = _tracks(board, delay).items()
    assert (who, prop) == ("Timer", "x"), "the wait moves the Timer node's x"
    fps = int(delay.get("fps", DEFAULT_FPS))
    assert all(abs(v - f / fps) < 0.01 for f, v, _ in keys), "the Timer's x counts one unit per second so blinkDelay is in seconds"
    assert keys[-1][1] >= 12, "the clock runs at least 12 seconds so a long blinkDelay still blinks"


def _pattern_period(svg_class, unit):
    grid = _site_cells(svg_class)
    cols = {x: sorted((y, v) for (xx, y), v in grid.items() if xx == x) for x in {x for x, _ in grid}}
    return next(p for p in range(1, len(cols)) if all(cols[x] == cols[(x + p) % len(cols)] for x in cols)) * unit


def test_waves_loop_seamlessly_in_held_steps_at_todays_pace_in_opposite_directions():
    board = _board("Ocean")
    steps = {}
    for anim_name, node, seconds, pause in [("WavesBack", "Back", 4.8, 0.3), ("WavesFront", "Front", 3.2, 0.2)]:
        anim = _animation(board, anim_name)
        assert anim.get("loopValue") == "loop" and abs(_seconds(anim) - seconds) < 1e-6, f"{anim_name} loops every {seconds}s"
        ((who, prop), keys), = _tracks(board, anim).items()
        assert (who, prop) == (node, "x"), f"{anim_name} slides the {node} wave sideways"
        assert len(keys) == 16 and all(k[2] == "hold" for k in keys), f"{anim_name} must jump in 16 held steps, not glide"
        total = int(anim.get("duration"))
        assert [k[0] for k in keys] == [total * i // 16 for i in range(16)], f"{anim_name} steps must be evenly spaced"
        assert abs(total / 16 / int(anim.get("fps", DEFAULT_FPS)) - pause) < 1e-6, f"{anim_name} steps every {pause}s like the page"
        diffs = {round(b[1] - a[1], 6) for a, b in zip(keys, keys[1:])}
        assert len(diffs) == 1 and abs(next(iter(diffs))) == 5, f"{anim_name} must move exactly 5 units every step, found {diffs}"
        step = diffs.pop()
        period = _pattern_period("wave back" if node == "Back" else "wave front", 5)
        assert abs(step) * 16 == period, f"one loop must travel exactly one pattern period ({period}) so it wraps without a jump"
        steps[node] = step
        assert abs(keys[-1][1] + step - keys[0][1]) == period, f"{anim_name} must wrap by one more step, not jump"
        node_x = float(_node(board, node).get("x"))
        assert node_x == keys[0][1], f"the {node} wave rests at its first key"
        assert min(k[1] for k in keys) + 320 >= 240 and max(k[1] for k in keys) <= 0, f"the {node} wave must cover the whole artboard on every step"
        used = [s for s in _layer(board, "Waves" + node).iter("AnimationState") if s.get("animationId") == anim.get("id")]
        assert used, f"{anim_name} must play from the state machine without a trigger"
    assert steps["Back"] < 0 < steps["Front"], f"the back wave moves left and the front one right, found {steps}"


def _abs_xy(board, name):
    def walk(node, dx, dy):
        for child in node:
            x, y = dx + float(child.get("x", 0)), dy + float(child.get("y", 0))
            if child.get("name") == name and child.tag in ("Node", "Shape"):
                return x, y
            found = walk(child, x, y)
            if found:
                return found
    return walk(board, 0, 0)


def test_ocean_pieces_sit_where_the_page_puts_them_in_the_right_order():
    board = _board("Ocean")
    assert _abs_xy(board, "Sun") == (204, 10), "the sun sits 0.75rem from the right and 0.6rem from the top, in whole units"
    assert _abs_xy(board, "Back")[1] == 61 and _abs_xy(board, "Front")[1] == 77, "the waves sit 0.7rem and -0.3rem from the bottom, in whole units"
    order = [c.get("name") for c in board if c.tag == "Node"]
    assert order == ["Splash", "Front", "Back", "Sun"], f"first sibling draws on top: splash, front wave, back wave, sun, found {order}"


def test_every_resting_position_is_a_whole_unit_so_edges_stay_sharp():
    for el in _scene().iter():
        if el.tag in ("Node", "Shape", "Rectangle"):
            for key in ("x", "y"):
                assert float(el.get(key, 0)) == int(float(el.get(key, 0))), f"{el.tag} {el.get('name')} has a fractional {key}: {el.get(key)}"


def test_poke_squishes_and_hops_the_seal_once_then_goes_back_to_idle():
    board = _board("Seal")
    layer, rest, to_poke, poke_state, poke = _poke_parts(board)
    trigger = _property_id(board, "poke", "ViewModelPropertyTrigger")
    reads = [d.get("sourcePathIds").split("-")[-1] for d in to_poke.iter("DataBindContext")]
    assert reads == [trigger] and to_poke.find(".//TransitionValueTriggerComparator") is not None, "the poke trigger starts the poke"
    back = poke_state.findall("StateTransition")
    assert len(back) == 1 and back[0].get("stateToId") == rest.get("id"), "the poke state must lead back to rest"
    assert back[0].get("enableExitTime") == "true" and back[0].get("exitTimeIsPercetange") == "true" and back[0].get("exitTime") == "100" and back[0].find(".//TransitionViewModelCondition") is None, "the poke runs to its very end, then rests"
    assert poke.get("loopValue", "oneShot") == "oneShot" and 0.3 <= _seconds(poke) <= 0.5, "a poke lasts about 0.4s and plays once"
    tracks = _tracks(board, poke)
    assert min(v for _, v, _ in tracks[("Squish", "scaleY")]) < 1, "the seal squishes down"
    assert min(v for _, v, _ in tracks[("Hop", "y")]) < 0, "the seal hops up"
    eyes = [v for _, v, _ in tracks[("EyesPoke", "scaleY")]]
    shuts = sum(1 for a, b in zip(eyes, eyes[1:]) if a > 0.5 >= b)
    assert shuts == 2, f"a poke is a happy double blink, found {shuts} blinks"
    for key, keys in tracks.items():
        assert keys[0][1] == keys[-1][1], f"{key} must end where it began so the seal rests exactly as before"
    assert all(k[2] == "hold" for keys in tracks.values() for k in keys[:-1]), "the poke jumps pixel to pixel with held keys, it never smears pixels between sizes"
    for frame in range(int(poke.get("duration")) + 1):
        def at(key, default):
            return _value(tracks[key], frame) if key in tracks else default

        sx, sy = at(("Squish", "scaleX"), 1), at(("Squish", "scaleY"), 1)
        hop, blink = at(("Hop", "y"), 0), at(("EyesPoke", "scaleY"), 1)
        xs = [20 + (4 * k - 20) * sx for k in range(11)] + [20 + (-12 + 0) * sx, 20 + (-8) * sx, 20 + 8 * sx, 20 + 12 * sx]
        ys = [36 + hop + (4 * r - 32) * sy for r in range(9)] + [36 + hop + sy * (-20 + d * 4 * blink) for d in (-1, 1)]
        off = [v for v in xs + ys if abs(v - round(v)) > 1e-6]
        assert not off, f"at frame {frame} pixel edges fall between whole units {off[:3]}, so they would blur"
        assert sx <= 1 and 36 + hop - 32 * sy >= -1e-6 and hop <= 0, f"at frame {frame} the seal leaves her artboard and gets clipped"


def test_poke_shows_its_first_change_on_the_very_next_frame():
    board = _board("Seal")
    *_, poke = _poke_parts(board)
    tracks = _tracks(board, poke)
    fps = int(poke.get("fps", DEFAULT_FPS))
    first = next(f for f in range(int(poke.get("duration")) + 1) if any(_value(keys, f) != _value(keys, 0) for keys in tracks.values()))
    assert first == 1, f"the poke sits still for {first} frames ({first / fps:.2f}s) before anything moves, so a tap feels late: the first change must land on frame 1"


def test_poke_runs_a_splash_along_the_front_wave_once_then_goes_back_to_idle():
    board = _board("Ocean")
    layer, rest, to_poke, poke_state, poke = _poke_parts(board)
    trigger = _property_id(board, "poke", "ViewModelPropertyTrigger")
    reads = [d.get("sourcePathIds").split("-")[-1] for d in to_poke.iter("DataBindContext")]
    assert reads == [trigger] and to_poke.find(".//TransitionValueTriggerComparator") is not None, "the poke trigger starts the splash"
    back = poke_state.findall("StateTransition")
    assert len(back) == 1 and back[0].get("stateToId") == rest.get("id"), "the splash state must lead back to rest"
    assert back[0].get("enableExitTime") == "true" and back[0].get("exitTimeIsPercetange") == "true" and back[0].get("exitTime") == "100" and back[0].find(".//TransitionViewModelCondition") is None, "the splash runs to its very end, then rests"
    assert poke.get("loopValue", "oneShot") == "oneShot", "the splash plays once"
    tracks = _tracks(board, poke)
    run = [v for _, v, _ in tracks[("Splash", "x")]]
    assert max(run) - min(run) >= 150, "the splash runs most of the way along the wave"
    glow = [v for _, v, _ in tracks[("Splash", "opacity")]]
    assert max(glow) >= 0.9 and glow[0] == 0 and glow[-1] == 0, "the splash fades in and out"
    assert float(_node(board, "Splash").get("opacity")) == 0, "no splash shows while the ocean idles"
    for key, keys in tracks.items():
        assert keys[0][1] == keys[-1][1], f"{key} must end where it began so the ocean rests exactly as before"


def test_idle_only_blinks_and_waves():
    allowed = {"Seal": {"EyesIdle", "Timer"}, "Ocean": {"Back", "Front"}}
    for name, ok in allowed.items():
        board = _board(name)
        moved = set()
        for layer in board.iter("StateMachineLayer"):
            if layer.get("name") == "Poke":
                continue
            for state in layer.iter("AnimationState"):
                anim = next(a for a in board.iter("LinearAnimation") if a.get("id") == state.get("animationId"))
                moved |= {who for who, _ in _tracks(board, anim)}
        assert moved == ok, f"while idle the {name} may only move {sorted(ok)}, found {sorted(moved)}"
    seal = _board("Seal")
    _, _, _, _, poke = _poke_parts(seal)
    assert not {who for who, _ in _tracks(seal, poke)} & allowed["Seal"], "the poke must key its own nodes so it never freezes the idle blink"


def test_rive_sea_needs_no_script():
    assert not list(SEA.rglob("*.luau")), "the seals and the ocean are plain timelines and transitions, keep them script free"


def test_rive_sea_agent_notes_say_no_login():
    notes = SEA / "CLAUDE.md"
    assert notes.exists(), "keep rive/sea/CLAUDE.md, it tells helpers never to log in"
    text = notes.read_text(encoding="utf-8")
    assert re.search(r"never run .?rive login", text) and "illustrate" in text and "@AGENTS.md" in text, "rive/sea/CLAUDE.md must say never run `rive login`, publish, push or illustrate: those need John's account"
    agents = (SEA / "AGENTS.md").read_text(encoding="utf-8")
    assert "rive illustrate <what to draw>" not in agents and "rive svg" in agents, "rive/sea/AGENTS.md must send artwork to rive svg, not to rive illustrate"
