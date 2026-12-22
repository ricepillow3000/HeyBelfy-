import hashlib
import importlib.util
import io
import json
import pathlib
import re
import types
import zipfile

import pytest

from test_blender_body import glb_json

ROOT = pathlib.Path(__file__).resolve().parents[3]
BLENDER = ROOT / "sim" / "blender"
FURNITURE = ROOT / "sim" / "godot" / "models" / "furniture"
SETS = ["wood_oak", "wood_walnut", "painted_white", "fabric", "metal_brushed", "ceramic_white", "stone_marble", "rug"]
SKY = "lebombo"
MAPS = ["Color", "NormalGL", "Roughness"]
NO_SET_MATERIAL = {
    "books": "paperback spines, each a plain color",
    "figures": "about 10 cm tall, painted plastic in plain colors",
    "monitor": "a black plastic frame and a screen",
    "keyboard": "white plastic with dark keys",
    "lamp": "a small plastic base and a paper shade",
    "wall_art": "a black frame and a paper print",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch_module():
    spec = importlib.util.spec_from_file_location("fetch_textures", BLENDER / "fetch_textures.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def listing():
    return json.loads((BLENDER / "textures.json").read_text(encoding="utf-8"))


def test_textures_json_pins_every_set_and_the_sky():
    sets = listing()
    assert sorted(sets) == sorted([*SETS, SKY]), "textures.json needs the 8 texture sets and the lebombo sky"
    for name, entry in sets.items():
        assert entry["url"].startswith("https://"), f"{name}: the download url must be https"
        assert entry["license"] == "CC0 1.0" and entry["page"].startswith("https://"), f"{name}: needs its page and CC0 1.0"
        for spec in entry["files"].values():
            assert re.fullmatch(r"[0-9a-f]{64}", spec["sha256"]), f"{name}: every file is pinned by a 64 hex sha256"
    for name in SETS:
        assert sorted(sets[name]["files"]) == sorted(f"{name}_{m}.jpg" for m in MAPS), f"{name} needs Color, NormalGL and Roughness"
        assert all(spec["member"] for spec in sets[name]["files"].values()), f"{name}: every map names its zip member"
        assert sets[name]["url"].endswith("_1K-JPG.zip")
    assert list(sets[SKY]["files"]) == ["lebombo_2k.hdr"] and "member" not in sets[SKY]["files"]["lebombo_2k.hdr"]


def test_credits_and_gitignore_cover_the_textures():
    credits = (ROOT / "sim" / "godot" / "assets" / "CREDITS.md").read_text(encoding="utf-8")
    for name, entry in listing().items():
        line = next((ln for ln in credits.splitlines() if f"`{name}/`" in ln), "")
        assert entry["page"] in line and "CC0" in line, f"CREDITS.md needs a line for `{name}/` with {entry['page']} and CC0"
    assert "sim/godot/textures/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines(), "textures live outside git: ignore sim/godot/textures/"


def make_zip(members):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def zipped_files(contents):
    return {f"s_{m}.jpg": {"member": f"S_1K_{m}.jpg", "sha256": sha(contents[m])} for m in MAPS}


def test_a_zip_with_the_right_bytes_writes_the_three_files_and_nothing_else(tmp_path):
    contents = {m: m.encode() for m in MAPS}
    data = make_zip({**{f"S_1K_{m}.jpg": contents[m] for m in MAPS}, "S_1K.blend": b"never", "S_1K.tres": b"never"})
    fetch_module().save_verified("s", zipped_files(contents), data, tmp_path / "s")
    assert sorted(p.name for p in (tmp_path / "s").iterdir()) == [f"s_{m}.jpg" for m in sorted(MAPS)]
    assert (tmp_path / "s" / "s_Color.jpg").read_bytes() == b"Color"


def test_a_wrong_sha256_in_a_zip_is_refused_and_nothing_is_written(tmp_path):
    contents = {m: m.encode() for m in MAPS}
    files = zipped_files(contents)
    files["s_NormalGL.jpg"]["sha256"] = sha(b"something else")
    data = make_zip({f"S_1K_{m}.jpg": contents[m] for m in MAPS})
    with pytest.raises(SystemExit, match=r"s.*s_NormalGL\.jpg"):
        fetch_module().save_verified("s", files, data, tmp_path / "s")
    assert not (tmp_path / "s").exists() or not list((tmp_path / "s").iterdir())


def test_a_direct_file_is_checked_the_same_way(tmp_path):
    good = {"sky.hdr": {"sha256": sha(b"sky")}}
    fetch_module().save_verified("sky", good, b"sky", tmp_path / "sky")
    assert (tmp_path / "sky" / "sky.hdr").read_bytes() == b"sky"
    with pytest.raises(SystemExit, match=r"sky.*sky\.hdr"):
        fetch_module().save_verified("sky2", good, b"not the sky", tmp_path / "sky2")
    assert not (tmp_path / "sky2").exists() or not list((tmp_path / "sky2").iterdir())


def test_the_fetch_refuses_any_url_that_is_not_https():
    with pytest.raises(SystemExit, match="https"):
        fetch_module().download("http://ambientcg.com/get?file=Wood049_1K-JPG.zip")


@pytest.mark.parametrize("path", sorted(FURNITURE.glob("*.glb")), ids=lambda p: p.stem)
def test_every_glb_uses_a_set_material_with_uvs(path):
    doc = glb_json(path)
    names = [m["name"] for m in doc["materials"]]
    used = [p for mesh in doc["meshes"] for p in mesh["primitives"] if doc["materials"][p["material"]]["name"] in SETS]
    if path.stem in NO_SET_MATERIAL:
        assert not used, f"{path.stem} is listed as plain decor but uses a set material: take it off NO_SET_MATERIAL"
        return
    assert used, f"{path.stem} has materials {names} but none named after a set: name them in make_furniture.py"
    assert all("TEXCOORD_0" in p["attributes"] for p in used), f"{path.stem} has a set material without UVs: project UVs in make_furniture.py"
    assert "images" not in doc, f"{path.stem} embeds pictures: export the glb before applying textures"


def textures_module():
    spec = importlib.util.spec_from_file_location("textures", BLENDER / "textures.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_set(root, name, maps=MAPS):
    (root / name).mkdir()
    for kind in maps:
        (root / name / f"{name}_{kind}.jpg").write_bytes(b"x")


@pytest.mark.parametrize("name", ["wood_oak", "wood_oak.001", "wood_oak.002"])
def test_a_renamed_copy_of_a_material_finds_its_set_files(tmp_path, name):
    make_set(tmp_path, "wood_oak")
    files = textures_module().set_files(tmp_path, name)
    assert files and sorted(files) == sorted(MAPS) and all(p.parent.name == "wood_oak" for p in files.values()), f"{name} should find the wood_oak files"


def test_a_material_with_no_folder_or_a_missing_map_finds_nothing(tmp_path):
    make_set(tmp_path, "wood_oak", ["Color", "Roughness"])
    assert textures_module().set_files(tmp_path, "Dark") is None
    assert textures_module().set_files(tmp_path, "wood_oak.001") is None


def test_the_film_can_pass_cameras_and_empty_slots_without_a_crash(tmp_path):
    camera = types.SimpleNamespace(data=types.SimpleNamespace())
    empty = types.SimpleNamespace(data=types.SimpleNamespace(materials=[None]))
    textures_module().apply_set_materials([camera, empty], tmp_path)
