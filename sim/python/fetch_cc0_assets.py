"""Get the CC0 Poly Haven pieces the real house uses: each model's 1k glTF packed into one .glb, and the floor and wall textures.

Run: python fetch_cc0_assets.py --work DIR   (DIR is an empty scratch folder for the raw downloads)
"""
import argparse
import json
import pathlib
import struct
import urllib.request

GODOT = pathlib.Path(__file__).resolve().parents[1] / "godot"
MODELS_OUT = GODOT / "models" / "cc0"
TEXTURES_OUT = GODOT / "assets"
API = "https://api.polyhaven.com/files/"
MODELS = ("sofa_02", "GothicBed_01", "CoffeeTable_01", "desk_lamp_arm_01", "potted_plant_02", "Shelf_01", "side_table_01")
TEXTURES = ("laminate_floor_02", "beige_wall_001")
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl"}
MIME = {".jpg": "image/jpeg", ".png": "image/png"}
CREDITS = "All files here are CC0 from Poly Haven (https://polyhaven.com/license), no credit needed. Pages: " + ", ".join(f"https://polyhaven.com/a/{m}" for m in MODELS + TEXTURES)


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "belfy-sim"})) as f:
        return f.read()


def _pad(data, fill=b"\0"):
    return data + fill * (-len(data) % 4)


def pack(gltf_path):
    """One glTF with its .bin and images, as the bytes of a single .glb."""
    gltf = json.loads(gltf_path.read_text(encoding="utf-8"))
    base = gltf_path.parent
    blob = bytearray()
    starts = []
    for buf in gltf["buffers"]:
        starts.append(len(blob))
        blob += _pad((base / buf.pop("uri")).read_bytes())
    for view in gltf["bufferViews"]:
        view["byteOffset"] = view.get("byteOffset", 0) + starts[view["buffer"]]
        view["buffer"] = 0
    for image in gltf.get("images", []):
        uri = image.pop("uri")
        image["bufferView"] = len(gltf["bufferViews"])
        image["mimeType"] = MIME[pathlib.Path(uri).suffix.lower()]
        data = (base / uri).read_bytes()
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob += _pad(data)
    gltf["buffers"] = [{"byteLength": len(blob)}]
    head = _pad(json.dumps(gltf, separators=(",", ":")).encode(), b" ")
    body = bytes(blob)
    total = 12 + 8 + len(head) + 8 + len(body)
    return struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(head), 0x4E4F534A) + head + struct.pack("<II", len(body), 0x004E4942) + body


def fetch_model(name, work):
    files = json.loads(_get(API + name))["gltf"]["1k"]["gltf"]
    folder = work / name
    gltf = folder / pathlib.Path(files["url"]).name
    for rel, info in {gltf.name: files, **files["include"]}.items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_bytes(_get(info["url"]))
    out = MODELS_OUT / f"{name.lower()}.glb"
    out.write_bytes(pack(gltf))
    return out


def fetch_texture(name):
    files = json.loads(_get(API + name))
    outs = []
    for key, short in MAPS.items():
        out = TEXTURES_OUT / f"polyhaven_{name}" / f"{name}_{short}_1k.jpg"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(_get(files[key]["1k"]["jpg"]["url"]))
        outs.append(out)
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    work = pathlib.Path(ap.parse_args().work)
    MODELS_OUT.mkdir(parents=True, exist_ok=True)
    made = [fetch_model(m, work) for m in MODELS] + [p for t in TEXTURES for p in fetch_texture(t)]
    (MODELS_OUT / "LICENSE.txt").write_text(CREDITS + "\n", encoding="utf-8", newline="\n")
    for p in made:
        print(f"{p.stat().st_size / 1e6:6.2f} MB  {p.name}")
    print(f"{sum(p.stat().st_size for p in made) / 1e6:6.2f} MB total")


if __name__ == "__main__":
    main()
