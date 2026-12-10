import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "rive" / "clippings"
SCENE_FILE = DIR / "scene.rml"
PALETTE = {"141C33", "25335C", "6086F2", "9FABCF", "FF9DB8", "FFFFFF"}
CLIPPINGS = ["HarpPup", "Swim", "Rock"]


def _scene():
    assert SCENE_FILE.exists(), "rive/clippings/scene.rml is missing: the clippings toy isn't built yet"
    return SCENE_FILE.read_text(encoding="utf-8")


def _root():
    return ET.fromstring(_scene())


def _board(name):
    for b in _root().findall("Artboard"):
        if b.get("name") == name:
            return b
    raise AssertionError(f"the {name} artboard is missing from rive/clippings/scene.rml")


def _props():
    vm = _root().find("ViewModel")
    return {p.get("id"): p.get("name") for p in vm if p.tag.startswith("ViewModelProperty")}


def _graph(name):
    """states by animation name, and every transition as (from, to, what fires it)"""
    board = _board(name)
    anims = {a.get("id"): a.get("name") for a in board.findall("LinearAnimation")}
    layer = board.find("StateMachine/StateMachineLayer")
    states = {s.get("id"): anims[s.get("animationId")] for s in layer.findall("AnimationState")}
    props = _props()
    edges, fires = [], {}
    for s in layer.findall("AnimationState"):
        src = states[s.get("id")]
        fires[src] = [f.get("eventId") for f in s.findall("StateMachineFireEvent")]
        for t in s.findall("StateTransition"):
            if t.get("disabled") == "true":
                continue
            conds = []
            for c in t.findall("TransitionViewModelCondition"):
                path = c.find(".//DataBindContext").get("sourcePathIds").split("-")[-1]
                want = c.find("TransitionValueBooleanComparator")
                conds.append(props[path] + ("" if want is None else "=" + want.get("value")))
            if t.get("enableExitTime") == "true":
                conds.append("exit")
            edges.append((src, states[t.get("stateToId")], tuple(conds)))
    return board, edges, fires


def _keys(board, node, anim, prop):
    node_id = next(n.get("id") for n in board.iter() if n.tag in ("Node", "Shape") and n.get("name") == node)
    a = next(a for a in board.findall("LinearAnimation") if a.get("name") == anim)
    for ko in a.findall("KeyedObject"):
        if ko.get("objectId") == node_id:
            for kp in ko.findall("KeyedProperty"):
                if kp.get("property") == prop:
                    return [float(k.get("value")) for k in kp]
    return []


def test_clippings_use_only_the_brand_colors():
    colors = {c[-6:].upper() for c in re.findall(r'colorValue="([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})"', _scene())}
    extra = sorted(colors - PALETTE)
    assert not extra, f"the clippings use colors outside the palette: {extra}"


def test_clippings_have_the_clipping_artboards_and_a_scrap():
    names = [b.get("name") for b in _root().findall("Artboard")]
    assert sorted(names) == ["HarpPup", "Rock", "Scrap", "Swim"], f"one artboard per clipping plus the Scrap the page drops, found {names}"


def test_every_clipping_has_the_page_controls():
    props = _props()
    assert sorted(props.values()) == ["carried", "retape", "side", "tug"], f"the view model needs tug, carried, retape and side, found {sorted(props.values())}"
    for name in CLIPPINGS:
        assert [e.get("name") for e in _board(name).findall("Event")] == ["ripped"], f"{name} needs the ripped event"


def test_every_clipping_has_its_states():
    for name in CLIPPINGS:
        _, edges, _ = _graph(name)
        states = {e[0] for e in edges} | {e[1] for e in edges}
        assert {"Stuck", "Tug1", "Tug2", "Ripped", "Free", "Carried", "Retape"} <= states, f"{name} is missing a state, found {sorted(states)}"


def test_each_tug_moves_exactly_one_step_and_the_third_rips():
    for name in CLIPPINGS:
        _, edges, _ = _graph(name)
        tugs = sorted((a, b) for a, b, c in edges if c == ("tug",))
        assert tugs == [("Stuck", "Tug1"), ("Tug1", "Tug2"), ("Tug2", "Ripped")], f"{name}: tugs must go Stuck>Tug1>Tug2>Ripped one step each, found {tugs}"
        assert not [e for e in edges if "tug" in "".join(e[2]) and e[2] != ("tug",)], f"{name}: a tug transition carries an extra condition"
        settle = [(b, c) for a, b, c in edges if a == "Ripped" and "exit" in c]
        assert settle == [("Free", ("exit",))], f"{name}: after the rip the clipping must settle into Free, found {settle}"


def test_only_the_rip_fires_the_ripped_event():
    for name in CLIPPINGS:
        board, _, fires = _graph(name)
        ripped = [e.get("id") for e in board.findall("Event") if e.get("name") == "ripped"]
        assert fires["Ripped"] == ripped, f"{name}: Ripped must fire the ripped event, found {fires['Ripped']}"
        assert not [s for s, f in fires.items() if f and s != "Ripped"], f"{name}: only Ripped may fire an event"


def test_retape_works_from_every_state_but_stuck_and_returns_to_stuck():
    for name in CLIPPINGS:
        _, edges, _ = _graph(name)
        into = sorted(a for a, b, c in edges if c == ("retape",))
        assert into == ["Carried", "Free", "Ripped", "Tug1", "Tug2"], f"{name}: retape must reset from Tug1, Tug2, Ripped, Free and Carried, found {into}"
        assert all(b == "Retape" for a, b, c in edges if c == ("retape",)), f"{name}: retape must go to Retape"
        leaving = [(b, c) for a, b, c in edges if a == "Retape"]
        assert leaving == [("Stuck", ("exit",))], f"{name}: Retape must end in Stuck, found {leaving}"


def test_the_pull_wobbles_and_gets_harder():
    for name in CLIPPINGS:
        board, _, _ = _graph(name)
        one, two = (max(abs(v) for v in _keys(board, "Wobble", t, "rotation")) for t in ("Tug1", "Tug2"))
        assert one >= 0.05, f"{name}: tug 1 must swing the clipping, peak {one}"
        assert two > one, f"{name}: tug 2 must pull harder than tug 1 ({two} vs {one})"
        assert max(abs(v) for v in _keys(board, "Wobble", "Tug1", "x")) >= 3, f"{name}: tug 1 must also slide toward the pull"


def test_carried_lifts_to_1_06_and_sways():
    for name in CLIPPINGS:
        board, _, _ = _graph(name)
        for axis in ("scaleX", "scaleY"):
            assert set(_keys(board, "Lift", "Carried", axis)) == {1.06}, f"{name}: carried must lift to 1.06 on {axis}"
        assert len(set(_keys(board, "Wobble", "Carried", "rotation"))) == 2, f"{name}: carried must sway"


def test_the_scrap_is_its_own_artboard_not_part_of_a_clipping():
    for name in ("HarpPup", "Rock"):
        assert not [n for n in _board(name).iter() if n.get("name") == "Scrap"], f"{name} must not draw the scrap: the page drops the Scrap artboard at the old spot"
    assert [n for n in _board("Swim").iter() if n.get("name") == "Hole"], "the pin hole stays in the paper"
    scrap = _board("Scrap")
    assert scrap.get("defaultStateMachineId"), "the Scrap artboard needs a state machine"
    layer = scrap.find("StateMachine/StateMachineLayer")
    anims = {a.get("id"): a.get("name") for a in scrap.findall("LinearAnimation")}
    states = {s.get("id"): anims[s.get("animationId")] for s in layer.findall("AnimationState")}
    assert sorted(states.values()) == ["Appear", "Still"], f"the scrap appears then stays still, found {sorted(states.values())}"
    appear = next(s for s in layer.findall("AnimationState") if states[s.get("id")] == "Appear")
    to = [(states[t.get("stateToId")], t.get("enableExitTime")) for t in appear.findall("StateTransition")]
    assert to == [("Still", "true")], f"Appear must end in Still, found {to}"
    still = next(s for s in layer.findall("AnimationState") if states[s.get("id")] == "Still")
    assert not still.findall("StateTransition"), "Still must stay still"
    assert len(set(_keys(scrap, "Scrap", "Appear", "rotation"))) >= 3, "the scrap flutters as it appears"


def _mapper_out(m, x):
    lo, hi = float(m.get("minInput")), float(m.get("maxInput"))
    out0, out1 = float(m.get("minOutput")), float(m.get("maxOutput"))
    t = (x - lo) / (hi - lo)
    t = min(max(t, 0), 1) if m.get("clampLower") == "true" and m.get("clampUpper") == "true" else t
    return out0 + t * (out1 - out0)


def test_side_zero_cannot_hide_the_clipping():
    root = _root()
    for name in CLIPPINGS:
        flips = [n for n in _board(name).iter("Node") if n.get("name") in ("Lean", "Unflip")]
        assert len(flips) == 2, f"{name}: Lean and Unflip are missing"
        for n in flips:
            bind = n.find("DataBindContext")
            assert bind.get("sourcePathIds").endswith("-" + next(i for i, p in _props().items() if p == "side")), f"{name}: {n.get('name')} must follow side"
            conv = next((c for c in root if c.get("id") == bind.get("converterId")), None)
            assert conv is not None and conv.tag == "DataConverterRangeMapper", f"{name}: {n.get('name')} needs a converter so side 0 can't squash it"
            got = [_mapper_out(conv, x) for x in (-1, -0.2, 0, 1, 3)]
            assert got == [-1, -1, 1, 1, 1], f"{name}: below 0 must be -1 and everything else 1, got {got}"


def test_clippings_need_no_script():
    assert not list(DIR.glob("*.luau")), "the clippings are plain timelines and transitions, keep them script free"


def test_clippings_agent_notes_say_no_login():
    notes = DIR / "CLAUDE.md"
    assert notes.exists(), "keep rive/clippings/CLAUDE.md, it tells helpers never to log in"
    text = notes.read_text(encoding="utf-8")
    assert "never run `rive login`" in text and "illustrate" in text, "rive/clippings/CLAUDE.md must say never run `rive login`, publish, push or illustrate"


def test_clippings_cast_no_drawn_shadow():
    names = [n.get("name") for n in _root().iter("Shape")]
    assert "Shadow" not in names, f"a clipping still draws a Shadow shape ({names.count('Shadow')} found)"
