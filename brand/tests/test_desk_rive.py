import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESK = ROOT / "rive" / "desk"
SCENE = (DESK / "scene.rml").read_text(encoding="utf-8")
TREE = ET.fromstring(SCENE)
BOARDS = {a.get("name"): a for a in TREE.iter("Artboard")}
PALETTE = {"141C33", "25335C", "6086F2", "9FABCF", "FF9DB8", "FFFFFF"}


def test_desk_toys_use_only_the_site_palette():
    colors = {c[-6:].upper() for c in re.findall(r'colorValue="([0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?)"', SCENE)}
    assert colors <= PALETTE, f"toys use colors outside the site palette: {sorted(colors - PALETTE)}"


def test_every_desk_toy_has_its_artboard_and_reaction():
    names = re.findall(r'<Artboard [^>]*name="(\w+)"', SCENE)
    assert sorted(names) == ["Ball", "Folder", "Phone", "Sticker", "Trash"], f"one artboard per toy, found {names}"
    for state in ["Rest", "Held", "Open", "Close", "Buzz", "Peeled", "BounceLeft", "BounceRight"]:
        assert f'name="{state}"' in SCENE, f"the {state} reaction is missing from rive/desk/scene.rml"
    assert '<ViewModelPropertyBoolean name="held"' in SCENE, "the page drives every toy through one held switch"
    assert '<ViewModelPropertyNumber name="spin"' in SCENE, "the ball rolls the way it was thrown through spin"


def test_desk_toys_need_no_script():
    assert not list(DESK.glob("*.luau")), "the reactions are plain timelines and transitions, keep them script free"


def test_shipped_font_carries_its_license():
    for font in DESK.glob("*.ttf"):
        license_file = DESK / f"{font.stem}-OFL.txt"
        assert license_file.exists(), f"{font.name} is under the SIL Open Font License, ship {license_file.name} next to it"
        assert "SIL OPEN FONT LICENSE Version 1.1" in license_file.read_text(encoding="utf-8")


def test_desk_agent_notes_say_no_login():
    notes = DESK / "CLAUDE.md"
    assert notes.exists(), "keep rive/desk/CLAUDE.md, it tells helpers never to log in"
    text = notes.read_text(encoding="utf-8")
    assert re.search(r"never run .?rive login", text), "rive/desk/CLAUDE.md must say never to run rive login"


def test_desk_font_has_no_weight_axis_the_static_file_ignores():
    assert "TextStyleAxis" not in SCENE, "JetBrainsMono.ttf is the static Regular file, a weight axis does nothing on it"


def test_agent_notes_do_not_send_helpers_to_illustrate():
    for notes in [DESK / "AGENTS.md", ROOT / "rive" / "belfy" / "AGENTS.md"]:
        if not notes.exists():
            continue
        for line in notes.read_text(encoding="utf-8").splitlines():
            if "illustrate" in line:
                assert "ask" in line, f"{notes}: illustrate needs the owner's Rive account, the note must say to ask him: {line!r}"


def test_desk_artboards_do_not_overlap_on_the_stage():
    boxes = {
        name: (float(a.get("x", 0)), float(a.get("y", 0)), float(a.get("width")), float(a.get("height")))
        for name, a in BOARDS.items()
    }
    names = sorted(boxes)
    for i, one in enumerate(names):
        for two in names[i + 1:]:
            ax, ay, aw, ah = boxes[one]
            bx, by, bw, bh = boxes[two]
            apart = ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay
            assert apart, f"artboards {one} and {two} overlap on the stage, give each its own x and y"


def _board_parts(name):
    board = BOARDS[name]
    anims = {a.get("name"): a for a in board.findall("LinearAnimation")}
    ids = {a.get("id"): a.get("name") for a in board.findall("LinearAnimation")}
    states = {s.get("id"): ids[s.get("animationId")] for s in board.iter("AnimationState")}
    model = next(v for v in TREE.findall("ViewModel") if v.get("id") == board.get("viewModelId"))
    props = {p.get("name"): f"{model.get('id')}-{p.get('id')}" for p in model if p.tag.startswith("ViewModelProperty")}
    return board, anims, states, props


def _moves(name):
    board, _, states, props = _board_parts(name)
    names = {path: prop for prop, path in props.items()}
    moves = []
    for state in board.iter("AnimationState"):
        for move in state.findall("StateTransition"):
            tests = []
            for cond in move.findall("TransitionViewModelCondition"):
                path = cond.find(".//DataBindContext").get("sourcePathIds")
                value = cond.find("TransitionValueBooleanComparator")
                value = value.get("value") if value is not None else cond.find("TransitionValueNumberComparator").get("value")
                tests.append((names[path], cond.get("opValue", "equal"), value))
            moves.append((states[state.get("id")], states[move.get("stateToId")], tests))
    return moves


def test_every_toy_reacts_to_held_true_and_to_held_false():
    cases = {
        "Folder": ("Rest", "Held", "Rest"),
        "Trash": ("Rest", "Open", "Close"),
        "Phone": ("Rest", "Buzz", "Rest"),
        "Sticker": ("Rest", "Peeled", "Rest"),
        "Ball": ("Rest", "Held", None),
    }
    for name, (rest, active, back) in cases.items():
        moves = _moves(name)
        assert (rest, active, [("held", "equal", "true")]) in moves, f"{name}: held true must go {rest} to {active}"
        if back:
            assert (active, back, [("held", "equal", "false")]) in moves, f"{name}: held false must go {active} to {back}"


def test_ball_bounce_direction_comes_from_spin():
    moves = _moves("Ball")
    left = ("Held", "BounceLeft", [("held", "equal", "false"), ("spin", "lessThan", "0")])
    right = ("Held", "BounceRight", [("held", "equal", "false")])
    assert left in moves and right in moves, "a spin below 0 bounces left, otherwise right"
    assert moves.index(left) < moves.index(right), "the spin check has to come before the plain release"
    for bounce in ["BounceLeft", "BounceRight"]:
        assert (bounce, "Held", [("held", "equal", "true")]) in moves, f"grabbing mid {bounce} holds the ball again"
        assert (bounce, "Rest", []) in moves, f"{bounce} settles back to rest"


def _keys(name, anim, prop):
    board, anims, _, _ = _board_parts(name)
    ids = {n.get("id"): n for n in board.iter() if n.get("id")}
    out = []
    for keyed in anims[anim].findall("KeyedObject"):
        for kp in keyed.findall("KeyedProperty"):
            if kp.get("property") == prop:
                out.append((ids[keyed.get("objectId")].get("name"), [(float(k.get("frame")), float(k.get("value"))) for k in kp]))
    return out


def _buzz():
    _, anims, _, _ = _board_parts("Phone")
    buzz = anims["Buzz"]
    return [v for _, v in _keys("Phone", "Buzz", "x")[0][1]], int(buzz.get("duration")) / int(buzz.get("fps", 60))


def test_held_phone_changes_at_most_three_times_a_second():
    values, seconds = _buzz()
    changes = sum(1 for a, b in zip(values, values[1:] + values[:1]) if a != b)
    assert changes / seconds <= 3, f"the held phone jumps {changes / seconds:.0f} times a second, a flicker like that is too much: keep it to 3 or fewer"


def test_held_phone_jolts_on_the_first_frame_it_is_held():
    values, _ = _buzz()
    rest = _keys("Phone", "Rest", "x")[0][1][0][1]
    assert values[0] != rest, "the buzz has to start away from rest, or the press feels late by half a loop"


def test_toy_keyframes_move_the_right_way():
    paper = _keys("Folder", "Held", "y")[0][1][0][1] - _keys("Folder", "Rest", "y")[0][1][0][1]
    assert paper == -8, f"the folder paper pops up 8, found {paper}"
    assert _keys("Trash", "Rest", "rotation")[0][1] == [(0, 0)], "the lid rests shut"
    assert math.isclose(_keys("Trash", "Open", "rotation")[0][1][0][1], -math.radians(30), abs_tol=0.001), "the lid opens to -30 degrees"
    close = _keys("Trash", "Close", "rotation")[0][1]
    assert math.isclose(close[0][1], -math.radians(30), abs_tol=0.001) and close[-1][1] == 0, "the lid shuts from open back to 0"
    buzz = [v for _, v in _keys("Phone", "Buzz", "x")[0][1]]
    assert sorted(buzz) == [0, 4], f"the phone buzzes 4 sideways, found {buzz}"
    right = _keys("Ball", "BounceRight", "rotation")[0][1]
    left = _keys("Ball", "BounceLeft", "rotation")[0][1]
    assert math.isclose(right[-1][1], 2 * math.pi, abs_tol=0.001), "bounce right turns one full turn clockwise"
    assert math.isclose(left[-1][1], -2 * math.pi, abs_tol=0.001), "bounce left turns one full turn the other way"
    tilt = _keys("Sticker", "Peeled", "rotation")[0][1][0][1]
    assert math.isclose(tilt, math.radians(3), abs_tol=0.001), f"the sticker tilts 3 degrees when peeled, found {tilt}"


def test_desk_sticker_casts_no_drawn_shadow():
    names = [n.get("name") for n in TREE.iter("Shape")]
    assert "Shadow" not in names, "the sticker still draws a Shadow shape"
