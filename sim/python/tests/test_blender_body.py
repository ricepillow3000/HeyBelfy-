import json
import pathlib
import struct
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
BLENDER = pathlib.Path("C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe")
SCRIPT = ROOT / "sim" / "blender" / "make_belfy.py"
COMMITTED = ROOT / "sim" / "godot" / "models" / "belfy.glb"
NAMES = {"Body", "FinL", "FinR", "EyeL", "EyeR", "CheekL", "CheekR"}


def glb_json(path):
    data = path.read_bytes()
    magic, _version, _length = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF", f"{path} is not a glb file"
    chunk_len, chunk_type = struct.unpack("<I4s", data[12:20])
    assert chunk_type == b"JSON"
    return json.loads(data[20:20 + chunk_len])


def node_names(doc):
    return {n["name"] for n in doc["nodes"] if "mesh" in n}


def test_committed_glb_has_her_seven_parts():
    assert node_names(glb_json(COMMITTED)) == NAMES


def test_blender_script_builds_a_belfy_about_30cm_long(tmp_path):
    if not BLENDER.exists():
        pytest.skip(f"portable Blender not found at {BLENDER}")
    out = tmp_path / "belfy.glb"
    subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(SCRIPT), "--", "--no-render", "--out", str(out)],
                   stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=300)
    assert [p.name for p in tmp_path.iterdir()] == ["belfy.glb"], "the temp file should be moved into place, not left behind"
    doc = glb_json(out)
    assert node_names(doc) == NAMES
    body = next(n for n in doc["nodes"] if n.get("name") == "Body")
    acc = doc["accessors"][doc["meshes"][body["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
    scale = body.get("scale", [1, 1, 1])  # the node can scale the mesh, so her real size needs it
    sizes = [(hi - lo) * k for lo, hi, k in zip(acc["min"], acc["max"], scale)]
    assert max(sizes) == pytest.approx(0.30, rel=0.2), f"body should be about 0.30 m long, got sizes {sizes}"
