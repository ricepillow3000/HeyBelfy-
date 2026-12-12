import hashlib
import re
import struct
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FPS = 60
KINDS = {57: "u", 58: "f", 59: "u", 60: "u", 61: "u", 62: "u", 376: "u", 51: "u", 53: "u", 67: "u", 68: "u", 69: "u", 70: "f", 56: "u"}
KEYED = (25, 26, 30)
INTERPOLATION = {"hold": 0, "linear": 1, "cubic": 2}
HOLD = 0
PALETTE = {"120C9E", "23207A", "6086F2", "4956D7", "87A0FF", "CFE2FA", "FF9DB8", "141C33", "FFFFFF"}
FLAT = ["crt"]
SHIPPED = [ROOT / "rive" / name / "scene.rml" for name in ("belfy", "crt")]
COLOUR = re.compile(rb"\x12\x25(....)\x04\x05Color", re.S)
SEE_THROUGH = {'crt': set()}
GEOMETRY = {'crt': '70033829cfa535922f8f7cf6d80146db366883f1e36ef6e5312f16266157c39f'}


def _varuint(data, at):
    value = shift = 0
    while True:
        byte = data[at]
        at += 1
        value |= (byte & 127) << shift
        shift += 7
        if byte < 128:
            return value, at


def _object(data, at):
    kind, at = _varuint(data, at)
    props = {}
    while True:
        key, at = _varuint(data, at)
        if key == 0:
            return kind, props, at
        if KINDS[key] == "u":
            props[key], at = _varuint(data, at)
        else:
            props[key] = round(struct.unpack("<f", data[at:at + 4])[0], 4)
            at += 4


def riv_animations(path):
    """Every LinearAnimation in a .riv as (fps, duration, loop, keys), read straight from the bytes."""
    data = path.read_bytes()
    assert data[:4] == b"RIVE", f"{path.name} is not a Rive file"
    found = []
    for at, byte in enumerate(data):
        if byte != 31:
            continue
        try:
            _, props, after = _object(data, at)
        except (KeyError, IndexError, struct.error):
            continue
        if 57 not in props:
            continue
        keys = []
        while after < len(data):
            try:
                kind, inner, after = _object(data, after)
            except (KeyError, IndexError, struct.error):
                break
            if kind not in KEYED:
                break
            if kind == 30:
                keys.append((inner.get(67, 0), inner.get(70, 0.0), inner.get(68, HOLD)))
        found.append((props.get(56, DEFAULT_FPS), props[57], props.get(59, 0), tuple(keys)))
    return found


def rml_animations(path):
    out = []
    for anim in ET.fromstring(path.read_text(encoding="utf-8")).iter("LinearAnimation"):
        keys = tuple((int(k.get("frame")), round(float(k.get("value")), 4), INTERPOLATION[k.get("interpolationType", "hold")]) for k in anim.iter("KeyFrameDouble"))
        loop = 1 if anim.get("loopValue") == "loop" else 2 if anim.get("loopValue") == "pingPong" else 0
        out.append((int(anim.get("fps", DEFAULT_FPS)), int(anim.get("duration")), loop, keys))
    return out


def _same(riv, rml):
    got, want = Counter(riv_animations(riv)), Counter(rml_animations(rml))
    return got == want, f"{riv.relative_to(ROOT)} and {rml.relative_to(ROOT)} disagree. Only in the riv: {list((got - want).elements())[:2]}. Only in the rml: {list((want - got).elements())[:2]}. Rebuild the riv from the rml and copy it to site/rive/."


@pytest.mark.parametrize("rml", SHIPPED, ids=lambda p: p.parent.name)
def test_riv_matches_its_rml(rml):
    ok, why = _same(ROOT / "site" / "rive" / f"{rml.parent.name}.riv", rml)
    assert ok, why


def _riv_colours(data):
    return Counter(f"{struct.unpack('<I', m.group(1))[0]:08X}" for m in COLOUR.finditer(data))


def _rml_colours(text):
    return Counter(c.upper() if len(c) == 8 else "FF" + c.upper() for c in re.findall(r'colorValue="([0-9A-Fa-f]{6,8})"', text))


@pytest.mark.parametrize("name", FLAT)
def test_built_files_paint_only_the_nine_logo_colours_with_pinned_alpha_and_match_their_rml(name):
    riv = _riv_colours((ROOT / "site" / "rive" / f"{name}.riv").read_bytes())
    rml = _rml_colours((ROOT / "rive" / name / "scene.rml").read_text(encoding="utf-8"))
    assert sorted({c[2:] for c in riv} - PALETTE) == [], f"{name}.riv paints colours outside the nine logo colours"
    assert sorted({c[2:] for c in rml} - PALETTE) == [], f"{name}/scene.rml paints colours outside the nine logo colours"
    assert {c for c in riv if c[:2] != "FF"} == SEE_THROUGH[name], f"{name} has a see-through colour that is not one of the pinned soft shadows and glints"
    assert riv == rml, f"{name}.riv and its rml disagree on colour or alpha: only in riv {dict(riv - rml)}, only in rml {dict(rml - riv)}"


GEOMETRY_TAGS = {"Artboard", "Node", "Shape", "Rectangle", "Ellipse", "PointsPath", "StraightVertex", "Image", "Stroke", "Text", "TextStylePaint"}
SKIPPED_ATTRIBUTES = {"id", "name", "colorValue", "fps", "duration", "propertyKey"}


def rml_geometry_numbers(rml):
    found = Counter()
    for el in ET.fromstring(rml.read_text(encoding="utf-8")).iter():
        if el.tag not in GEOMETRY_TAGS:
            continue
        for key, value in el.attrib.items():
            if key not in SKIPPED_ATTRIBUTES and re.fullmatch(r"-?[\d.]+", value) and float(value) != 0:
                found[(el.tag, key, float(value))] += 1
    return found


@pytest.mark.parametrize("rml", SHIPPED, ids=lambda p: p.parent.name)
def test_every_shape_number_and_artboard_name_in_the_rml_is_stored_in_the_riv(rml):
    riv = (ROOT / "site" / "rive" / f"{rml.parent.name}.riv").read_bytes()
    numbers = rml_geometry_numbers(rml)
    assert sum(numbers.values()) >= (8 if rml.parent.name == "crt" else 80), "the rml has shapes to check"
    missing = sorted({(tag, key, value) for (tag, key, value) in numbers if struct.pack("<f", value) not in riv})
    assert missing == [], f"{rml.parent.name}/scene.rml sets numbers the riv does not hold, so the riv was not rebuilt from it: {missing[:3]}"
    for board in ET.fromstring(rml.read_text(encoding="utf-8")).iter("Artboard"):
        assert board.get("name").encode() in riv, f"artboard {board.get('name')} is in the rml but not in the riv"
        size = b"\x07" + struct.pack("<f", float(board.get("width"))) + b"\x08" + struct.pack("<f", float(board.get("height")))
        assert size in riv, f"artboard {board.get('name')} is {board.get('width')} by {board.get('height')} in the rml but the riv stores another size"


@pytest.mark.parametrize("name", FLAT)
def test_committed_riv_binary_is_pinned_by_hash_so_its_shapes_stay_byte_for_byte_apart_from_colour(name):
    data = (ROOT / "site" / "rive" / f"{name}.riv").read_bytes()
    masked = COLOUR.sub(lambda m: b"\x12\x25\0\0\0\0\x04\x05Color", data)
    assert hashlib.sha256(masked).hexdigest() == GEOMETRY[name], f"{name}.riv changed somewhere other than its colours: rebuild it from the rml with the Rive CLI, then update GEOMETRY here"
