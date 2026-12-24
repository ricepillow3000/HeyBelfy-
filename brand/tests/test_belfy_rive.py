import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENE = (ROOT / "rive" / "belfy" / "scene.rml").read_text(encoding="utf-8")
LOGO = (ROOT / "brand" / "belfy-logo.svg").read_text(encoding="utf-8").upper()
GLASS = {"332E7C", "4A4796", "3B3278", "C9C4F0", "A9A4D8", "241C58", "241A48"}


def _animation(name):
    m = re.search(rf'<LinearAnimation [^>]*name="{name}"[^>]*>([\s\S]*?)</LinearAnimation>', SCENE)
    assert m, f"the {name} animation is missing from rive/belfy/scene.rml"
    return m.group(1)


def test_rive_belfy_uses_only_the_logo_colors_and_the_glass_tints():
    colors = {c[2:].upper() for c in re.findall(r'colorValue="([0-9A-Fa-f]{8})"', SCENE)}
    extra = sorted(c for c in colors if f"#{c}" not in LOGO and c not in GLASS)
    assert extra == [], f"Rive Belfy uses colors the logo doesn't have: {extra}. Pick the logo's own color, or a glass tint for the bubble."


def test_her_bubble_is_see_through_glass():
    base = re.search(r'name="Base"[\s\S]*?</LinearGradient>', SCENE).group(0)
    alphas = [int(a, 16) / 255 for a in re.findall(r'colorValue="([0-9A-Fa-f]{2})', base)]
    assert len(alphas) == 3 and all(0 < a < 0.7 for a in alphas), f"John 2026-12-23: the room shows through her bubble, found {alphas}"
    shipped = (ROOT / "site" / "rive" / "belfy.riv").read_bytes()
    for a, r, g, b in re.findall(r'colorValue="(\w\w)(\w\w)(\w\w)(\w\w)"', base):
        assert bytes.fromhex(b + g + r + a) in shipped, f"site/rive/belfy.riv misses the glass tint {a}{r}{g}{b}"


def test_rive_belfy_has_every_mood():
    for name in ["Calm", "Hold", "Pout", "HoverRest", "DoubleBlink"]:
        assert f'name="{name}"' in SCENE, f"the {name} state is missing from rive/belfy/scene.rml"
    kinds = sorted(re.findall(r'listenerTypeValue="(\w+)"', SCENE))
    assert kinds == ["down", "enter", "exit", "up"], f"pointer enter, exit, down and up each need one listener, found {kinds}"


def test_rive_belfy_pouts_only_after_a_real_hold():
    assert re.search(r'<LinearAnimation duration="72" name="Hold"', SCENE), "Hold must last 72 frames (1.2s) before she pouts"
    pout = set(re.findall(r'value="(-?[\d.]+)"', _animation("Pout")))
    assert {"1.35", "0.5", "-1"} <= pout, f"the pout puffs cheeks to 1.35, squints eyes to 0.5 and flips the mouth to -1, found {sorted(pout)}"


def test_hover_blink_never_stops_her_own_blinking():
    def keyed(name):
        return set(re.findall(r'<KeyedObject objectId="([\d:]+)"', _animation(name)))

    assert not keyed("Blink") & keyed("DoubleBlink"), "DoubleBlink keys the same node as the 4s Blink, so a resting mouse freezes her blink: give it its own node inside Blink"
    hover_node = next(iter(keyed("DoubleBlink")))
    blink = re.search(r'<Node name="Blink" id="0:22">([\s\S]*?)</Node>\s*</Node>', SCENE).group(1)
    assert f'id="{hover_node}"' in blink, "the hover blink node sits inside the Blink node so both squash the eyes"


def test_rive_belfy_needs_no_script():
    assert not list((ROOT / "rive" / "belfy").glob("*.luau")), "the moods are plain timelines and transitions, keep them script free"


def test_rive_agent_notes_say_no_login():
    assert (ROOT / "rive" / "belfy" / "CLAUDE.md").exists(), "keep rive/belfy/CLAUDE.md, it tells helpers never to log in"
    for notes in (ROOT / "rive").glob("*/CLAUDE.md"):
        text = notes.read_text(encoding="utf-8")
        assert "never run `rive login`" in text and "illustrate" in text, f"{notes} must say never run `rive login`, publish, push or illustrate: those need John's account"


def test_belfy_idles_on_one_seven_second_loop_with_a_squish_an_eye_dart_and_a_blink():
    loop = re.search(r'<LinearAnimation loopValue="loop" duration="(\d+)" name="Blink" id="0:31">', SCENE)
    assert loop and int(loop.group(1)) == 420, "her idle is one 7 second loop (420 frames at 60 fps), like heyclicky"
    idle = _animation("Blink")
    eyes_shut = [int(f) for f in re.findall(r'<KeyFrameDouble value="0\.1" frame="(\d+)"', idle)]
    assert eyes_shut and all(0.60 * 420 <= f <= 0.67 * 420 for f in eyes_shut), f"she blinks between 60 and 67 percent of the loop, found frames {eyes_shut}"
    assert re.search(r'<KeyedObject objectId="0:22">\s*<KeyedProperty property="x">', idle), "the eyes dart sideways: the Blink node keys x"
    assert re.search(r'<KeyedObject objectId="0:75">\s*<KeyedProperty property="scaleY">', idle), "the body squishes a little: the Body keys scaleY"


def test_rive_belfy_has_no_feather_and_no_glow_layer():
    assert "<Feather" not in SCENE, "no feathered edge anywhere: shadow, gloss and glow are crisp"
    assert 'name="Glow' not in SCENE, "the inner glow layer is gone"
